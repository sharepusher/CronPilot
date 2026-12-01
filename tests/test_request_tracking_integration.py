"""Real factory/auth/CSRF/schema/spec checks with a memory-only connection guard."""
import importlib
import io
import json
import logging
import unittest
from pathlib import Path
from unittest.mock import patch

from flask import request_finished
from flask.sessions import SecureCookieSessionInterface
from sqlalchemy.engine import Engine

import app as project
from app.logging_config import _ContextInjectFilter, _CronPilotJsonFormatter
from config import TestingConfig

T = '4ba91ec2-46e3-4622-b727-d016bdc9c38c'


class TestRequestTrackingIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.patches = []
        original_connect = Engine.connect
        def memory_only(engine, *args, **kwargs):
            if engine.url.drivername != 'sqlite' or engine.url.database != ':memory:':
                raise AssertionError('B1 tests forbid non-memory DB access')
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
            cls.app.config.update(SECRET_KEY='b1-isolated-fixture', CSRF_BYPASS_IN_TESTING=False)
            cls.app.logger.addHandler(logging.NullHandler())
            for path in sorted((Path(__file__).resolve().parents[1] / 'datas/model').glob('*.py')):
                importlib.import_module('datas.model.' + path.stem)
            from datas.model.rbac_user import RbacUser
            with cls.app.app_context():
                project.db.create_all()
                user = RbacUser(username='b1-viewer', password_hash='unused', role='viewer',
                                is_active=1, auth_version=1, email='b1@example.invalid',
                                nickname='B1', job_title='tech', create_time=20261105000000)
                project.db.session.add(user)
                project.db.session.commit()
                cls.user_id = user.id
                operator = RbacUser(username='b1-operator', password_hash='unused', role='operator',
                                    is_active=1, auth_version=1, email='operator@example.invalid',
                                    nickname='Operator', job_title='tech', create_time=20261105000000)
                project.db.session.add(operator)
                project.db.session.commit()
                cls.operator_id = operator.id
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

    def test_factory_early_rejections_and_business_envelopes(self):
        client = self.app.test_client()
        response = client.get('/cron_list', headers={'X-Request-Id': T})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['X-Request-Id'], T)
        with client.session_transaction() as session:
            session.update(is_login=True, username='b1-viewer', user_id=self.user_id,
                           role='viewer', auth_version=1, group_ids=[], csrf_token='b1-csrf')
        response = client.get('/rbac/users', headers={'X-Request-Id': T})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.headers['X-Request-Id'], T)
        with client.session_transaction() as session:
            session.update(username='b1-operator', user_id=self.operator_id, role='operator')
        response = client.post('/cron_run_now', data={'id': 0}, headers={'X-Request-Id': T})
        self.assertEqual(response.status_code, 200)  # Existing CSRF business envelope, not a new 403.
        self.assertNotEqual(response.json['errcode'], 0)
        self.assertEqual(response.headers['X-Request-Id'], T)
        response = client.post('/api/cron/status', json={}, headers={'X-Request-Id': T})
        self.assertEqual(response.status_code, 422)
        self.assertEqual(set(response.json), {'errcode', 'errmsg', 'data'})
        self.assertEqual(response.headers['X-Request-Id'], T)
        # Existing development configuration allows token-less API access. Exercise
        # 401 with an explicitly configured token, without changing that policy.
        with patch('configs.configs', return_value='b1-configured-token'):
            response = client.get('/api/cron/query', headers={'X-Request-Id': T})
        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.headers['X-Request-Id'], T)

    def test_existing_openapi_operations_and_resource_exemptions(self):
        client = self.app.test_client()
        response = client.get('/api/openapi.json', headers={'X-Request-Id': T})
        self.assertNotIn('X-Request-Id', response.headers)
        spec = response.json
        business_count = 0
        total = 0
        for path, operations in spec['paths'].items():
            for method, operation in operations.items():
                if method not in {'get', 'post', 'put', 'patch', 'delete', 'head', 'options'}:
                    continue
                total += 1
                headers = [p for p in operation.get('parameters', []) if p.get('name') == 'X-Request-Id']
                if path.startswith('/api/') and path != '/api/test':
                    business_count += 1
                    self.assertEqual(len(headers), 1, path)
                    self.assertFalse(headers[0]['required'])
                    self.assertEqual(headers[0]['in'], 'header')
                    self.assertTrue(all('X-Request-Id' in value['headers'] for value in operation['responses'].values()))
                else:
                    self.assertEqual(headers, [])
        self.assertEqual((total, business_count), (13, 11))
        for path in ['/api/test', '/api/swagger', '/docs/', '/static/js/common-redesign.js', '/metrics']:
            with client.get(path, headers={'X-Request-Id': T}) as resource:
                self.assertNotIn('X-Request-Id', resource.headers, path)

    def finalization_failure(self, stage):
        logger = logging.getLogger('cronpilot.request')
        saved = logger.handlers[:], logger.level, logger.propagate
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.addFilter(_ContextInjectFilter())
        handler.setFormatter(_CronPilotJsonFormatter('%(asctime)s %(levelname)s %(name)s %(message)s'))
        logger.handlers = [handler]
        logger.setLevel(logging.INFO)
        logger.propagate = False
        calls = []

        class FailingSession(SecureCookieSessionInterface):
            def save_session(self, app, value, response):
                calls.append(response.status_code)
                if len(calls) == 1:
                    raise RuntimeError('synthetic real-factory session failure')
                return super().save_session(app, value, response)

        def fail_signal(sender, response, **kwargs):
            calls.append(response.status_code)
            if len(calls) == 1:
                raise RuntimeError('synthetic real-factory signal failure')

        if stage == 'signal':
            request_finished.connect(fail_signal, sender=self.app, weak=False)
        try:
            interface = FailingSession() if stage == 'session' else self.app.session_interface
            with patch.object(self.app, 'session_interface', interface), patch.dict(
                self.app.config, {'PROPAGATE_EXCEPTIONS': False},
            ):
                response = self.app.test_client().post(
                    '/api/cron/status', json={}, headers={'X-Request-Id': T},
                )
            self.assertEqual(response.status_code, 500)
            self.assertEqual(response.headers['X-Request-Id'], T)
            # The existing global 500 handler renders HTML even for API paths.
            # Preserve that behavior; correlation must not invent a new envelope.
            self.assertEqual(response.mimetype, 'text/html')
            self.assertIn('系统繁忙', response.get_data(as_text=True))
            self.assertNotIn('synthetic real-factory', response.get_data(as_text=True))
            row, = [json.loads(line) for line in stream.getvalue().splitlines()]
            self.assertEqual(row['status_code'], 500)
            self.assertEqual(row['request_id'], T)
            self.assertEqual(calls, [422, 500])
        finally:
            request_finished.disconnect(fail_signal, sender=self.app)
            logger.handlers, level, logger.propagate = saved
            logger.setLevel(level)

    def test_factory_session_save_failure(self):
        self.finalization_failure('session')

    def test_factory_finished_signal_failure(self):
        self.finalization_failure('signal')
