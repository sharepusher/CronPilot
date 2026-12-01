"""B1 protocol/lifetime/fault contract. No development database or scheduler."""
import io
import json
import logging
import tempfile
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from flask import Flask, abort, g, jsonify, request
from werkzeug.datastructures import Headers, MultiDict

from app import logging_config as lc
from app.metrics import _ctx_enqueue_time, _ctx_scheduled_run_time
from app.request_tracking import register_request_tracking, resolve_request_id

T = '4ba91ec2-46e3-4622-b727-d016bdc9c38c'
U = '67f71a8a-67f8-4d81-a4a9-53e6cb418dfa'


class TestResolution(unittest.TestCase):
    def test_adoption_does_not_generate(self):
        for headers, query, source in [
            ([('X-Request-Id', T.upper())], [], 'header'),
            ([], [('_cp_trace', T)], 'navigation'),
            ([('X-Request-Id', T)], [('_cp_trace', T.upper())], 'header'),
        ]:
            with self.subTest(source=source), patch('app.request_tracking.uuid.uuid4') as create:
                self.assertEqual(resolve_request_id(Headers(headers), MultiDict(query)), (T, source, None))
                create.assert_not_called()

    def test_invalid_priority_and_generation(self):
        cases = [
            ([], [], 'missing'),
            ([('X-Request-Id', '')], [], 'invalid_length'),
            ([('X-Request-Id', ' ' + T)], [], 'invalid_length'),
            ([('X-Request-Id', 'g' * 36)], [], 'invalid_format'),
            ([('X-Request-Id', '00000000-0000-0000-0000-000000000000')], [], 'invalid_nil'),
            ([('X-Request-Id', T)], [('_cp_trace', U)], 'invalid_conflict'),
            ([('X-Request-Id', T), ('X-Request-Id', T)], [], 'invalid_multiple'),
            ([('X-Request-Id', T + ',' + T)], [], 'invalid_multiple'),
            ([('X-Request-Id', T)], [('_cp_trace', T), ('_cp_trace', T)], 'invalid_multiple'),
            ([('X-Request-Id', 'g' * 36)], [('_cp_trace', '')], 'invalid_length'),
            ([('X-Request-Id', T)], [('_cp_trace', 'bad')], 'invalid_length'),
        ]
        for headers, query, reason in cases:
            with self.subTest(reason=reason), patch('app.request_tracking.uuid.uuid4', return_value=uuid.UUID(U)) as create:
                self.assertEqual(resolve_request_id(Headers(headers), MultiDict(query)), (U, 'server', reason))
                create.assert_called_once_with()

    def test_generates_distinct_v4_roots(self):
        ids = [resolve_request_id(Headers(), MultiDict())[0] for _ in range(2)]
        self.assertNotEqual(*ids)
        self.assertTrue(all(uuid.UUID(value).version == 4 for value in ids))


