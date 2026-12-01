"""B4a real route/service tests with the existing memory-only fixture guard."""
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from flask import g
from sqlalchemy import select

import tests.test_request_trace_forms as b3
from app import db
from app.request_trace_forms import form_result_url
from datas.model.cron_infos import CronInfos
from datas.model.rbac_user import RbacUser

T = b3.T


class TestTraceB4a(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        b3.TestRequestTraceForms.setUpClass()
        cls.app = b3.TestRequestTraceForms.app
        cls.group_id = b3.TestRequestTraceForms.group_id
        cls.edit_id = b3.TestRequestTraceForms.edit_id
        cls.ids = dict(b3.TestRequestTraceForms.user_ids)
        with cls.app.app_context():
            admin = RbacUser(username='b4-global-admin', role='admin', is_active=1, auth_version=1,
                             nickname='B4 admin', email='admin@example.invalid', job_title='tech')
            admin.set_password('b4-isolated-browser')
            db.session.add(admin)
            db.session.flush()
            cls.ids['admin'] = admin.id
            task = db.session.get(CronInfos, cls.edit_id)
            task.task_keyword = 'B4 task'
            db.session.commit()

    @classmethod
    def tearDownClass(cls):
        b3.TestRequestTraceForms.tearDownClass()

    def client(self, role='admin'):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session.update(is_login=True, username='b4-global-admin' if role == 'admin' else 'b3-' + role,
                           user_id=self.ids[role], role=role, auth_version=1,
                           group_ids=[] if role == 'admin' else [self.group_id], csrf_token='b4-csrf')
        return client

    @staticmethod
    def form(response):
        return BeautifulSoup(response.data, 'html.parser').select_one('form[data-cp-trace-id]:not(#cp-logout-form):not(.auth-logout-form)')

    def payload(self, form):
        result = {}
        for field in form.select('input[name], select[name], textarea[name]'):
            if field.has_attr('disabled') or (field.get('type') in ('checkbox', 'radio') and not field.has_attr('checked')):
                continue
            if field.name == 'select':
                options = field.select('option[selected]') or field.select('option')[:1]
                values = [o.get('value', o.text) for o in options]
                result[field['name']] = values if field.has_attr('multiple') else (values[0] if values else '')
            else:
                result[field['name']] = field.text if field.name == 'textarea' else field.get('value', '')
                # The browser sanitizes an invalid number-input value to empty.
                if field.get('type') == 'number' and result[field['name']] == 'None':
                    result[field['name']] = ''
        return result

    def test_six_entry_forms_have_consistent_action_and_seed(self):
        cases = [('/cron_edit?id=' + str(self.edit_id), 'operator'),
                 ('/cron_retire?id=' + str(self.edit_id), 'admin'),
                 ('/rbac/users/add', 'admin'), ('/rbac/users/edit?id=' + str(self.ids['viewer']), 'admin'),
                 ('/rbac/groups/add', 'admin'), ('/rbac/groups/edit?id=' + str(self.group_id), 'admin')]
        for target, role in cases:
            with self.subTest(target=target):
                response = self.client(role).get(target, headers={'X-Request-Id': T})
                self.assertEqual(response.status_code, 200)
                form = self.form(response)
                self.assertIsNotNone(form)
                self.assertEqual(form['data-cp-trace-id'], T)
                self.assertEqual(parse_qs(urlsplit(form['action']).query)['_cp_trace'], [T])
                self.assertFalse(form.select('[name="_cp_trace"]'))
                if target.startswith('/cron_edit'):
                    self.assertEqual(parse_qs(urlsplit(form['action']).query)['id'], [str(self.edit_id)])

    def test_native_group_failure_and_success_keep_id(self):
        client = self.client()
        response = client.post('/rbac/groups/add?_cp_trace=' + T, data={'name': '', 'csrf_token': 'b4-csrf'})
        self.assertEqual(self.form(response)['data-cp-trace-id'], T)
        response = client.post('/rbac/groups/add?_cp_trace=' + T,
                               data={'name': 'B4 unit created', 'description': 'isolated', 'csrf_token': 'b4-csrf'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(parse_qs(urlsplit(response.location).query)['_cp_trace'], [T])
        result = client.get(response.location)
        self.assertEqual(result.headers['X-Request-Id'], T)

    def test_user_error_echoes_same_signed_baseline_and_trace(self):
        client = self.client()
        page = client.get('/rbac/users/edit?id=' + str(self.ids['viewer']), headers={'X-Request-Id': T})
        form = self.form(page)
        data = self.payload(form)
        token = data['edit_snapshot_token']
        data['email'] = 'invalid email'
        response = client.post(form['action'], data=data)
        echoed = self.form(response)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(echoed['data-cp-trace-id'], T)
        self.assertEqual(echoed.select_one('[name="edit_snapshot_token"]')['value'], token)

    def test_user_noop_native_result_prepares_independent_future_form(self):
        client = self.client()
        page = client.get('/rbac/users/edit?id=' + str(self.ids['viewer']), headers={'X-Request-Id': T})
        form = self.form(page)
        response = client.post(form['action'], data=self.payload(form))
        self.assertEqual(response.status_code, 302)
        query = parse_qs(urlsplit(response.location).query)
        self.assertEqual(query['outcome'], ['no_change'])
        self.assertEqual(query['_cp_trace'], [T])
        result = client.get(response.location)
        self.assertEqual(result.headers['X-Request-Id'], T)
        future = self.form(result)
        self.assertNotEqual(future['data-cp-trace-id'], T)
        self.assertEqual(parse_qs(urlsplit(future['action']).query)['_cp_trace'], [future['data-cp-trace-id']])

    def test_task_noop_and_updated_metadata_use_original_semantics(self):
        client = self.client('operator')
        page = client.get('/cron_edit?id=' + str(self.edit_id), headers={'X-Request-Id': T})
        form = self.form(page)
        data = self.payload(form)
        headers = {'X-Requested-With': 'XMLHttpRequest', 'X-Request-Id': T}
        with patch('app.services.url_security._resolve_host_ips', return_value=['93.184.216.34']):
            response = client.post(form['action'], data=data, headers=headers)
            self.assertEqual(response.json['data']['outcome'], 'no_change', response.json)
            data['task_keyword'] = 'B4 metadata changed'
            response = client.post(form['action'], data=data, headers=headers)
        self.assertEqual(response.json['errcode'], 0, response.json)
        self.assertEqual(parse_qs(urlsplit(response.json['url']).query)['_cp_trace'], [T])
        with self.app.app_context():
            task = db.session.get(CronInfos, self.edit_id)
            self.assertEqual(task.task_keyword, 'B4 metadata changed')
            self.assertEqual(task.status, 0)

    def test_retire_reason_failure_and_success(self):
        client = self.client('admin')
        with self.app.app_context():
            task = CronInfos(task_name='b4-unit-retire', task_keyword='retire fixture', status=0, scope_type='GLOBAL')
            db.session.add(task)
            db.session.commit()
            task_id = task.id
        with patch('app.services.cron_service.scheduler.remove_job'):
            bad = client.post('/cron_retire?_cp_trace=' + T,
                              data={'id': task_id, 'reason': '', 'csrf_token': 'b4-csrf'})
            self.assertNotEqual(bad.json['errcode'], 0)
            good = client.post('/cron_retire?_cp_trace=' + T,
                               data={'id': task_id, 'reason': 'B4 isolated retirement', 'csrf_token': 'b4-csrf'})
        self.assertEqual(good.json['errcode'], 0, good.json)
        self.assertEqual(parse_qs(urlsplit(good.json['url']).query)['_cp_trace'], [T])
        with self.app.app_context():
            self.assertEqual(db.session.get(CronInfos, task_id).status, -1)

    def test_contextprocessor_terminal_seed_is_stable_within_request(self):
        with self.app.test_request_context('/cron_edit?id=1&outcome=already_applied', headers={'X-Request-Id': T}):
            self.app.preprocess_request()
            first, second = {}, {}
            self.app.update_template_context(first)
            self.app.update_template_context(second)
            self.assertEqual(first['cp_trace_form']['id'], second['cp_trace_form']['id'])
            self.assertNotEqual(first['cp_trace_form']['id'], T)
            self.assertEqual(g.request_id, T)

    def test_shared_helpers_do_not_activate_other_batches(self):
        for path in ('/rbac/users/reset_token', '/rbac/groups/add'):
            with self.app.test_request_context(path, method='POST'):
                g.request_id = T
                self.assertEqual(form_result_url('/rbac/users'), '/rbac/users')
        # B6 explicitly registers this sender; an unregistered tag endpoint stays inert.
        with self.app.test_request_context('/rbac/users/reset_token', method='POST', headers={'X-Request-Id': T}):
            g.request_id = T
            self.assertEqual(parse_qs(urlsplit(form_result_url('/rbac/users')).query)['_cp_trace'], [T])
        with self.app.test_request_context('/rbac/tags/create', method='POST', headers={'X-Request-Id': T}):
            g.request_id = T
            self.assertEqual(form_result_url('/rbac/users'), '/rbac/users')

    def test_viewer_and_scope_reverse_paths_still_reject(self):
        client = self.client('viewer')
        for path in ('/cron_edit?id=' + str(self.edit_id), '/rbac/users/add', '/rbac/groups/add'):
            self.assertEqual(client.get(path, headers={'X-Request-Id': T}).status_code, 403)
        response = self.client('operator').post('/cron_edit?_cp_trace=' + T,
                                              data={'id': self.edit_id, 'csrf_token': 'wrong'})
        self.assertNotEqual(response.json['errcode'], 0)
