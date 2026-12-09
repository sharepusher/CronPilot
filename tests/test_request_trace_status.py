"""B5b real factory/DB/signatures; only scheduler application boundary is synthetic."""
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

import tests.test_request_trace_run_now as base
from app import db
from app.services.cron_edit_apply import EditWriteError
from datas.model.cron_infos import CronInfos
from datas.model.rbac_user import RbacUser
from datas.model.task_group import TaskGroup
from datas.model.user_group import UserGroup

T = base.T


class TestStatusTrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base.TestRunNowTrace.setUpClass()
        cls.app = base.TestRunNowTrace.app
        cls.active_id = base.TestRunNowTrace.active_id
        cls.outside_id = base.TestRunNowTrace.outside_id
        cls.group_id = base.TestRunNowTrace.group_id
        cls.user_ids = dict(base.TestRunNowTrace().user_ids)
        try:
            with cls.app.app_context():
                user = RbacUser(username='b5b-admin', role='admin', is_active=1, auth_version=1,
                                email='admin@example.invalid', job_title='tech', nickname='B5b admin')
                user.set_password('b5b-isolated-browser')
                db.session.add(user)
                db.session.flush()
                cls.user_ids['admin'] = user.id
                db.session.add(UserGroup(user_id=user.id, group_id=cls.group_id))
                cls.extra_ids = []
                for name in ('B5b-retire-probe', 'B5b-orphan-probe'):
                    task = CronInfos(task_name=name, scope_type='GROUP', status=1, minute='*/5',
                                     req_url='https://example.invalid/never-executed')
                    db.session.add(task)
                    db.session.flush()
                    cls.extra_ids.append(task.id)
                    db.session.add(TaskGroup(task_id=task.id, group_id=cls.group_id))
                db.session.commit()
        except Exception:
            cls.tearDownClass()
            raise

    @classmethod
    def tearDownClass(cls):
        base.TestRunNowTrace.tearDownClass()

    def setUp(self):
        with self.app.app_context():
            for task_id in [self.active_id] + self.extra_ids:
                task = db.session.get(CronInfos, task_id)
                task.status = 0 if task_id == self.active_id else 1
            db.session.commit()

    def client(self, role='operator'):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session.update(is_login=True, username='b5b-admin' if role == 'admin' else 'b3-' + role,
                           role=role, user_id=self.user_ids[role], group_ids=[self.group_id],
                           auth_version=1, csrf_token='b3-csrf')
        return client

    def post(self, client, path, **data):
        return client.post(path, data=dict(csrf_token='b3-csrf', **data), headers={'X-Request-Id': T})

    def test_status_save_failure_manual_apply_and_actual_detail_get_keep_id(self):
        client = self.client()
        with patch('app.services.cron_status_apply.apply_status', side_effect=[
                EditWriteError('B5b synthetic scheduler uncertain'), '已启动']) as apply:
            first = self.post(client, '/update_status', id=self.active_id, status=1)
            self.assertEqual(first.json['errcode'], 1)
            token = first.json['result']['retry_token']
            retry = self.post(client, '/cron_status_apply', id=self.active_id, status=1, retry_token=token)
            self.assertEqual(retry.json['errcode'], 0)
            self.assertEqual(apply.call_count, 2)
            self.assertTrue(apply.call_args.kwargs['retry'])
            detail = client.get('/task_detail?id=%s&_cp_trace=%s' % (self.active_id, T))
        for response in (first, retry, detail):
            self.assertEqual(response.headers['X-Request-Id'], T)
        self.assertEqual(detail.status_code, 200)
        with self.app.app_context():
            self.assertEqual(db.session.get(CronInfos, self.active_id).status, 1)

    def test_real_check_signature_is_accepted_only_for_same_actor_target_and_revision(self):
        client = self.client()
        check = client.get('/cron_status_check?id=' + str(self.active_id), headers={'X-Request-Id': T})
        self.assertEqual(check.json['errcode'], 0)
        token = check.json['result']['retry_token']
        with patch('app.services.cron_status_apply.apply_status', return_value='已暂停') as apply:
            valid = self.post(client, '/cron_status_apply', id=self.active_id, status=0, retry_token=token)
            self.assertEqual(valid.json['errcode'], 0)
            apply.assert_called_once()
        for actor, target, invalid in ((client, 0, 'x' + token), (self.client('admin'), 0, token), (client, 1, token)):
            with patch('app.services.cron_status_apply.apply_status') as apply:
                response = self.post(actor, '/cron_status_apply', id=self.active_id, status=target, retry_token=invalid)
                self.assertEqual(response.json['errcode'], 1)
                self.assertIn('重试基线无效', response.json['errmsg'])
                apply.assert_not_called()
        with self.app.app_context():
            task = db.session.get(CronInfos, self.active_id)
            task.status = 1
            db.session.commit()
        with patch('app.services.cron_status_apply.apply_status') as apply:
            stale = self.post(client, '/cron_status_apply', id=self.active_id, status=0, retry_token=token)
            self.assertEqual(stale.json['errcode'], 1)
            self.assertIn('旧重试已拒绝', stale.json['errmsg'])
            apply.assert_not_called()

    def test_retire_real_service_writes_with_opt_in_url_and_reschedule_calls_only_scheduler_seam(self):
        job = SimpleNamespace(pending=False, kwargs={})
        scheduler = SimpleNamespace(
            state=1, get_job=Mock(side_effect=[None, job]), add_job=Mock(),
            scheduler=SimpleNamespace(resume_job=Mock(return_value=job)),
        )
        def add_job(*args, **kwargs):
            job.kwargs = kwargs['kwargs']
            return job

        scheduler.add_job.side_effect = add_job
        with patch('app.services.cron_service.scheduler', scheduler), \
                patch('app.services.conditional_jobstore.remove_registration') as cleanup:
            response = self.post(self.client('admin'), '/cron_retire', id=self.extra_ids[0], reason='B5b isolated reason')
            self.assertEqual(response.json['errcode'], 0)
            self.assertEqual(parse_qs(urlsplit(response.json['url']).query)['_cp_trace'], [T])
            cleanup.assert_called_once()
            scheduled = self.post(self.client(), '/cron_reschedule', id=self.extra_ids[1])
            self.assertEqual(scheduled.json['errcode'], 0)
            scheduler.add_job.assert_called_once()
            self.assertEqual(scheduled.headers['X-Request-Id'], T)
        with self.app.app_context():
            task = db.session.get(CronInfos, self.extra_ids[0])
            self.assertEqual(task.status, -1)
            self.assertEqual(task.retire_reason, 'B5b isolated reason')

    def test_current_permissions_scope_and_csrf_reject_before_side_effects(self):
        with patch('app.services.cron_status_apply.apply_status') as apply, \
                patch('app.services.cron_service.scheduler') as scheduler:
            for path in ('/update_status', '/cron_status_apply', '/cron_reschedule'):
                response = self.post(self.client('viewer'), path, id=self.active_id, status=1)
                self.assertEqual(response.status_code, 403)
                denied = self.post(self.client(), path, id=self.outside_id, status=1)
                self.assertEqual(denied.status_code, 403)
            retire = self.post(self.client(), '/cron_retire', id=self.extra_ids[0], reason='denied')
            self.assertEqual(retire.status_code, 403)
            for path in ('/update_status', '/cron_status_apply', '/cron_reschedule', '/cron_retire'):
                csrf = self.client('admin').post(path, data={'id': self.active_id, 'status': 1})
                self.assertEqual(csrf.json['errcode'], 1)
                self.assertIn('CSRF', csrf.json['errmsg'])
            apply.assert_not_called()
            scheduler.remove_job.assert_not_called()
            scheduler.add_job.assert_not_called()
        with self.app.app_context():
            self.assertEqual(db.session.get(CronInfos, self.active_id).status, 0)

    def test_unchanged_target_and_legacy_without_header_keep_original_contract(self):
        client = self.client()
        with patch('app.services.cron_status_apply.apply_status') as apply:
            response = client.post('/update_status', data={'id': self.active_id, 'status': 0, 'csrf_token': 'b3-csrf'})
            self.assertEqual(response.json['errcode'], 0)
            self.assertIn('未变化', response.json['errmsg'])
            self.assertIn('X-Request-Id', response.headers)
            apply.assert_not_called()