class TestHttpScope(unittest.TestCase):
    def setUp(self):
        self.stream = io.StringIO()
        self.logger = logging.getLogger('cronpilot.request')
        self.old_logging = (self.logger.handlers[:], self.logger.level, self.logger.propagate)
        handler = logging.StreamHandler(self.stream)
        handler.addFilter(lc._ContextInjectFilter())
        handler.setFormatter(lc._CronPilotJsonFormatter('%(asctime)s %(levelname)s %(name)s %(message)s'))
        self.logger.handlers = [handler]
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False
        self.app = Flask(__name__, static_folder=None)
        self.app.config.update(TESTING=False, SECRET_KEY='isolated-fixture')
        self.app.logger.handlers = [logging.NullHandler()]
        self.app.logger.propagate = False
        register_request_tracking(self.app)

        @self.app.route('/echo', methods=['GET', 'POST'])
        def echo():
            return jsonify(id=g.request_id, legacy=g.trace_id, business=request.args.get('request_id'),
                           body=request.get_json(silent=True))

        @self.app.route('/status/<int:status>')
        def status(status):
            abort(status)

        @self.app.route('/failure')
        def failure():
            raise RuntimeError('fixture error')

        @self.app.route('/asset', endpoint='static')
        def asset():
            self.assertFalse(lc._ctx_request_id.get())
            self.assertIsNone(g.request_id)
            return 'asset', 200, {'Cache-Control': 'public, max-age=99'}

        @self.app.route('/cache')
        def cache():
            return 'cache', 200, {'Cache-Control': 'public, no-cache, must-revalidate, max-age=0', 'Vary': 'Cookie'}

        @self.app.route('/execution-residue')
        def residue():
            lc._ctx_trace_id.set('legacy-execution')
            lc._ctx_execution_trace_id.set('execution')
            lc._ctx_duration_ms.set(777)
            return 'ok'

    def tearDown(self):
        self.logger.handlers, level, self.logger.propagate = self.old_logging
        self.logger.setLevel(level)

    def records(self):
        return [json.loads(line) for line in self.stream.getvalue().splitlines()]

    def test_response_and_summary_keep_business_id_separate(self):
        response = self.app.test_client().post('/echo?request_id=42', json={'request_id': 'body-id'}, headers={'X-Request-Id': T})
        self.assertEqual(response.json, {'id': T, 'legacy': T, 'business': '42', 'body': {'request_id': 'body-id'}})
        self.assertEqual(response.headers['X-Request-Id'], T)
        row, = self.records()
        self.assertEqual(row['request_id'], T)
        self.assertEqual(row['trace_id'], T)
        self.assertIsNone(row['execution_trace_id'])
        self.assertIsNone(row['duration_ms'])
        self.assertIsNone(row['request_id_reason'])
        self.assertEqual(row['event'], 'request.completed')
        self.assertGreaterEqual(row['http_duration_ms'], 0)
        self.assertFalse(lc._ctx_request_id.get())

    def test_error_paths_keep_status_and_one_summary(self):
        client = self.app.test_client()
        for path, expected in [('/status/401', 401), ('/status/403', 403), ('/status/422', 422),
                               ('/missing', 404), ('/failure', 500)]:
            with self.subTest(path=path):
                response = client.get(path, headers={'X-Request-Id': T})
                self.assertEqual(response.status_code, expected)
                self.assertEqual(response.headers['X-Request-Id'], T)
        self.assertEqual(client.delete('/echo', headers={'X-Request-Id': T}).status_code, 405)
        self.assertEqual(len(self.records()), 6)
        self.assertEqual([r['status_code'] for r in self.records()], [401, 403, 422, 404, 500, 405])
        self.assertTrue(all(r['endpoint'] == 'unmatched' for r in (self.records()[3], self.records()[5])))

    def test_cache_exemption_and_unmatched_resource_prefix(self):
        client = self.app.test_client()
        response = client.get('/asset')
        self.assertNotIn('X-Request-Id', response.headers)
        self.assertEqual(response.headers['Cache-Control'], 'public, max-age=99')
        self.assertEqual(self.records(), [])
        response = client.get('/cache')
        self.assertTrue(response.cache_control.private and response.cache_control.no_store)
        self.assertTrue(response.cache_control.no_cache and response.cache_control.must_revalidate)
        self.assertFalse(response.cache_control.public)
        self.assertEqual(response.headers['Vary'], 'Cookie')
        self.assertIn('X-Request-Id', client.get('/static/not-an-endpoint').headers)

    def test_nested_shared_app_context_and_double_teardown(self):
        outside = [(lc._ctx_request_id, 'outer'), (lc._ctx_trace_id, 'legacy-outer'),
                   (lc._ctx_execution_trace_id, 'outer-E'), (_ctx_enqueue_time, 12),
                   (_ctx_scheduled_run_time, 'scheduled')]
        tokens = [(var, var.set(value)) for var, value in outside]
        try:
            with self.app.app_context():
                g.trace_id = 'alias-outer'
                with self.app.test_request_context('/echo', headers={'X-Request-Id': T}):
                    self.app.preprocess_request()
                    self.assertEqual(g.trace_id, T)
                    with self.app.test_request_context('/echo', headers={'X-Request-Id': U}):
                        self.app.preprocess_request()
                        self.assertEqual(g.request_id, U)
                        self.app.do_teardown_request(None)
                        self.app.do_teardown_request(None)
                        self.assertEqual(lc._ctx_request_id.get(), T)
                        self.assertEqual(g.request_id, T)
                    self.assertEqual(lc._ctx_request_id.get(), T)
                    self.app.test_client().get('/asset')
                    self.assertEqual(lc._ctx_request_id.get(), T)
                self.assertEqual(g.trace_id, 'alias-outer')
                self.assertFalse(hasattr(g, 'request_id'))
            for var, value in outside:
                self.assertEqual(var.get(), value)
        finally:
            for var, token in reversed(tokens):
                var.reset(token)

    def test_preserved_client_teardown_and_thread_reuse(self):
        with self.app.test_client() as client:
            self.assertEqual(client.get('/echo', headers={'X-Request-Id': T}).json['id'], T)
            self.assertEqual(client.get('/echo', headers={'X-Request-Id': U}).json['id'], U)
        self.assertFalse(lc._ctx_request_id.get())
        def run(value):
            self.assertFalse(lc._ctx_request_id.get())
            result = self.app.test_client().get('/echo', headers={'X-Request-Id': value}).json['id']
            self.assertFalse(lc._ctx_request_id.get())
            return result
        with ThreadPoolExecutor(max_workers=1) as pool:
            self.assertEqual(list(pool.map(run, [T, U])), [T, U])

    def test_nested_request_reusing_same_wsgi_environ(self):
        with self.app.test_request_context('/echo', headers={'X-Request-Id': T}):
            self.app.preprocess_request()
            parent = request._get_current_object()
            with self.app.request_context(parent.environ):
                self.app.preprocess_request()
                self.assertIsNot(request._get_current_object(), parent)
                self.assertEqual(lc._ctx_request_id.get(), T)
            self.assertEqual(lc._ctx_request_id.get(), T)
        self.assertFalse(lc._ctx_request_id.get())

    def test_greenlet_isolation(self):
        import gevent
        def run(value):
            with self.app.test_request_context('/echo', headers={'X-Request-Id': value}):
                self.app.preprocess_request()
                gevent.sleep(0)
                self.assertEqual(lc._ctx_request_id.get(), value)
            self.assertFalse(lc._ctx_request_id.get())
        jobs = [gevent.spawn(run, value) for value in (T, U)]
        gevent.joinall(jobs, raise_error=True)
        self.assertFalse(lc._ctx_request_id.get())

    def test_summary_masks_execution_residue(self):
        self.app.test_client().get('/execution-residue', headers={'X-Request-Id': T})
        row, = self.records()
        self.assertEqual(row['trace_id'], T)
        self.assertEqual(row['request_id'], T)
        self.assertIsNone(row['execution_trace_id'])
        self.assertIsNone(row['duration_ms'])
        self.assertFalse(lc._ctx_execution_trace_id.get())

    def test_disabled_info_and_unsafe_input_not_logged(self):
        self.logger.setLevel(logging.ERROR)
        self.assertEqual(self.app.test_client().get('/echo').status_code, 200)
        self.assertEqual(self.records(), [])
        self.logger.setLevel(logging.INFO)
        response = self.app.test_client().get('/echo?secret=never-log', headers={'X-Request-Id': 'secret-malformed'})
        row, = self.records()
        self.assertEqual(row['request_id_reason'], 'invalid_length')
        self.assertEqual(row['request_id'], response.headers['X-Request-Id'])
        self.assertNotIn('secret-malformed', self.stream.getvalue())
        self.assertNotIn('never-log', self.stream.getvalue())

    def test_failing_external_handler_preserves_response(self):
        handler = logging.Handler()
        handler.emit = lambda record: (_ for _ in ()).throw(OSError('disk-error-with-secret'))
        self.logger.handlers = [handler]
        with patch('app.request_tracking.report_logging_failure') as fallback:
            response = self.app.test_client().get('/echo', headers={'X-Request-Id': T})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json['id'], T)
            fallback.assert_called_once_with()
        self.assertFalse(lc._ctx_request_id.get())


