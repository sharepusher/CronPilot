"""Final-header regression tests; isolated Flask, no DB/network/scheduler."""
import io
import json
import logging
import sys
import time
import unittest
from unittest.mock import patch

from flask import Flask, Response, request_finished, session, stream_with_context
from flask.sessions import SecureCookieSessionInterface
from werkzeug.test import EnvironBuilder

from app import logging_config as lc
from app.request_tracking import register_request_tracking

T = '4ba91ec2-46e3-4622-b727-d016bdc9c38c'
U = '67f71a8a-67f8-4d81-a4a9-53e6cb418dfa'


class TestFinalResponse(unittest.TestCase):
    def setUp(self):
        self.logger = logging.getLogger('cronpilot.request')
        self.saved = self.logger.handlers[:], self.logger.level, self.logger.propagate
        self.stream = io.StringIO()
        handler = logging.StreamHandler(self.stream)
        handler.addFilter(lc._ContextInjectFilter())
        handler.setFormatter(lc._CronPilotJsonFormatter('%(asctime)s %(levelname)s %(name)s %(message)s'))
        self.logger.handlers = [handler]
        self.logger.setLevel(logging.INFO)
        self.logger.propagate = False
        self.app = Flask('final-response-fixture', static_folder=None)
        self.app.config.update(SECRET_KEY='isolated-final-response-fixture', PROPAGATE_EXCEPTIONS=False)
        self.app.logger.handlers = [logging.NullHandler()]
        self.app.logger.propagate = False
        register_request_tracking(self.app)
        self.app.add_url_rule('/probe', 'probe', lambda: ('same-body', 200))

    def tearDown(self):
        self.logger.handlers, level, self.logger.propagate = self.saved
        self.logger.setLevel(level)

    def records(self):
        return [json.loads(line) for line in self.stream.getvalue().splitlines()]

    def assert_result(self, response, status):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.headers.get('X-Request-Id'), T)
        self.assertTrue(response.cache_control.private and response.cache_control.no_store)
        row, = self.records()
        self.assertEqual(row['status_code'], status)
        self.assertEqual(row['request_id'], T)
        self.assertEqual(row['trace_id'], T)
        self.assertIsNone(row['execution_trace_id'])
        self.assertIsNone(row['duration_ms'])
        self.assertGreaterEqual(row['http_duration_ms'], 0)
        self.assertFalse(lc._ctx_request_id.get())

    def session_failure(self, always):
        class FailingSession(SecureCookieSessionInterface):
            calls = 0
            def save_session(self, app, value, response):
                self.calls += 1
                if always or self.calls == 1:
                    raise RuntimeError('synthetic session save failure')
                return super().save_session(app, value, response)
        self.app.session_interface = FailingSession()
        self.assert_result(self.app.test_client().get('/probe', headers={'X-Request-Id': T}), 500)
        self.assertEqual(self.app.session_interface.calls, 2)

    def test_session_failure_once(self):
        self.session_failure(False)

    def test_session_failure_persistent(self):
        self.session_failure(True)

    def connect(self, receiver):
        request_finished.connect(receiver, sender=self.app, weak=False)
        self.addCleanup(request_finished.disconnect, receiver, self.app)

    def test_signal_modifies_status_and_headers(self):
        def modify(sender, response, **kwargs):
            response.status_code = 503
            response.headers['X-Request-Id'] = U
            response.headers['Cache-Control'] = 'public, max-age=99'
        self.connect(modify)
        self.assert_result(self.app.test_client().get('/probe', headers={'X-Request-Id': T}), 503)

    def signal_failure(self, always):
        calls = []
        def fail(sender, response, **kwargs):
            calls.append(response.status_code)
            if always or len(calls) == 1:
                raise RuntimeError('synthetic request_finished failure')
        self.connect(fail)
        self.assert_result(self.app.test_client().get('/probe', headers={'X-Request-Id': T}), 500)
        self.assertEqual(calls, [200, 500])

    def test_signal_failure_once(self):
        self.signal_failure(False)

    def test_signal_failure_persistent(self):
        self.signal_failure(True)

    def test_after_request_failure(self):
        @self.app.after_request
        def fail(response):
            raise RuntimeError('synthetic after_request failure')
        self.assert_result(self.app.test_client().get('/probe', headers={'X-Request-Id': T}), 500)

    def test_duration_includes_session_save(self):
        clock = {'value': 1.0}
        class ClockSession(SecureCookieSessionInterface):
            def save_session(self, app, value, response):
                clock['value'] = 9.0
                return super().save_session(app, value, response)
        self.app.session_interface = ClockSession()
        with patch('app.request_tracking.time.perf_counter', side_effect=lambda: clock['value']):
            self.assert_result(self.app.test_client().get('/probe', headers={'X-Request-Id': T}), 200)
        self.assertEqual(self.records()[0]['http_duration_ms'], 8000)

    def test_cookies_and_multiple_cache_control_fields(self):
        @self.app.route('/cookies')
        def cookies():
            session['fixture'] = 'value'
            response = Response('same-body')
            response.set_cookie('a', '1')
            response.set_cookie('b', '2')
            response.headers.add('Cache-Control', 'public, max-age=0')
            response.headers.add('Cache-Control', 'no-cache, must-revalidate')
            response.headers['Vary'] = 'Cookie'
            return response
        response = self.app.test_client().get('/cookies', headers={'X-Request-Id': T})
        self.assert_result(response, 200)
        self.assertEqual(len(response.headers.getlist('Set-Cookie')), 3)
        self.assertTrue(response.cache_control.no_cache and response.cache_control.must_revalidate)
        self.assertFalse(response.cache_control.public)
        self.assertEqual(response.headers['Vary'], 'Cookie')
        self.assertEqual(response.data, b'same-body')

    def test_head_options_empty_statuses_and_redirect(self):
        for status in (204, 304, 302):
            self.app.add_url_rule('/s' + str(status), 's' + str(status),
                                  lambda value=status: ('', value, {'Location': '/probe'}))
        client = self.app.test_client()
        for method, path, status in [('HEAD', '/probe', 200), ('OPTIONS', '/probe', 200),
                                     ('GET', '/s204', 204), ('GET', '/s304', 304), ('GET', '/s302', 302)]:
            self.stream.seek(0)
            self.stream.truncate()
            response = client.open(path, method=method, headers={'X-Request-Id': T})
            self.assert_result(response, status)
            if method == 'HEAD' or status in (204, 304):
                self.assertEqual(response.data, b'')

    def test_wsgi_handoff_rejection_is_not_completed(self):
        builder = EnvironBuilder(path='/probe', headers={'X-Request-Id': T})
        self.addCleanup(builder.close)
        def reject(status, headers, exc_info=None):
            raise RuntimeError('server rejected headers')
        with self.assertRaisesRegex(RuntimeError, 'server rejected headers'):
            self.app.wsgi_app(builder.get_environ(), reject)
        self.assertEqual(self.records(), [])
        self.assertFalse(lc._ctx_request_id.get())

    def test_no_formed_response_does_not_log_success(self):
        self.app.config['PROPAGATE_EXCEPTIONS'] = True
        self.app.add_url_rule('/failure', 'failure', lambda: 1 / 0)
        with self.assertRaises(ZeroDivisionError):
            self.app.test_client().get('/failure', headers={'X-Request-Id': T})
        self.assertEqual(self.records(), [])
        self.assertFalse(lc._ctx_request_id.get())

    def test_summary_restores_outer_context_after_teardown(self):
        tokens = [(var, var.set(value)) for var, value in (
            (lc._ctx_request_id, 'outer'), (lc._ctx_trace_id, 'outer-legacy'),
            (lc._ctx_execution_trace_id, 'outer-execution'),
        )]
        try:
            self.app.test_client().get('/probe', headers={'X-Request-Id': T})
            self.assertEqual(lc._ctx_request_id.get(), 'outer')
            self.assertEqual(lc._ctx_execution_trace_id.get(), 'outer-execution')
            self.assertEqual(self.records()[0]['request_id'], T)
            self.assertIsNone(self.records()[0]['execution_trace_id'])
        finally:
            for var, token in reversed(tokens):
                var.reset(token)

    def test_stream_is_not_consumed_and_closes_normally(self):
        events = []
        @self.app.route('/stream')
        def stream():
            def body():
                try:
                    events.append('first')
                    yield b'first'
                    events.append('second')
                    yield b'second'
                finally:
                    events.append('closed')
            return Response(stream_with_context(body()))
        builder = EnvironBuilder(path='/stream', headers={'X-Request-Id': T})
        self.addCleanup(builder.close)
        captured = []
        result = self.app.wsgi_app(builder.get_environ(), lambda status, headers, exc_info=None: captured.append((status, headers)))
        try:
            self.assertEqual(events, [])
            self.assertEqual(len(self.records()), 1)
            self.assertEqual(self.records()[0]['status_code'], 200)
            self.assertEqual(dict(captured[0][1])['X-Request-Id'], T)
            self.assertEqual(next(iter(result)), b'first')
        finally:
            result.close()
        self.assertEqual(events, ['first', 'closed'])
        self.assertFalse(lc._ctx_request_id.get())
        self.assertEqual(len(self.records()), 1)

    def test_stream_body_failure_does_not_rewrite_header_summary(self):
        @self.app.route('/stream-fail')
        def stream_fail():
            def body():
                yield b'first'
                raise RuntimeError('body failed after headers')
            return Response(body())
        builder = EnvironBuilder(path='/stream-fail', headers={'X-Request-Id': T})
        self.addCleanup(builder.close)
        result = self.app.wsgi_app(builder.get_environ(), lambda *args: None)
        try:
            iterator = iter(result)
            self.assertEqual(next(iterator), b'first')
            with self.assertRaisesRegex(RuntimeError, 'body failed'):
                next(iterator)
        finally:
            result.close()
        self.assertEqual([row['status_code'] for row in self.records()], [200])

    def test_wsgi_retry_headers_write_and_iterable_identity(self):
        body = [b'original']
        accepted = []
        def write(data):
            return None

        def inner(environ, start_response):
            environ['cronpilot.request_tracking'] = {
                'tracked': True, 'id': T, 'source': 'header', 'reason': None,
                'method': 'GET', 'endpoint': 'fixture', 'started': time.perf_counter(),
            }
            self.assertIs(start_response('200 OK', []), write)
            try:
                raise RuntimeError('replace buffered headers')
            except RuntimeError:
                info = sys.exc_info()
                self.assertIs(start_response('500 ERROR', [], info), write)
                self.assertIs(accepted[-1][2], info)
            return body
        self.app.wsgi_app = inner
        # Only exercise the WSGI boundary for this protocol fixture. No HTTP
        # request context is entered, so no before/teardown hooks are run.
        register_request_tracking(self.app)
        def accept(status, headers, exc_info=None):
            accepted.append((status, headers, exc_info))
            return write
        self.assertIs(self.app.wsgi_app({}, accept), body)
        self.assertEqual(len(accepted), 2)
        self.assertEqual([row['status_code'] for row in self.records()], [500])
