"""B2 actual factory routes, memory-only database and forbidden scheduler/network."""
import importlib
import logging
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from flask import request
from sqlalchemy.engine import Engine

import app as project
from app.request_tracking_urls import business_args, business_values
from config import TestingConfig

T = '4ba91ec2-46e3-4622-b727-d016bdc9c38c'


class TestB2Integration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patches = []
        original_connect = Engine.connect

        def memory_only(engine, *args, **kwargs):
            if engine.url.drivername != 'sqlite' or engine.url.database != ':memory:':
                raise AssertionError('B2 forbids non-memory databases')
            return original_connect(engine, *args, **kwargs)

        for replacement in (
            patch.object(TestingConfig, 'SQLALCHEMY_DATABASE_URI', 'sqlite:///:memory:'),
            patch.object(TestingConfig, 'CRONPILOT_SCHEDULER_ENABLED', False),
            patch.object(project, 'setup_logging'),
            patch.object(project.scheduler, 'init_app'),
            patch.object(project.scheduler, 'start', side_effect=AssertionError('scheduler forbidden')),
            patch.object(Engine, 'connect', memory_only),
            patch('requests.sessions.Session.request', side_effect=AssertionError('outbound forbidden')),
        ):
            replacement.start()
            cls.patches.append(replacement)
        try:
            cls.app = project.create_app('testing')
            cls.app.config.update(SECRET_KEY='b2-isolated', CSRF_BYPASS_IN_TESTING=False)
            cls.app.logger.addHandler(logging.NullHandler())
            for path in sorted((Path(__file__).resolve().parents[1] / 'datas/model').glob('*.py')):
                importlib.import_module('datas.model.' + path.stem)
            with cls.app.app_context():
                project.db.create_all()
        except Exception:
            cls.tearDownClass()
            raise

    @classmethod
    def tearDownClass(cls):
        if hasattr(cls, 'app'):
            with cls.app.app_context():
                project.db.session.remove()
                project.db.engine.dispose()
        for replacement in reversed(cls.patches):
            replacement.stop()

    def session_client(self, role='operator'):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session.update(is_login=True, username='admin' if role == 'admin' else 'b2-operator',
                           role=role, auth_version=1, group_ids=[], csrf_token='b2-csrf')
        return client

    def test_actual_login_success_and_three_error_branches(self):
        target = '/cron_list?task_name=a%26b&page=2&tag=x&tag=&_cp_trace=' + T
        cleaned = '/cron_list?task_name=a%26b&page=2&tag=x&tag='
        for branch in ('success', 'pending', 'locked', 'failed'):
            with self.subTest(branch=branch):
                client = self.app.test_client()
                with client.session_transaction() as session:
                    session['csrf_token'] = 'b2-csrf'
                auth = {'ok': branch == 'success', 'msg': '错误&信息', 'username': 'b2-operator',
                        'role': 'operator', 'auth_version': 1}
                with patch('app.rbac.views.check_registration_status', return_value={'status': 'pending'} if branch == 'pending' else None), \
                     patch('app.rbac.views.check_login_limit', return_value=(branch == 'locked', '锁定&信息', 60)), \
                     patch('app.rbac.views.authenticate_user', return_value=auth), \
                     patch('app.rbac.views.record_login_failure'), \
                     patch('app.rbac.views.record_login_success'), \
                     patch('app.rbac.views.write_audit_log'):
                    response = client.post('/rbac/login', data={'username': 'b2-operator', 'password': 'unused',
                                                               'next': target, 'csrf_token': 'b2-csrf'})
                self.assertEqual(response.status_code, 302)
                if branch == 'success':
                    from app.request_tracking_urls import strip_trace_url
                    self.assertEqual(strip_trace_url(response.location), cleaned)
                    self.assertEqual(parse_qs(urlsplit(response.location).query)['_cp_trace'],
                                     [response.headers['X-Request-Id']])
                else:
                    query = parse_qs(urlsplit(response.location).query, keep_blank_values=True)
                    self.assertEqual(query['next'], [cleaned])
                    self.assertNotIn('page', query)
                    self.assertEqual(query['_cp_trace'], [response.headers['X-Request-Id']])
                    key = 'reg_username' if branch == 'pending' else 'msg'
                    self.assertIn(key, query)

    def test_actual_login_csrf_and_unsafe_next(self):
        client = self.app.test_client()
        with patch('app.rbac.views.authenticate_user') as authenticate:
            response = client.post('/rbac/login', data={'next': '//evil.test', 'username': 'b2'})
            self.assertNotEqual(response.status_code, 302)
            authenticate.assert_not_called()
        for target in ('//evil.test', '/\\evil.test', '/%2f%2fevil.test'):
            response = client.get('/rbac/login', query_string={'next': target})
            self.assertEqual(response.status_code, 200)
            self.assertIn(b'name="next" value="/cron_list"', response.data)

    def test_seven_q1_runtime_call_sites(self):
        """Call real views; capture their copied mapping before business work proceeds."""
        cases = [('/cron_list', 'GET', 'app.main.views.business_args', 'admin'),
                 ('/job_log_list', 'GET', 'app.main.views.business_args', 'admin'),
                 ('/job_log_all_list', 'GET', 'app.main.views.business_args', 'admin'),
                 ('/operation_log_list', 'GET', 'app.main.views.business_args', 'admin'),
                 ('/cron_add', 'POST', 'app.main.views.business_values', 'operator'),
                 ('/cron_edit', 'POST', 'app.main.views.business_values', 'operator'),
                 ('/api/cron/add', 'POST', 'app.api.views.business_values', None),
                 ('/api/cron/add', 'GET', 'app.api.views.business_values', None)]
        # BaseException intentionally stops before side effects and bypasses view catch-all.
        class Captured(BaseException):
            pass

        from types import SimpleNamespace
        for path, method, symbol, role in cases:
            rows = []
            def capture():
                result = business_args() if symbol.endswith('business_args') else business_values()
                rows.append((result, list(request.args.items(multi=True))))
                raise Captured()
            with self.subTest(path=path), \
                 patch('app.rbac.views.web_session_user_is_valid', return_value=True), \
                 patch('app.rbac.views._password_force_reset', return_value=False), \
                 patch('app.main.views._scope_form_context', return_value={}), \
                 patch('app.main.views.authorize_resource', return_value=None), \
                 patch('app.main.views.db.session.get', return_value=SimpleNamespace(id=1, status=0)), \
                 patch(symbol, side_effect=capture):
                client = self.session_client(role) if role else self.app.test_client()
                with self.assertRaises(Captured):
                    client.open(path + '?id=1&a=query&a=&request_id=42&_cp_trace=' + T, method=method,
                                data={'csrf_token': 'b2-csrf', 'a': 'form', '_cp_trace': 'body'})
                self.assertEqual(len(rows), 1)
                values, original = rows[0]
                self.assertNotIn('_cp_trace', values)
                self.assertEqual(values['request_id'], '42')
                self.assertEqual(values.getlist('a'), ['query', ''] if method == 'GET' else ['query', '', 'form'])
                self.assertIn(('_cp_trace', T), original)

    def test_viewer_reverse_permission_preserved(self):
        client = self.session_client('viewer')
        with patch('app.rbac.views.web_session_user_is_valid', return_value=True), \
             patch('app.rbac.views._password_force_reset', return_value=False), \
             patch('app.rbac.decorators.write_audit_log'):
            response = client.get('/cron_add?_cp_trace=' + T)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.headers['X-Request-Id'], T)