class TestLoggingHandlers(unittest.TestCase):
    def test_real_setup_json_plain_and_faults(self):
        root = logging.getLogger()
        saved = root.handlers[:], root.level
        app = Flask('b1-log-fixture')
        app_log_saved = app.logger.handlers[:], app.logger.level, app.logger.propagate
        root.handlers = []
        logger = logging.getLogger('b1-log-writer')
        try:
            with tempfile.TemporaryDirectory() as directory:
                logs = Path(directory) / 'datas' / 'logs'
                logs.mkdir(parents=True)
                for json_enabled in ('1', '0'):
                    with patch('app.logging_config.configs', side_effect=lambda key: {'log_level': 'INFO', 'log_json_enabled': json_enabled}[key]):
                        lc.setup_logging(app, directory)
                    token = lc._ctx_request_id.set(T)
                    try:
                        logger.info('business-message-unchanged')
                    finally:
                        lc._ctx_request_id.reset(token)
                    logger.info('outside-scope')
                    contents = (logs / 'info.log').read_text()
                    if json_enabled == '1':
                        rows = [json.loads(line) for line in contents.splitlines()]
                        self.assertEqual(rows[0]['request_id'], T)
                        self.assertIsNone(rows[1]['request_id'])
                        self.assertIn('execution_trace_id', rows[0])
                    else:
                        self.assertIn('request_id=' + T, contents)
                        self.assertIn('request_id=- execution_trace_id=-', contents)
                    handler = root.handlers[0]
                    with patch.object(handler, 'format', side_effect=ValueError('format-secret')), patch('app.logging_config.report_logging_failure') as fallback:
                        logger.info('not-recorded')
                        fallback.assert_called_once_with()
                    with patch.object(handler, 'reopenIfNeeded', side_effect=OSError('disk-secret')), patch('app.logging_config.report_logging_failure') as fallback:
                        logger.info('not-recorded')
                        fallback.assert_called_once_with()
                    root.setLevel(logging.ERROR)
                    before = (logs / 'info.log').read_text()
                    logger.info('suppressed-info')
                    self.assertEqual((logs / 'info.log').read_text(), before)
                    for handler in root.handlers:
                        handler.close()
                    (logs / 'info.log').write_text('')
        finally:
            root.handlers, level = saved
            root.setLevel(level)
            app.logger.handlers, level, app.logger.propagate = app_log_saved
            app.logger.setLevel(level)

    def test_fallback_is_bounded_and_contains_no_exception(self):
        with patch('app.logging_config._last_logging_failure', float('-inf')), patch('app.logging_config.sys.stderr', new_callable=io.StringIO) as stream:
            lc.report_logging_failure()
            lc.report_logging_failure()
            self.assertEqual(len(stream.getvalue().splitlines()), 1)
            self.assertNotIn('Traceback', stream.getvalue())

    def test_canonical_execution_field_can_coexist_with_http(self):
        tokens = [(var, var.set(value)) for var, value in [(lc._ctx_request_id, T), (lc._ctx_execution_trace_id, 'E')]]
        try:
            record = logging.LogRecord('test', logging.INFO, '', 1, 'same-message', (), None)
            lc._ContextInjectFilter().filter(record)
            self.assertEqual(record.request_id, T)
            self.assertEqual(record.execution_trace_id, 'E')
            self.assertEqual(record.getMessage(), 'same-message')
        finally:
            for var, token in reversed(tokens):
                var.reset(token)
