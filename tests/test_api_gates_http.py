"""HTTP matrix structure and actual socket execution, with exact failure evidence."""
import io
import logging
import tempfile
import threading
import unittest
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from scripts.api_gates.common import ROOT, load, validate_manifest


class HttpManifestTests(unittest.TestCase):
    def test_valid_manifest(self):
        value = load(ROOT / 'contracts/api/http-scenarios.json')
        self.assertEqual(validate_manifest(value, 'http-scenarios'), [])
        ids = [s['id'] for s in value['scenarios']]
        self.assertEqual(len(ids), len(set(ids)))

    def test_unknown_and_external_path(self):
        value = load(ROOT / 'contracts/api/http-scenarios.json')
        value['scenarios'][0]['path'] = '//external.invalid'
        self.assertTrue(validate_manifest(value, 'http-scenarios'))

    def test_arbitrary_status_rejected(self):
        value = load(ROOT / 'contracts/api/http-scenarios.json')
        value['scenarios'][0]['status'] = 500
        self.assertTrue(validate_manifest(value, 'http-scenarios'))

    def test_empty_matrix_rejected(self):
        self.assertTrue(validate_manifest({'schema_version': 1, 'scenarios': []}, 'http-scenarios'))

    def test_exact_permission_rejection(self):
        from scripts.api_gates.http_contract import assess
        s = {'id': 'deny', 'method': 'POST', 'status': 403,
             'json': {'errcode': 1, 'errmsg': '权限不足'}, 'allowed_changes': []}
        self.assertEqual(assess(s, 403, '{"errcode":1,"errmsg":"权限不足"}', {}, []), [])
        failed = assess(s, 200, '{"errcode":1,"errmsg":"服务器内部错误"}', {}, [])
        self.assertIn('http_status', failed)
        self.assertIn('json_errmsg', failed)

    def test_unauthorized_db_mutation(self):
        from scripts.api_gates.http_contract import assess
        s = {'id': 'deny', 'method': 'POST', 'status': 403, 'allowed_changes': []}
        self.assertIn('unexpected_db_side_effect', assess(s, 403, '', {}, ['cron_infos']))
        self.assertEqual(assess(s, 403, '', {}, []), [])

    def test_positive_requires_write(self):
        from scripts.api_gates.http_contract import assess
        s = {'id': 'create', 'method': 'POST', 'status': 200,
             'allowed_changes': ['cron_infos'], 'required_changes': ['cron_infos']}
        self.assertIn('expected_db_side_effect_missing', assess(s, 200, '', {}, []))
        self.assertEqual(assess(s, 200, '', {}, ['cron_infos']), [])

    def test_login_html_not_success_json(self):
        from scripts.api_gates.http_contract import assess
        s = {'id': 'read', 'method': 'GET', 'status': 200, 'json': {'errcode': 0}}
        self.assertIn('json_body', assess(s, 200, '<html>login</html>', {}, []))

    def test_query_count_and_scope(self):
        from scripts.api_gates.http_contract import assess
        s = {'id': 'read-query', 'method': 'GET', 'status': 200, 'json': {'errcode': 0}}
        body = '{"errcode":0,"data":{"count":2,"items":[{"task_name":"outside-task"}]}}'
        failed = assess(s, 200, body, {}, [])
        self.assertIn('query_shape', failed)
        self.assertIn('scope_leak', failed)

    def test_side_effect_guard_mutation_calibration(self):
        from unittest.mock import patch
        with patch('scripts.api_gates.http_contract.assess', return_value=[]):
            with self.assertRaises(AssertionError):
                self.test_unauthorized_db_mutation()


