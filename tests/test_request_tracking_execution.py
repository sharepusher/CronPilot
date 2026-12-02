"""B7 real scopes/decorated execution; memory DB, scheduler and outbound forbidden."""
import io
import json
import logging
import unittest
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Barrier
from unittest.mock import Mock, patch

from flask import Flask
from sqlalchemy import select

import tests.test_request_trace_forms as fixture
from app import db, scheduler
from app.common.functions import single_task
from app.execution_tracking import trigger_headers
from app.logging_config import (
    _ContextInjectFilter,
    _CronPilotJsonFormatter,
    _ctx_cron_id,
    _ctx_duration_ms,
    _ctx_execution_trace_id,
    _ctx_request_id,
    _ctx_request_id_source,
    _ctx_status,
    _ctx_task_name,
    _ctx_trace_id,
)
from app.metrics import _ctx_enqueue_time, _ctx_scheduled_run_time
from app.request_tracking import register_request_tracking

T = fixture.T


class TestExecutionScope(unittest.TestCase):
    def setUp(self):
        self.config = patch('app.common.functions.configs', return_value={'is_single': '1'})
        self.config.start()
        self.addCleanup(self.config.stop)
        self.variables = (_ctx_request_id, _ctx_trace_id, _ctx_execution_trace_id,
                          _ctx_cron_id, _ctx_task_name, _ctx_duration_ms, _ctx_status,
                          _ctx_enqueue_time, _ctx_scheduled_run_time, _ctx_request_id_source)
        self.values = ('parent', 'legacy-parent', 'parent-E', '42', 'parent-task', 19,
                       'parent-status', 123.0, datetime(2026, 11, 12, tzinfo=timezone.utc), 'parent-source')
        self.tokens = [var.set(value) for var, value in zip(self.variables, self.values)]
        self.addCleanup(self.restore)

    def restore(self):
        for var, token in reversed(list(zip(self.variables, self.tokens))):
            var.reset(token)

    def assert_restored(self):
        self.assertEqual(tuple(var.get() for var in self.variables), self.values)
        self.assertEqual(trigger_headers(), {'user-agent': 'CronPilot'})

    def test_scope_covers_configuration_and_preserves_planned_time(self):
        seen = []

        @single_task()
        def task(cron_id):
            self.assertEqual(_ctx_cron_id.get(), '7')
            self.assertEqual(_ctx_execution_trace_id.get(), '')
            self.assertEqual(_ctx_scheduled_run_time.get(), self.values[-2])
            self.assertGreater(_ctx_enqueue_time.get(), 123)
            self.assertEqual(trigger_headers()['X-Request-Id'], _ctx_request_id.get())
            return _ctx_request_id.get()

        def config():
            seen.append(_ctx_request_id.get())
            return {'is_single': '1'}

        with patch('app.common.functions.configs', side_effect=config):
            result = task(7)
        self.assertEqual(seen, [result])
        self.assertEqual(uuid.UUID(result).version, 4)
        self.assert_restored()

    def test_manual_does_not_allocate_another_root_and_unvalidated_alias_is_rejected(self):
        from flask import g

        import app.execution_tracking as tracking
        app = Flask(__name__)
        register_request_tracking(app)

        @single_task(inherit_http=True)
        def task(cron_id, trigger_source='schedule'):
            return _ctx_request_id.get()

        with app.test_request_context('/', headers={'X-Request-Id': T}):
            app.preprocess_request()
            with patch.object(tracking.uuid, 'uuid4', wraps=uuid.uuid4) as generate:
                self.assertEqual(task(1, 'manual'), T)
                generate.assert_not_called()
                g.request_id = 'not-an-id'
                self.assertNotEqual(task(1, 'manual'), 'not-an-id')
                generate.assert_called_once()
        self.assert_restored()

    def test_config_exception_and_body_exception_restore(self):
        @single_task()
        def task():
            _ctx_execution_trace_id.set('child-E')
            raise ValueError('body-failure')

        with patch('app.common.functions.configs', side_effect=ValueError('config-failure')):
            with self.assertRaisesRegex(ValueError, 'config-failure'):
                task()
        self.assert_restored()
        with self.assertRaisesRegex(ValueError, 'body-failure'):
            task()
        self.assert_restored()

    def test_scope_error_logged_before_restore_and_logging_failure_does_not_mask_it(self):
        @single_task()
        def task():
            raise ValueError('original-failure')

        roots = []
        with patch('app.execution_tracking._logger.exception',
                   side_effect=lambda *a, **kw: roots.append(_ctx_request_id.get())):
            with self.assertRaisesRegex(ValueError, 'original-failure'):
                task()
        self.assertEqual(len(roots), 1)
        self.assertNotEqual(roots[0], 'parent')
        self.assert_restored()
        with patch('app.execution_tracking._logger.exception', side_effect=RuntimeError('logger-failure')), \
                patch('app.execution_tracking.report_logging_failure') as fallback:
            with self.assertRaisesRegex(ValueError, 'original-failure'):
                task()
            fallback.assert_called_once()
        self.assert_restored()

    def test_suppression_and_release_failure_restore(self):
        body = Mock()

        @single_task()
        def task(cron_id):
            body()

        roots = []

        def acquire(*args):
            roots.append(_ctx_request_id.get())
            return None

        with patch('app.common.functions.configs', return_value={'is_single': '0'}), \
                patch('app.common.functions.redis.Redis'), \
                patch('app.common.functions.acquire_task_lock', side_effect=acquire), \
                patch('app.common.functions.release_task_lock') as release:
            self.assertIsNone(task(9))
            body.assert_not_called()
            release.assert_not_called()
        self.assertNotEqual(roots, ['parent'])
        self.assert_restored()
        with patch('app.common.functions.configs', return_value={'is_single': '0'}), \
                patch('app.common.functions.redis.Redis'), \
                patch('app.common.functions.acquire_task_lock', return_value='owned-token'), \
                patch('app.common.functions.release_task_lock', side_effect=ValueError('release-failure')):
            with self.assertRaisesRegex(ValueError, 'release-failure'):
                task(9)
        body.assert_called_once()
        self.assert_restored()

    def test_manual_http_adoption_positional_keyword_and_other_roots(self):
        app = Flask(__name__)
        register_request_tracking(app)

        @single_task(inherit_http=True)
        def task(cron_id, trigger_source='schedule'):
            return _ctx_request_id.get()

        @single_task()
        def maintenance():
            return _ctx_request_id.get()

        with app.test_request_context('/', headers={'X-Request-Id': T}):
            app.preprocess_request()
            self.assertEqual(task(1, 'manual'), T)
            self.assertEqual(task(cron_id=1, trigger_source='manual'), T)
            roots = [task(1), task(1, 'one_shot'), maintenance(), maintenance()]
            self.assertEqual(len(set(roots)), 4)
            self.assertNotIn(T, roots)
            self.assertEqual(_ctx_request_id.get(), T)
        self.assertNotEqual(task(1, 'manual'), T)
        self.assert_restored()

    def test_real_worker_reuse_and_concurrent_workers(self):
        @single_task()
        def task(barrier=None):
            value = _ctx_request_id.get()
            if barrier:
                barrier.wait(timeout=5)
            self.assertEqual(_ctx_request_id.get(), value)
            return value

        def run(barrier=None):
            before = _ctx_request_id.get()
            result = task(barrier)
            self.assertEqual(_ctx_request_id.get(), before)
            return result

        with ThreadPoolExecutor(max_workers=1) as pool:
            a, b = pool.submit(run).result(), pool.submit(run).result()
        self.assertNotEqual(a, b)
        with ThreadPoolExecutor(max_workers=2) as pool:
            barrier = Barrier(2)
            futures = [pool.submit(run, barrier) for _ in range(2)]
            roots = [future.result(timeout=10) for future in futures]
        self.assertNotEqual(*roots)
        self.assert_restored()

    def test_other_production_decorators_own_scopes(self):
        import app.crons as crons
        for name in ('cron_check_db_sleep', 'cron_check', 'cron_del_job_log', 'cron_del_operation_log'):
            roots = []

            def config():
                roots.append(_ctx_request_id.get())
                raise ValueError('stop-before-body')

            with self.subTest(task=name), patch('app.common.functions.configs', side_effect=config):
                with self.assertRaisesRegex(ValueError, 'stop-before-body'):
                    getattr(crons, name)()
                self.assertNotEqual(roots, ['parent'])
                self.assert_restored()


