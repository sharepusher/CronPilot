"""Real factory/SSR/partial authorization; memory DB, no live scheduler or outbound."""
import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup
from sqlalchemy import func, select

import tests.test_request_trace_status as fixtures
from app import db
from datas.model.cron_infos import CronInfos
from datas.model.operation_log import OperationLog
from datas.model.rbac_user import RbacUser


class TestRetireButtonPermissions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.TestStatusTrace.setUpClass()
        cls.app = fixtures.TestStatusTrace.app
        cls.task_id = fixtures.TestStatusTrace.extra_ids[0]
        cls.outside_id = fixtures.TestStatusTrace.outside_id
        with cls.app.app_context():
            seed = RbacUser(username='admin', role='admin', is_active=1, auth_version=1,
                            email='seed@example.invalid', job_title='tech', nickname='Seed')
            seed.set_password('retire-isolated-browser')
            db.session.add(seed)
            db.session.commit()
            cls.seed_id = seed.id

    @classmethod
    def tearDownClass(cls):
        fixtures.TestStatusTrace.tearDownClass()

    def setUp(self):
        with self.app.app_context():
            row = db.session.get(CronInfos, self.task_id)
            row.status, row.retire_reason, row.retired_at = 1, None, None
            db.session.commit()

    def client(self, role):
        if role != 'seed':
            return fixtures.TestStatusTrace().client(role)
        client = self.app.test_client()
        with client.session_transaction() as session:
            session.update(is_login=True, username='admin', role='admin', user_id=self.seed_id,
                           auth_version=1, group_ids=[], csrf_token='b3-csrf')
        return client

    def rows(self, client, partial):
        response = client.get('/cron_list', query_string={'partial': '1'} if partial else {})
        self.assertEqual(response.status_code, 200)
        html = response.json['rows'] if partial else response.get_data(as_text=True)
        soup = BeautifulSoup(html, 'html.parser')
        link = soup.select_one('a.tc-name[href="/task_detail?id=%s"]' % self.task_id)
        self.assertIsNotNone(link, 'target task must actually be rendered')
        return link.find_parent('tr')

    def test_role_state_orphan_matrix_for_full_and_partial_rows(self):
        # Each case renders the production template; absence cannot pass on an empty result.
        for role in ('operator', 'viewer', 'seed', 'admin'):
            for status in (1, 0, -1):
                for orphan in (False, True):
                    for partial in (False, True):
                        with self.subTest(role=role, status=status, orphan=orphan, partial=partial):
                            with self.app.app_context():
                                db.session.get(CronInfos, self.task_id).status = status
                                db.session.commit()
                            cache = {'orphan_ids': {self.task_id} if orphan else set(),
                                     'orphan_count': int(orphan), 'total_scanned': 1, 'updated_at': 0}
                            with patch('app.crons._orphan_cache', cache):
                                row = self.rows(self.client(role), partial)
                            actions = row.select('[onclick^="cpRetire("]')
                            self.assertEqual(len(actions), int(role == 'admin' and status != -1))
                            self.assertEqual(len(row.select('.c-div')),
                                             int(role == 'admin' and status != -1 and not orphan))
                            if role == 'operator' and status != -1:
                                if orphan:
                                    self.assertEqual(len(row.select('[onclick^="cpReschedule("]')), 1)
                                else:
                                    self.assertIsNotNone(row.select_one('a[href^="/cron_edit?"]'))
                                    toggle = row.select_one('[onclick^="cpToggleStatus("]')
                                    self.assertEqual(toggle.get_text(), '暂停' if status == 1 else '恢复')
                                    self.assertEqual(len(row.select('[onclick^="cpRunNow("]')), int(status == 1))

    def snapshot(self):
        with self.app.app_context():
            task = db.session.get(CronInfos, self.task_id)
            return (task.status, task.retire_reason, task.retired_at,
                    db.session.scalar(select(func.count()).select_from(OperationLog)))

    def test_operator_direct_get_and_valid_csrf_post_denied_without_protected_writes(self):
        before = self.snapshot()
        client = self.client('operator')
        with patch('app.services.cron_service.scheduler') as scheduler:
            response = client.get('/cron_retire', query_string={'id': self.task_id})
            self.assertEqual(response.status_code, 403)
            response = client.post('/cron_retire', data={'id': self.task_id, 'reason': 'denied',
                                                        'csrf_token': 'b3-csrf'},
                                   headers={'X-Requested-With': 'XMLHttpRequest'})
            self.assertEqual(response.status_code, 403)
            self.assertIn('cron:retire', response.json['errmsg'])
            scheduler.remove_job.assert_not_called()
        self.assertEqual(self.snapshot(), before)

    def test_scoped_admin_outside_denied_and_inside_retire_succeeds(self):
        client = self.client('admin')
        before = self.snapshot()
        with patch('app.services.cron_service.scheduler') as scheduler:
            denied = client.post('/cron_retire', data={'id': self.outside_id, 'reason': 'outside',
                                                      'csrf_token': 'b3-csrf'},
                                 headers={'X-Requested-With': 'XMLHttpRequest'})
            self.assertEqual(denied.status_code, 403)
            self.assertIn('作用域', denied.json['errmsg'])
            scheduler.remove_job.assert_not_called()
            self.assertEqual(self.snapshot(), before)
            good = client.post('/cron_retire', data={'id': self.task_id, 'reason': 'isolated retirement',
                                                    'csrf_token': 'b3-csrf'})
            self.assertEqual(good.status_code, 200)
            self.assertEqual(good.json['errcode'], 0)
            scheduler.remove_job.assert_called_once()
        after = self.snapshot()
        self.assertEqual(after[0:2], (-1, 'isolated retirement'))
        self.assertIsNotNone(after[2])
        self.assertGreater(after[3], before[3])
