"""B3 real routes and service writes, isolated memory DB and inert scheduler seam."""
import io
import json
import logging
import unittest
import uuid
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

from bs4 import BeautifulSoup
from sqlalchemy import select

import tests.test_request_tracking_urls_integration as memory_fixture
from app import db
from app.logging_config import _ContextInjectFilter, _CronPilotJsonFormatter
from datas.model.cron_infos import CronInfos
from datas.model.rbac_user import RbacUser
from datas.model.resource_group import ResourceGroup
from datas.model.tag import Tag
from datas.model.task_group import TaskGroup
from datas.model.user_group import UserGroup

T = '4ba91ec2-46e3-4622-b727-d016bdc9c38c'


class TestRequestTraceForms(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        memory_fixture.TestB2Integration.setUpClass()
        cls.app = memory_fixture.TestB2Integration.app
        with cls.app.app_context():
            group = ResourceGroup(name='B3-isolated')
            db.session.add(group)
            db.session.flush()
            cls.group_id = group.id
            cls.user_ids = {}
            for role in ('operator', 'viewer'):
                user = RbacUser(username='b3-' + role, role=role, is_active=1, auth_version=1,
                                email=role + '@example.invalid', job_title='tech', nickname=role)
                user.set_password('b3-isolated-browser')
                db.session.add(user)
                db.session.flush()
                db.session.add(UserGroup(user_id=user.id, group_id=group.id))
                cls.user_ids[role] = user.id
            db.session.add(Tag(name='b3-tag', group_id=group.id))
            task = CronInfos(task_name='b3-edit-fixture', scope_type='GROUP', status=0, minute='*/5',
                             req_url='https://example.com/never-executed')
            db.session.add(task)
            db.session.flush()
            cls.edit_id = task.id
            db.session.add(TaskGroup(task_id=task.id, group_id=group.id))
            db.session.commit()

    @classmethod
    def tearDownClass(cls):
        memory_fixture.TestB2Integration.tearDownClass()

    def client(self, role='operator'):
        client = self.app.test_client()
        with client.session_transaction() as session:
            session.update(is_login=True, username='b3-' + role, role=role,
                           user_id=self.user_ids[role], group_ids=[self.group_id],
                           auth_version=1, csrf_token='b3-csrf')
        return client

    def data(self, name):
        return {'task_name': name, 'task_keyword': 'B3 isolated task', 'ds_ms': '2', 'minute': '*/5',
                'req_url': 'https://example.com/never-executed', 'req_method': 'GET',
                'group_id': str(self.group_id), 'csrf_token': 'b3-csrf'}

    def test_get_seed_adopts_http_root_without_second_generation(self):
        generate = Mock(wraps=uuid.uuid4)
        with patch('app.request_tracking.uuid', SimpleNamespace(uuid4=generate)):
            response = self.client().get('/cron_add')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(generate.call_count, 1)
        form = BeautifulSoup(response.data, 'html.parser').select_one('form[data-cp-trace-id]:not(#cp-logout-form):not(.auth-logout-form)')
        self.assertEqual(form['data-cp-trace-id'], response.headers['X-Request-Id'])
        self.assertEqual(parse_qs(urlsplit(form['action']).query)['_cp_trace'], [response.headers['X-Request-Id']])
        self.assertIsNone(form.select_one('[name="_cp_trace"]'))
        sources = [node.get('src', '') for node in BeautifulSoup(response.data, 'html.parser').select('script[src]')]
        self.assertLess(sources.index('/static/js/request-trace.js'), sources.index('/static/js/common-redesign.js'))
        jquery = BeautifulSoup(response.data, 'html.parser').select_one('script[src="/static/js/jquery.js"]')
        self.assertNotIn('defer', jquery.attrs)

    def test_full_server_chain_logs_one_root_and_zero_downstream_generations(self):
        client = self.client()
        generate = Mock(wraps=uuid.uuid4)
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.addFilter(_ContextInjectFilter())
        handler.setFormatter(_CronPilotJsonFormatter('%(message)s'))
        logger = logging.getLogger('cronpilot.request')
        old_level = logger.level
        logger.setLevel(logging.INFO)
        self.addCleanup(logger.setLevel, old_level)
        with patch.object(logger, 'handlers', [handler]), \
             patch.object(logger, 'propagate', False), \
             patch('app.request_tracking.uuid', SimpleNamespace(uuid4=generate)), \
             patch('app.services.cron_service.register_cron_job') as scheduler, \
             patch('app.services.url_security._resolve_host_ips', return_value=['93.184.216.34']):
            page = client.get('/cron_add')
            rid = page.headers['X-Request-Id']
            self.assertEqual(generate.call_count, 1)
            headers = {'X-Request-Id': rid}
            tag = client.get('/api/tags/suggest?q=b3&group_id=' + str(self.group_id), headers=headers)
            self.assertEqual(tag.status_code, 200)
            self.assertEqual(tag.headers['X-Request-Id'], rid)
            bad = client.post('/cron_add?_cp_trace=' + rid, data={'csrf_token': 'b3-csrf'}, headers=headers)
            self.assertNotEqual(bad.json['errcode'], 0)
            self.assertEqual(bad.headers['X-Request-Id'], rid)
            context = BeautifulSoup(page.data, 'html.parser').select_one('[name="schedule_context"]')['value']
            data = dict(self.data('b3-unit-chain'), schedule_context=context)
            good = client.post('/cron_add?_cp_trace=' + rid, data=data, headers=headers)
            self.assertEqual(good.json['errcode'], 0, good.json)
            self.assertEqual(parse_qs(urlsplit(good.json['url']).query)['_cp_trace'], [rid])
            result = client.get(good.json['url'])
            self.assertEqual(result.status_code, 200)
            self.assertEqual(result.headers['X-Request-Id'], rid)
            self.assertEqual(generate.call_count, 1)
            scheduler.assert_called_once()
        records = [json.loads(line) for line in stream.getvalue().splitlines()]
        self.assertEqual(len(records), 5)
        self.assertTrue(all(row['request_id'] == rid for row in records))
        with self.app.app_context():
            self.assertIsNotNone(db.session.scalar(select(CronInfos).where(CronInfos.task_name == 'b3-unit-chain')))

    def test_native_post_no_js_preserves_json_and_navigation_id(self):
        client = self.client()
        page = client.get('/cron_add')
        context = BeautifulSoup(page.data, 'html.parser').select_one('[name="schedule_context"]')['value']
        with patch('app.request_tracking.uuid') as generate, \
             patch('app.services.cron_service.register_cron_job'), \
             patch('app.services.url_security._resolve_host_ips', return_value=['93.184.216.34']):
            response = client.post('/cron_add?_cp_trace=' + T, data=dict(self.data('b3-unit-native'), schedule_context=context))
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.is_json)
        self.assertEqual(response.json['errcode'], 0, response.json)
        self.assertEqual(response.headers['X-Request-Id'], T)
        self.assertIn('_cp_trace=' + T, response.json['url'])
        generate.uuid4.assert_not_called()

    def test_authentication_forms_now_have_independent_logout_context(self):
        client = self.client()
        # B4b activates auth; each primary context stays distinct from logout.
        for path in ('/rbac/profile', '/rbac/password'):
            response = client.get(path)
            self.assertEqual(response.status_code, 200)
            soup = BeautifulSoup(response.data, 'html.parser')
            primary = soup.select_one('form.js-ajax-form[data-cp-trace-id]')
            logout = soup.select_one('#cp-logout-form')
            self.assertEqual(primary['data-cp-trace-id'], response.headers['X-Request-Id'])
            self.assertNotEqual(primary['data-cp-trace-id'], logout['data-cp-trace-id'])

    def test_existing_id_invalid_carrier_and_independent_loads(self):
        client = self.client()
        response = client.get('/cron_add?_cp_trace=' + T)
        self.assertEqual(response.headers['X-Request-Id'], T)
        form = BeautifulSoup(response.data, 'html.parser').select_one('form[data-cp-trace-id]:not(#cp-logout-form):not(.auth-logout-form)')
        self.assertEqual(form['data-cp-trace-id'], T)
        bad = client.get('/cron_add?_cp_trace=bad&_cp_trace=' + T)
        self.assertNotEqual(bad.headers['X-Request-Id'], T)
        form = BeautifulSoup(bad.data, 'html.parser').select_one('form[data-cp-trace-id]:not(#cp-logout-form):not(.auth-logout-form)')
        self.assertEqual(form['data-cp-trace-id'], bad.headers['X-Request-Id'])
        self.assertNotEqual(client.get('/cron_add').headers['X-Request-Id'], T)

    def test_csrf_scope_and_viewer_denials_preserved(self):
        response = self.client('viewer').get('/cron_add?_cp_trace=' + T)
        self.assertEqual(response.status_code, 403)
        response = self.client().post('/cron_add?_cp_trace=' + T, data={'task_name': 'no-csrf'})
        self.assertNotEqual(response.json['errcode'], 0)
        data = self.data('wrong-scope')
        data['group_id'] = '99999'
        response = self.client().post('/cron_add?_cp_trace=' + T, data=data)
        self.assertNotEqual(response.json['errcode'], 0)
        self.assertEqual(response.headers['X-Request-Id'], T)