class ServiceLoggingIsolationTests(unittest.TestCase):
    @contextmanager
    def captured_logging(self):
        root = logging.getLogger()
        child = logging.getLogger('owned-api-isolation-child')
        request_logger = logging.getLogger('cronpilot.request')
        with tempfile.TemporaryDirectory(prefix='cp-api-log-sentinel-') as directory:
            path = Path(directory) / 'outside.log'
            stream = io.StringIO()
            file_handler = logging.FileHandler(path)
            stream_handler = logging.StreamHandler(stream)
            formatter = logging.Formatter('%(message)s')
            for handler in (file_handler, stream_handler):
                handler.setFormatter(formatter)
            try:
                with patch.object(root, 'handlers', [file_handler, stream_handler]), \
                        patch.object(root, 'level', logging.INFO), \
                        patch.object(child, 'handlers', [file_handler]), \
                        patch.object(child, 'propagate', False), \
                        patch.object(child, 'level', logging.INFO), \
                        patch.object(child, 'disabled', False), \
                        patch.object(request_logger, 'handlers', []), \
                        patch.object(request_logger, 'propagate', True), \
                        patch.object(request_logger, 'level', logging.INFO), \
                        patch.object(request_logger, 'disabled', False):
                    yield path, stream, child
                    for handler in (file_handler, stream_handler):
                        self.assertIs(handler.formatter, formatter)
                        self.assertFalse(handler._closed)
            finally:
                file_handler.close()
                stream_handler.close()

    @contextmanager
    def observed_service(self):
        from werkzeug.serving import make_server

        from scripts.api_gates.http_resources import service

        real_thread = threading.Thread
        servers, threads = [], []

        def server_factory(*args, **kwargs):
            server = make_server(*args, **kwargs)
            servers.append(server)
            return server

        def thread_factory(*args, **kwargs):
            thread = real_thread(*args, **kwargs)
            threads.append(thread)
            return thread

        try:
            with patch('werkzeug.serving.make_server', side_effect=server_factory), \
                    patch('scripts.api_gates.http_resources.threading', SimpleNamespace(Thread=thread_factory)):
                with service() as resources:
                    self.assertEqual(len(servers), 1)
                    self.assertEqual(len(threads), 1)
                    yield resources, real_thread, threads
        finally:
            for thread in threads:
                self.assertFalse(thread.is_alive(), 'owned server thread must terminate')
            for server in servers:
                self.assertEqual(server.socket.fileno(), -1, 'owned socket must close')

    def assert_owned_query(self, resources, child, threads):
        from scripts.api_gates.http_contract import request

        app, base, tokens, _password, observations = resources
        observed_threads = []

        @app.before_request
        def owned_log_probe():
            observed_threads.append(threading.get_ident())
            logging.getLogger().warning('inside-api-service-root')
            child.warning('inside-api-service-child')

        status, body, _ = request(base, 'GET', '/api/cron/query', token=tokens['operator'])
        self.assertEqual(status, 200)
        import json
        self.assertEqual(json.loads(body)['errcode'], 0)
        self.assertEqual(observed_threads, [threads[0].ident])
        self.assertNotEqual(observed_threads[0], threading.get_ident())
        self.assertEqual(observations[-1]['path'], '/api/cron/query')

    def assert_no_owned_records(self, path, stream):
        for data in (path.read_text(), stream.getvalue()):
            self.assertNotIn('inside-api-service', data, 'owned HTTP logs escaped isolation')
            self.assertNotIn('request.completed', data, 'owned HTTP completion escaped isolation')

    def test_real_http_suppresses_only_owned_service_thread(self):
        original_dispatch = logging.Logger.callHandlers
        with self.captured_logging() as (path, stream, child):
            logging.getLogger().warning('outside-before')
            with self.observed_service() as (resources, real_thread, threads):
                self.assert_owned_query(resources, child, threads)
                ready = threading.Event()

                def unrelated():
                    logging.getLogger().warning('outside-thread')
                    child.warning('outside-child')
                    ready.set()

                worker = real_thread(target=unrelated)
                worker.start()
                self.assertTrue(ready.wait(5))
                worker.join(5)
                self.assertFalse(worker.is_alive())
                self.assert_no_owned_records(path, stream)
            self.assertIs(logging.Logger.callHandlers, original_dispatch)
            logging.getLogger().warning('outside-after')
            self.assertEqual(path.read_text().splitlines(),
                             ['outside-before', 'outside-thread', 'outside-child', 'outside-after'])
            self.assertEqual(stream.getvalue().splitlines(),
                             ['outside-before', 'outside-thread', 'outside-after'])

    def test_failure_exit_restores_dispatch_and_joins_owned_thread(self):
        original_dispatch = logging.Logger.callHandlers
        with self.captured_logging() as (path, stream, child):
            with self.assertRaisesRegex(RuntimeError, '^owned-service-body-failure$'):
                with self.observed_service() as (resources, _real_thread, threads):
                    self.assert_owned_query(resources, child, threads)
                    raise RuntimeError('owned-service-body-failure')
            self.assertIs(logging.Logger.callHandlers, original_dispatch)
            self.assert_no_owned_records(path, stream)
            logging.getLogger().warning('outside-after-error')
            self.assertEqual(path.read_text().splitlines(), ['outside-after-error'])
            self.assertEqual(stream.getvalue().splitlines(), ['outside-after-error'])