class TestDecoratedExecution(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture.TestRequestTraceForms.setUpClass()
        cls.app = fixture.TestRequestTraceForms.app
        cls.active_id = fixture.TestRequestTraceForms.edit_id
        cls.group_id = fixture.TestRequestTraceForms.group_id
        cls.previous_scheduler_app = getattr(scheduler, 'app', None)
        scheduler.app = cls.app

    @classmethod
    def tearDownClass(cls):
        scheduler.app = cls.previous_scheduler_app
        fixture.TestRequestTraceForms.tearDownClass()

    @property
    def user_ids(self):
        return fixture.TestRequestTraceForms.user_ids

    def client(self, role='operator'):
        return fixture.TestRequestTraceForms.client(self, role)

    def setUp(self):
        from datas.model.cron_infos import CronInfos
        self.original_level = self.app.logger.level
        self.app.logger.setLevel(logging.INFO)
        self.stream = io.StringIO()
        self.handler = logging.StreamHandler(self.stream)
        self.handler.addFilter(_ContextInjectFilter())
        self.handler.setFormatter(_CronPilotJsonFormatter('%(message)s'))
        self.app.logger.addHandler(self.handler)
        self.config = patch('app.common.functions.configs', return_value={'is_single': '1'})
        self.config.start()
        self.addCleanup(self.config.stop)
        with self.app.app_context():
            task = db.session.get(CronInfos, self.active_id)
            task.status, task.req_method = 1, 'GET'
            task.req_url, task.req_body = 'https://example.test/b7?existing=1', ''
            db.session.commit()

    def tearDown(self):
        self.app.logger.removeHandler(self.handler)
        self.app.logger.setLevel(self.original_level)

    def run_http(self, transport, validate=(True, '', '93.184.216.34')):
        with patch('app.crons.validate_and_resolve_url', return_value=validate), \
                patch('app.crons.make_pinned_session', return_value=transport), \
                patch('app.crons.wechat_info_err'):
            return self.client().post('/cron_run_now', headers={'X-Request-Id': T},
                                      data={'id': self.active_id, 'csrf_token': 'b3-csrf'})

    def test_get_post_real_wrapper_and_log_separation(self):
        from app.common.functions import get_cronpilot_sign
        from datas.model.cron_infos import CronInfos
        from datas.model.job_log import JobLog
        from datas.model.job_log_event import JobLogEvent
        for method in ('GET', 'POST'):
            with self.subTest(method=method):
                with self.app.app_context():
                    task = db.session.get(CronInfos, self.active_id)
                    task.req_method = method
                    task.req_body = '{"business": "keep"}'
                    db.session.commit()
                transport = Mock()
                response = Mock(status_code=200, text='ok', content=b'ok')
                response.json.return_value = {'ok': True}
                getattr(transport, method.lower()).return_value = response
                result = self.run_http(transport)
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.json['errcode'], 0)
                self.assertEqual(result.headers['X-Request-Id'], T)
                call = getattr(transport, method.lower()).call_args
                self.assertEqual(call.kwargs['headers'], {'user-agent': 'CronPilot', 'X-Request-Id': T})
                self.assertFalse(call.kwargs['allow_redirects'])
                self.assertGreater(call.kwargs['timeout'], 0)
                params = call.kwargs['params' if method == 'GET' else 'json']
                execution = params['cronpilot_trace_id']
                self.assertNotEqual(execution, T)
                with self.app.app_context():
                    row = db.session.scalar(select(JobLog).where(JobLog.trace_id == execution))
                    self.assertEqual(row.status, 'success')
                    events = db.session.scalars(select(JobLogEvent).where(JobLogEvent.trace_id == execution)).all()
                    self.assertTrue(events)
                    config = self.app.config['CRON_CONFIG']
                    self.assertEqual(params['cronpilot_sign'], get_cronpilot_sign(
                        {'existing': '1', 'cronpilot_trace_id': execution}, config.get('api_key') or ''))
                if method == 'POST':
                    self.assertEqual(params['business'], 'keep')
                records = [json.loads(line) for line in self.stream.getvalue().splitlines()]
                sending = [r for r in records if r.get('event') == 'cron.http_sending'][-1]
                self.assertEqual((sending['request_id'], sending['trace_id'], sending['execution_trace_id']),
                                 (T, T, execution))

    def test_security_rejection_has_no_transport_and_http_parent_restored(self):
        transport = Mock()
        result = self.run_http(transport, (False, 'B7 owned rejection', None))
        self.assertEqual(result.json['errcode'], 0)  # endpoint completed; run failed
        transport.get.assert_not_called()
        transport.post.assert_not_called()
        records = [json.loads(line) for line in self.stream.getvalue().splitlines()]
        self.assertTrue(any(r.get('request_id') == T for r in records))
        self.assertNotEqual(_ctx_request_id.get(), T)

    def test_real_url_security_rejects_loopback_even_with_escape_options(self):
        from app.services.url_security import validate_and_resolve_url
        for config in ({'block_private_ip': '0'}, {'url_ssrf_observe_only': '1'}):
            ok, reason, ip = validate_and_resolve_url('http://127.0.0.1/never', config)
            self.assertFalse(ok)
            self.assertIn('禁止地址', reason)
            self.assertIsNone(ip)

    def test_unique_collision_final_execution_id_and_early_log(self):
        from datas.model.job_log import JobLog
        from datas.utils.times import utc_now_hms
        collision, final = uuid.uuid1(), uuid.uuid1()
        with self.app.app_context():
            db.session.add(JobLog(trace_id=str(collision), cron_info_id=self.active_id,
                                  content='owned collision', status='success', create_time=utc_now_hms()))
            db.session.commit()
        transport = Mock()
        transport.get.return_value = Mock(status_code=200, text='ok', content=b'ok', json=lambda: {})
        with patch('app.crons.uuid.uuid1', side_effect=[collision, final]):
            result = self.run_http(transport)
        self.assertEqual(result.json['errcode'], 0)
        self.assertEqual(transport.get.call_args.kwargs['params']['cronpilot_trace_id'], str(final))
        records = [json.loads(line) for line in self.stream.getvalue().splitlines()]
        start = next(r for r in records if r.get('event') == 'cron.start')
        sending = next(r for r in records if r.get('event') == 'cron.http_sending')
        self.assertIsNone(start['execution_trace_id'])
        self.assertEqual(sending['execution_trace_id'], str(final))
        self.assertEqual(start['request_id'], sending['request_id'])

    def test_network_timeout_is_one_attempt_and_context_restores(self):
        import requests

        from datas.model.job_log import JobLog
        transport = Mock()
        transport.get.side_effect = requests.exceptions.Timeout('owned timeout')
        result = self.run_http(transport)
        self.assertEqual(result.json['errcode'], 0)
        transport.get.assert_called_once()
        with self.app.app_context():
            row = db.session.scalar(select(JobLog).order_by(JobLog.id.desc()))
            self.assertEqual(row.status, 'timeout')
        self.assertNotEqual(_ctx_request_id.get(), T)

    def test_actual_decorated_missing_url_early_return_restores_parent(self):
        from app.crons import cron_do
        from datas.model.cron_infos import CronInfos
        with self.app.app_context():
            task = db.session.get(CronInfos, self.active_id)
            task.req_url = ''
            db.session.commit()
        before = _ctx_request_id.get(), _ctx_execution_trace_id.get()
        with patch('app.crons.make_pinned_session') as transport, patch('app.crons.wechat_info_err'):
            self.assertIsNotNone(cron_do(self.active_id))
            transport.assert_not_called()
        self.assertEqual((_ctx_request_id.get(), _ctx_execution_trace_id.get()), before)
