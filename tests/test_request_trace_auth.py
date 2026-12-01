"""B4b real-factory authentication chains; memory-only DB and no outbound I/O."""
import io
import json
import logging
import unittest
import uuid
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup

import tests.test_request_trace_forms as pilot
from app import db
from app.logging_config import _ContextInjectFilter, _CronPilotJsonFormatter
from app.request_trace_forms import auth_result_url
from app.request_tracking_urls import business_values, strip_trace_url
from datas.model.rbac_registration_request import RbacRegistrationRequest
from datas.model.rbac_user import RbacUser

T = pilot.T


def form(response, selector='form[data-cp-trace-id]:not(#cp-logout-form):not(.auth-logout-form)'):
    return BeautifulSoup(response.data, 'html.parser').select_one(selector)


class TestAuthTrace(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pilot.TestRequestTraceForms.setUpClass()
        cls.app = pilot.TestRequestTraceForms.app
        cls.uid = pilot.TestRequestTraceForms.user_ids['viewer']
        cls.group_id = pilot.TestRequestTraceForms.group_id

    @classmethod
    def tearDownClass(cls):
        pilot.TestRequestTraceForms.tearDownClass()

    def setUp(self):
        self.app.config.update(TESTING=True)
        with self.app.app_context():
            user = db.session.get(RbacUser, self.uid)
            user.is_active, user.auth_version, user.must_reset_password = 1, 1, 0
            user.email, user.nickname, user.job_title = 'viewer@example.invalid', 'viewer', 'tech'
            user.set_password('b3-isolated-browser')
            db.session.commit()

    def client(self):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session.update(is_login=True, username='b3-viewer', role='viewer', user_id=self.uid,
                           group_ids=[self.group_id], auth_version=1, csrf_token='auth-csrf')
        return client

    def check_form(self, response, expected=None, selector='form[data-cp-trace-id]:not(#cp-logout-form):not(.auth-logout-form)'):
        self.assertEqual(response.status_code, 200)
        node = form(response, selector)
        self.assertIsNotNone(node)
        rid = node['data-cp-trace-id']
        self.assertEqual(parse_qs(urlsplit(node['action']).query)['_cp_trace'], [rid])
        self.assertNotIn('_cp_form_new', parse_qs(urlsplit(node['action']).query))
        if expected:
            self.assertEqual(rid, expected)
        return node

    def test_protected_get_failed_login_correction_success_and_file_events(self):
        client = self.app.test_client()
        counter = Mock(wraps=uuid.uuid4)
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.addFilter(_ContextInjectFilter())
        handler.setFormatter(_CronPilotJsonFormatter('%(message)s'))
        logger = logging.getLogger('cronpilot.request')
        old_level = logger.level
        logger.setLevel(logging.INFO)
        self.addCleanup(logger.setLevel, old_level)
        target = '/cron_list?task_name=a%26b&page=2&tag=x&tag=#section'
        with patch('app.request_tracking.uuid', SimpleNamespace(uuid4=counter)), \
                patch.object(logger, 'handlers', [handler]), \
                patch.object(logger, 'propagate', False):
            root = client.get(target)
            rid = root.headers['X-Request-Id']
            self.assertEqual(root.status_code, 302)
            page = client.get(root.location)
            node = self.check_form(page, rid)
            self.assertEqual(node.select_one('[name=next]')['value'], target.split('#')[0])
            token = node.select_one('[name=csrf_token]')['value']
            data = dict(username='b3-viewer', password='wrong-password', next=target, csrf_token=token)
            failed = client.post(node['action'], data=data)
            self.assertEqual(failed.status_code, 302)
            retry = client.get(failed.location)
            self.check_form(retry, rid)
            data['password'] = 'b3-isolated-browser'
            success = client.post(node['action'], data=data)
            self.assertEqual(success.status_code, 302)
            parsed = urlsplit(success.location)
            self.assertEqual(parsed.fragment, 'section')
            self.assertEqual(parse_qs(parsed.query, keep_blank_values=True)['tag'], ['x', ''])
            result = client.get(success.location)
            self.assertEqual(result.status_code, 200)
            self.assertEqual(counter.call_count, 1)
            self.assertEqual(result.headers['X-Request-Id'], rid)
        records = [json.loads(line) for line in stream.getvalue().splitlines()]
        self.assertEqual(len(records), 6)
        self.assertTrue(all(r['request_id'] == rid for r in records))
        # Login privilege change still invalidates the old CSRF value.
        response = client.post('/rbac/profile?_cp_trace=' + rid, data={'csrf_token': token})
        self.assertNotEqual(response.json['errcode'], 0)

    def test_logout_is_independent_and_login_result_starts_new_form(self):
        client = self.client()
        page = client.get('/rbac/profile?_cp_trace=' + T)
        main = self.check_form(page, T)
        exit_form = form(page, '#cp-logout-form')
        uid = exit_form['data-cp-trace-id']
        self.assertNotEqual(uid, T)
        self.assertNotEqual(main['action'], exit_form['action'])
        result = client.post(exit_form['action'], data={'csrf_token': 'auth-csrf'})
        self.assertEqual(result.headers['X-Request-Id'], uid)
        self.assertEqual(parse_qs(urlsplit(result.location).query)['_cp_form_new'], ['1'])
        page = client.get(result.location)
        self.assertEqual(page.headers['X-Request-Id'], uid)
        future = self.check_form(page)
        self.assertNotEqual(future['data-cp-trace-id'], uid)
        with client.session_transaction() as session:
            self.assertNotIn('is_login', session)

    def test_completion_marker_is_exact_and_never_grants_authentication(self):
        for marker in ('', '&_cp_form_new=0', '&_cp_form_new=1&_cp_form_new=1', '&_cp_form_new=true'):
            page = self.app.test_client().get('/rbac/login?_cp_trace=' + T + marker)
            self.check_form(page, T)
        client = self.app.test_client()
        page = client.get('/rbac/login?_cp_trace=' + T + '&_cp_form_new=1')
        self.assertEqual(page.headers['X-Request-Id'], T)
        self.assertNotEqual(self.check_form(page)['data-cp-trace-id'], T)
        self.assertEqual(client.get('/rbac/profile').status_code, 302)

    def test_password_error_and_real_success_native_and_ajax(self):
        for ajax in (False, True):
            self.setUp()
            client = self.client()
            headers = {'X-Requested-With': 'XMLHttpRequest'} if ajax else {}
            bad = client.post('/rbac/password?_cp_trace=' + T, data={'csrf_token': 'auth-csrf'}, headers=headers)
            if ajax:
                self.assertNotEqual(bad.json['errcode'], 0)
                self.assertFalse(bad.json['url'])
            else:
                self.check_form(bad, T)
            result = client.post('/rbac/password?_cp_trace=' + T, headers=headers, data={
                'csrf_token': 'auth-csrf', 'old_password': 'b3-isolated-browser',
                'new_password': 'isolated-new-password', 'confirm_password': 'isolated-new-password'})
            target = result.json['url'] if ajax else result.location
            page = client.get(target)
            self.assertEqual(page.headers['X-Request-Id'], T)
            self.assertNotEqual(self.check_form(page)['data-cp-trace-id'], T)
            with client.session_transaction() as session:
                self.assertNotIn('is_login', session)
            with self.app.app_context():
                user = db.session.get(RbacUser, self.uid)
                self.assertTrue(user.check_password('isolated-new-password'))
                self.assertEqual(user.must_reset_password, 0)
                self.assertEqual(user.auth_version, 1)  # Existing password policy is unchanged.

    def test_profile_success_reloads_same_chain_and_prepares_next_form(self):
        for ajax in (False, True):
            client = self.client()
            headers = {'X-Requested-With': 'XMLHttpRequest'} if ajax else {}
            response = client.post('/rbac/profile?_cp_trace=' + T, headers=headers, data={
                'csrf_token': 'auth-csrf', 'nickname': 'Updated profile',
                'email': 'viewer@example.invalid', 'job_title': 'tech'})
            page = client.get(response.json['url']) if ajax else response
            self.assertEqual(page.headers['X-Request-Id'], T)
            self.assertNotEqual(self.check_form(page)['data-cp-trace-id'], T)
            self.assertEqual(form(page, '#cp-logout-form')['data-cp-trace-id'] != T, True)

    def test_registration_real_error_and_pending_success(self):
        client = self.app.test_client()
        page = client.get('/rbac/register?_cp_trace=' + T)
        node = self.check_form(page, T)
        token = node.select_one('[name=csrf_token]')['value']
        self.check_form(client.post(node['action'], data={'csrf_token': token}), T)
        response = client.post(node['action'], data={
            'csrf_token': token, 'email': 'auth-new@example.invalid', 'nickname': 'New applicant',
            'password': 'isolated-registration', 'confirm_password': 'isolated-registration',
            'role': 'viewer', 'group_ids': str(self.group_id), 'job_title': 'tech', 'reason': 'Isolated request'})
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers['X-Request-Id'], T)
        page = client.get(response.location)
        self.assertEqual(page.headers['X-Request-Id'], T)
        self.assertNotEqual(self.check_form(page)['data-cp-trace-id'], T)
        with self.app.app_context():
            self.assertEqual(db.session.query(RbacRegistrationRequest).filter_by(username='auth-new').one().status, 'pending')

    def test_non_testing_profile_gate_and_success_and_independent_logout(self):
        client = self.client()
        with self.app.app_context():
            user = db.session.get(RbacUser, self.uid)
            user.nickname = ''
            db.session.commit()
        with patch.dict(self.app.config, TESTING=False):
            blocked = client.get('/cron_list?_cp_trace=' + T)
            self.assertEqual(urlsplit(blocked.location).path, '/rbac/complete_profile')
            page = client.get(blocked.location)
            primary = self.check_form(page, T)
            exit_form = form(page, '.auth-logout-form')
            exit_id = exit_form['data-cp-trace-id']
            self.assertNotEqual(exit_id, T)
            exit_result = client.post(exit_form['action'], data={'csrf_token': 'auth-csrf'})
            self.assertEqual(exit_result.headers['X-Request-Id'], exit_id)
            self.assertEqual(client.get(exit_result.location).headers['X-Request-Id'], exit_id)
            client = self.client()
            bad = client.post(primary['action'], data={'csrf_token': 'auth-csrf'})
            self.check_form(bad, T)
            result = client.post(primary['action'], data={'csrf_token': 'auth-csrf', 'nickname': 'Completed',
                                 'email': 'viewer@example.invalid', 'job_title': 'tech'})
            self.assertEqual(result.status_code, 302)
            self.assertEqual(parse_qs(urlsplit(result.location).query)['_cp_trace'], [T])
            self.assertEqual(client.get(result.location).status_code, 200)

    def test_csrf_session_versions_and_force_reset_remain_fail_closed(self):
        for version in (None, 0):
            client = self.client()
            with client.session_transaction() as session:
                if version is None:
                    session.pop('auth_version')
                else:
                    session['auth_version'] = version
            response = client.get('/rbac/profile?_cp_trace=' + T)
            self.assertEqual(response.status_code, 302)
            self.assertEqual(parse_qs(urlsplit(response.location).query)['_cp_trace'], [T])
        client = self.client()
        with self.app.app_context():
            user = db.session.get(RbacUser, self.uid)
            user.must_reset_password = 1
            user.nickname = ''
            db.session.commit()
        with patch.dict(self.app.config, TESTING=False):
            response = client.get('/cron_list?_cp_trace=' + T)
            self.assertEqual(urlsplit(response.location).path, '/rbac/password')
            self.check_form(client.get(response.location), T)
        with self.app.app_context():
            db.session.get(RbacUser, self.uid).must_reset_password = 0
            db.session.commit()
        for path in ('/rbac/logout', '/rbac/password', '/rbac/complete_profile'):
            response = client.post(path + '?_cp_trace=' + T)
            self.assertNotEqual(response.json['errcode'], 0)

    def test_context_seed_cache_and_top_level_diagnostic_isolation(self):
        with self.app.test_request_context('/rbac/login?_cp_trace=' + T + '&_cp_form_new=1'):
            self.app.preprocess_request()
            a, b = {}, {}
            self.app.update_template_context(a)
            self.app.update_template_context(b)
            self.assertEqual(a['cp_trace_form'], b['cp_trace_form'])
            self.assertEqual(a['cp_trace_logout'](), b['cp_trace_logout']())
            self.assertNotEqual(a['cp_trace_form']['id'], a['cp_trace_logout']()['id'])
        nested = '/x?a=1&_cp_form_new=1&next=%2Fx%3F_cp_form_new%3D1&b=&_cp_trace=' + T
        self.assertEqual(strip_trace_url(nested), '/x?a=1&next=%2Fx%3F_cp_form_new%3D1&b=')
        with self.app.test_request_context('/x?_cp_form_new=1&a=1&a=', method='POST',
                                           data={'_cp_form_new': '1', 'a': 'form'}):
            values = business_values()
            self.assertNotIn('_cp_form_new', values)
            self.assertEqual(values.getlist('a'), ['1', '', 'form'])
        self.assertEqual(auth_result_url('/rbac/login', completed=True), '/rbac/login')
