"""B5a real HTTP factory/auth/scope with a labeled, non-network execution boundary."""
import io
import json
import logging
import unittest
import uuid
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from flask import g
from sqlalchemy import select

import tests.test_request_trace_forms as pilot
from app import db
from app.logging_config import _ContextInjectFilter, _CronPilotJsonFormatter
from datas.model.cron_infos import CronInfos
from datas.model.job_log import JobLog
from datas.model.resource_group import ResourceGroup
from datas.model.task_group import TaskGroup
from datas.utils.times import utc_now_hms

T = pilot.T


class TestRunNowTrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pilot.TestRequestTraceForms.setUpClass()
        cls.app = pilot.TestRequestTraceForms.app
        cls.active_id = pilot.TestRequestTraceForms.edit_id
        cls.group_id = pilot.TestRequestTraceForms.group_id
        with cls.app.app_context():
            task = db.session.get(CronInfos, cls.active_id)
            task.task_name, task.task_keyword, task.status = 'B5a-run-now-probe', 'Isolated transport probe', 1
            other_group = ResourceGroup(name='B5a-outside')
            db.session.add(other_group)
            db.session.flush()
            other = CronInfos(task_name='B5a-outside-task', scope_type='GROUP', status=1,
                              minute='*/5', req_url='https://example.invalid/never-executed')
            db.session.add(other)
            db.session.flush()
            db.session.add(TaskGroup(task_id=other.id, group_id=other_group.id))
            cls.outside_id = other.id
            db.session.commit()

    @classmethod
    def tearDownClass(cls):
        pilot.TestRequestTraceForms.tearDownClass()

    def client(self, role='operator'):
        return pilot.TestRequestTraceForms.client(self, role)

    @property
    def user_ids(self):
        return pilot.TestRequestTraceForms.user_ids

    @staticmethod
    def execution_boundary(cron_id, trigger_source='manual'):
        """Synthetic failed run proves endpoint success is not downstream success."""
        row = JobLog(trace_id=str(uuid.uuid4()), cron_info_id=cron_id,
                     content='B5a isolated execution boundary: synthetic HTTP 503; no trigger HTTP sent',
                     status='fail', http_status=503, fail_reason='http_5xx',
                     create_time=utc_now_hms(), take_time='0', trigger_source=trigger_source)
        db.session.add(row)
        db.session.commit()
        return row.id

    def test_both_input_transports_keep_response_contract_and_result_scope(self):
        for query_id in (False, True):
            client = self.client()
            headers = {'X-Request-Id': T}
            data = {'csrf_token': 'b3-csrf'}
            path = '/cron_run_now'
            if query_id:
                path += '?id=' + str(self.active_id)
                headers['X-CSRFToken'] = data.pop('csrf_token')
            else:
                data['id'] = self.active_id
            with patch('app.crons.cron_do', side_effect=self.execution_boundary) as run, \
                    patch('app.request_tracking.uuid', SimpleNamespace(uuid4=Mock(side_effect=AssertionError('downstream generation')))):
                response = client.post(path, data=data, headers=headers)
                self.assertEqual(response.json['errcode'], 0)
                self.assertEqual(response.headers['X-Request-Id'], T)
                run.assert_called_once_with(self.active_id, trigger_source='manual')
                self.assertNotIn('_cp_trace', parse_qs(urlsplit(response.json['url']).query))
                result = client.get(response.json['url'] + '&_cp_trace=' + T)
                self.assertEqual(result.status_code, 200)
                self.assertEqual(result.headers['X-Request-Id'], T)
            with self.app.app_context():
                run_id = int(parse_qs(urlsplit(response.json['url']).query)['id'][0])
                row = db.session.get(JobLog, run_id)
                self.assertEqual(row.status, 'fail')
                self.assertNotEqual(row.trace_id, T)

    def test_file_completion_events_match_post_and_actual_result_get(self):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.addFilter(_ContextInjectFilter())
        handler.setFormatter(_CronPilotJsonFormatter('%(message)s'))
        logger = logging.getLogger('cronpilot.request')
        previous = logger.level
        logger.setLevel(logging.INFO)
        self.addCleanup(logger.setLevel, previous)
        client = self.client()
        with patch.object(logger, 'handlers', [handler]), patch.object(logger, 'propagate', False), \
                patch('app.crons.cron_do', side_effect=self.execution_boundary):
            post = client.post('/cron_run_now?id=' + str(self.active_id), headers={
                'X-Request-Id': T, 'X-CSRFToken': 'b3-csrf'})
            client.get(post.json['url'] + '&_cp_trace=' + T)
        rows = [json.loads(line) for line in stream.getvalue().splitlines()]
        self.assertEqual([(r['method'], r['endpoint']) for r in rows],
                         [('POST', 'main.cron_run_now'), ('GET', 'main.job_log_detail')])
        self.assertTrue(all(r['request_id'] == T for r in rows))

    def test_denials_csrf_and_business_failures_never_call_execution(self):
        with patch('app.crons.cron_do') as run:
            viewer = self.client('viewer').post('/cron_run_now', data={
                'id': self.active_id, 'csrf_token': 'b3-csrf'}, headers={'X-Request-Id': T})
            self.assertEqual(viewer.status_code, 403)
            outside = self.client().post('/cron_run_now', data={
                'id': self.outside_id, 'csrf_token': 'b3-csrf'})
            self.assertEqual(outside.status_code, 403)
            missing_csrf = self.client().post('/cron_run_now', data={'id': self.active_id})
            self.assertNotEqual(missing_csrf.json['errcode'], 0)
            missing = self.client().post('/cron_run_now', data={'id': 999999, 'csrf_token': 'b3-csrf'})
            self.assertNotEqual(missing.json['errcode'], 0)
            run.assert_not_called()
        for status, url in ((0, 'https://example.invalid/never'), (-1, 'https://example.invalid/never'), (1, '')):
            with self.app.app_context():
                task = db.session.get(CronInfos, self.active_id)
                task.status, task.req_url = status, url
                db.session.commit()
            with patch('app.crons.cron_do') as run:
                response = self.client().post('/cron_run_now', data={'id': self.active_id, 'csrf_token': 'b3-csrf'})
                self.assertNotEqual(response.json['errcode'], 0)
                run.assert_not_called()
        with self.app.app_context():
            task = db.session.get(CronInfos, self.active_id)
            task.status, task.req_url = 1, 'https://example.invalid/never-executed'
            db.session.commit()

    def test_legacy_client_and_busy_contract_remain_unchanged(self):
        client = self.client()
        with patch('app.crons.cron_do', return_value=None):
            response = client.post('/cron_run_now', data={'id': self.active_id, 'csrf_token': 'b3-csrf'})
            self.assertEqual(response.json['errcode'], 1)
            self.assertIn('执行中', response.json['errmsg'])
        with patch('app.crons.cron_do', side_effect=self.execution_boundary):
            response = client.post('/cron_run_now', data={'id': self.active_id, 'csrf_token': 'b3-csrf'})
            self.assertEqual(response.json['errcode'], 0)
            self.assertNotIn('_cp_trace', response.json['url'])

    def test_log_details_deny_other_groups_even_with_valid_diagnostic_id(self):
        with self.app.app_context():
            run_id = self.execution_boundary(self.outside_id)
        response = self.client().get('/job_log_detail?id=' + str(run_id) + '&_cp_trace=' + T)
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.headers['X-Request-Id'], T)
