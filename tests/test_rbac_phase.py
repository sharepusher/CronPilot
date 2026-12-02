import os
import re
import unittest
from unittest.mock import patch

from apscheduler.jobstores.base import JobLookupError
from flask import Flask, render_template, session

from app import register_hms_filters
from app.main import main as main_blueprint
from app.rbac.context import make_has_perm
from app.rbac.policy import has_permission
from app.rbac.services import get_role_permission_set
from datas.utils.times import str_to_hms, utc_now_hms

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))


class TestRbacLogin(unittest.TestCase):
    def setUp(self):
        app = Flask(
            __name__,
            template_folder=os.path.join(ROOT, 'app', 'templates'),
            static_folder=os.path.join(ROOT, 'app', 'static'),
        )
        app.secret_key = 'test'
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        from app import db
        db.init_app(app)
        register_hms_filters(app)
        app.register_blueprint(main_blueprint)
        from app.rbac import rbac as rbac_blueprint
        app.register_blueprint(rbac_blueprint)
        self.app = app
        self.client = app.test_client()
        with app.app_context():
            from datas.model.rbac_audit_log import RbacAuditLog  # noqa: F401
            from datas.model.rbac_registration_request import RbacRegistrationRequest  # noqa: F401
            from datas.model.rbac_user import RbacUser  # noqa: F401
            db.create_all()

    def test_login_get_renders(self):
        resp = self.client.get('/rbac/login')
        self.assertEqual(resp.status_code, 200)
        self.assertIn('密码', resp.get_data(as_text=True))

    def test_seed_admin_login_redirects_to_next(self):
        with patch(
            'app.rbac.services.configs',
            return_value={'login_pwd': 'changeme'},
        ):
            resp = self.client.post(
                '/rbac/login',
                data={
                    'username': 'admin',
                    'password': 'changeme',
                    'next': '/cron_list?task_name=x',
                },
            )
            self.assertEqual(resp.status_code, 302)
            self.assertIn('/cron_list?task_name=x', resp.headers['Location'])

    def test_empty_username_rejected(self):
        with patch(
            'app.rbac.services.configs',
            return_value={'login_pwd': 'changeme'},
        ):
            resp = self.client.post(
                '/rbac/login',
                data={'password': 'changeme', 'next': '/cron_list'},
                follow_redirects=False,
            )
            self.assertEqual(resp.status_code, 302)
            self.assertIn('msg=', resp.headers['Location'])
            from urllib.parse import unquote
            self.assertIn('用户名', unquote(resp.headers['Location']))


class TestChangeOwnPassword(unittest.TestCase):
    def setUp(self):
        app = Flask(
            __name__,
            template_folder=os.path.join(ROOT, 'app', 'templates'),
            static_folder=os.path.join(ROOT, 'app', 'static'),
        )
        app.secret_key = 'test'
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        from app import db
        db.init_app(app)
        register_hms_filters(app)
        app.register_blueprint(main_blueprint)
        from app.rbac import rbac as rbac_blueprint
        app.register_blueprint(rbac_blueprint)
        self.app = app
        self.client = app.test_client()
        self.db = db
        with app.app_context():
            from datas.model.rbac_audit_log import RbacAuditLog  # noqa: F401
            from datas.model.rbac_user import RbacUser  # noqa: F401
            db.create_all()
            u = RbacUser(username='op1', role='operator', is_active=1, create_time=utc_now_hms())
            u.set_password('oldpass1')
            db.session.add(u)
            db.session.commit()
            self.user_id = u.id

    def _login(self):
        with self.client.session_transaction() as sess:
            sess['is_login'] = True
            sess['username'] = 'op1'
            sess['role'] = 'operator'
            sess['user_id'] = self.user_id
            sess['auth_version'] = 0
            sess['group_ids'] = []

    def test_unauthenticated_redirects_to_login(self):
        resp = self.client.get('/rbac/password')
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/rbac/login', resp.headers['Location'])

    def test_get_renders_form(self):
        self._login()
        resp = self.client.get('/rbac/password')
        self.assertEqual(resp.status_code, 200)
        body = resp.get_data(as_text=True)
        self.assertIn('js-ajax-form', body)
        self.assertIn('js-ajax-submit', body)
        self.assertIn('当前密码', body)

    def test_wrong_old_password_rejected(self):
        self._login()
        resp = self.client.post(
            '/rbac/password',
            data={
                'old_password': 'wrong',
                'new_password': 'newpass1',
                'confirm_password': 'newpass1',
            },
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json().get('errcode'), 1)
        self.assertIn('当前密码', resp.get_json().get('errmsg', ''))

    def test_operator_can_change_own_password(self):
        self._login()
        resp = self.client.post(
            '/rbac/password',
            data={
                'old_password': 'oldpass1',
                'new_password': 'newpass1',
                'confirm_password': 'newpass1',
            },
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.get_json()
        self.assertEqual(data.get('errcode'), 0)
        self.assertIn('/rbac/login', data.get('url', ''))
        self.assertIn('重新登录', data.get('errmsg', ''))
        with self.client.session_transaction() as sess:
            self.assertNotIn('is_login', sess)
        with self.app.app_context():
            from datas.model.rbac_user import RbacUser
            u = self.db.session.get(RbacUser, self.user_id)
            self.assertTrue(u.check_password('newpass1'))
            self.assertFalse(u.check_password('oldpass1'))
            self.assertEqual(u.must_reset_password, 0)


class TestR3Permissions(unittest.TestCase):
    def setUp(self):
        app = Flask(
            __name__,
            template_folder=os.path.join(ROOT, 'app', 'templates'),
            static_folder=os.path.join(ROOT, 'app', 'static'),
        )
        app.secret_key = 'test'
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        from app import db
        db.init_app(app)
        register_hms_filters(app)
        app.register_blueprint(main_blueprint)
        from app.rbac import rbac as rbac_blueprint
        app.register_blueprint(rbac_blueprint)
        self.app = app
        self.client = app.test_client()
        with app.app_context():
            from datas.model.rbac_audit_log import RbacAuditLog  # noqa: F401
            from datas.model.rbac_user import RbacUser
            db.create_all()
            for name, role in (('viewer', 'viewer'), ('operator', 'operator'), ('admin', 'admin')):
                user = RbacUser(id={'viewer': 1, 'operator': 2, 'admin': 3}[name], username=name, role=role, is_active=1)
                user.set_password('test-password')
                db.session.add(user)
            db.session.commit()

    def _login_as(self, role):
        with self.client.session_transaction() as sess:
            sess['is_login'] = True
            sess['role'] = role
            sess['user_id'] = 1
            sess['username'] = role
            sess['auth_version'] = 0

    def test_viewer_cron_write_routes_return_403(self):
        self._login_as('viewer')
        for path in ('/cron_add', '/cron_edit?id=1'):
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 403, path)
        resp = self.client.post('/update_status?id=1')
        self.assertEqual(resp.status_code, 403)

    def test_viewer_log_delete_returns_410(self):
        self._login_as('viewer')
        resp = self.client.post('/job_log_delete', data={'job_log_id': '1'})
        self.assertEqual(resp.status_code, 410)
        resp = self.client.post('/job_batch_delete', data={'id': '1'})
        self.assertEqual(resp.status_code, 410)

    def test_viewer_cron_retire_returns_403(self):
        self._login_as('viewer')
        resp = self.client.get('/cron_retire?id=1')
        self.assertEqual(resp.status_code, 403)

    def test_unauthenticated_redirects_to_rbac_login_with_next(self):
        resp = self.client.get('/cron_list')
        self.assertEqual(resp.status_code, 302)
        loc = resp.headers['Location']
        self.assertIn('/rbac/login?next=', loc)
        from urllib.parse import parse_qs, urlsplit
        self.assertEqual(parse_qs(urlsplit(loc).query)['next'], ['/cron_list'])


class TestLifecycleNoDelete(unittest.TestCase):
    def setUp(self):
        app = Flask(
            __name__,
            template_folder=os.path.join(ROOT, 'app', 'templates'),
            static_folder=os.path.join(ROOT, 'app', 'static'),
        )
        app.secret_key = 'test'
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        from app import db
        db.init_app(app)
        register_hms_filters(app)
        app.register_blueprint(main_blueprint)
        from app.rbac import rbac as rbac_blueprint
        app.register_blueprint(rbac_blueprint)
        self.client = app.test_client()
        self.db = db
        with app.app_context():
            from datas.model.rbac_registration_request import RbacRegistrationRequest  # noqa: F401
            from datas.model.rbac_user import RbacUser
            db.create_all()
            for name, role in (('operator', 'operator'), ('admin', 'admin'), ('ops_admin', 'admin')):
                user = RbacUser(username=name, role=role, is_active=1)
                user.set_password('test-password')
                db.session.add(user)
            db.session.commit()

    def test_operator_cron_del_returns_410(self):
        with self.client.session_transaction() as sess:
            sess['is_login'] = True
            sess['role'] = 'operator'
            sess['username'] = 'operator'
            sess['user_id'] = 1
            sess['auth_version'] = 0
        resp = self.client.post('/cron_batch_del', data={'id': '1'})
        self.assertEqual(resp.status_code, 410)
        resp = self.client.get('/cron_del?id=1')
        self.assertEqual(resp.status_code, 410)

    def test_operator_cannot_retire(self):
        with self.client.session_transaction() as sess:
            sess['is_login'] = True
            sess['role'] = 'operator'
            sess['username'] = 'operator'
            sess['user_id'] = 1
            sess['auth_version'] = 0
        resp = self.client.get('/cron_retire?id=1')
        self.assertEqual(resp.status_code, 403)

    def test_admin_retire_requires_reason_and_writes_fields(self):
        from app import db
        from datas.model.cron_infos import CronInfos

        with self.client.application.app_context():
            db.create_all()
            cif = CronInfos(
                task_name='retire-me',
                task_keyword='说明',
                req_url='https://example.com/x',
                status=1,
                created_at=str_to_hms('2026-01-01 00:00:00'),
                updated_at=str_to_hms('2026-01-01 00:00:00'),
            )
            db.session.add(cif)
            db.session.commit()
            cron_id = cif.id

        with patch('app.services.cron_service.scheduler') as sch:
            sch.remove_job.side_effect = JobLookupError('no job')
            with self.client.session_transaction() as sess:
                sess['is_login'] = True
                sess['role'] = 'admin'
                sess['username'] = 'ops_admin'
                sess['user_id'] = 3
                sess['auth_version'] = 0
            resp = self.client.post(
                '/cron_retire',
                data={'id': str(cron_id)},
            )
            self.assertEqual(resp.status_code, 200)
            payload = resp.get_json()
            self.assertEqual(payload.get('errmsg'), '请填写下线原因')

            resp = self.client.post(
                '/cron_retire',
                data={'id': str(cron_id), 'reason': '测试下线'},
            )
            self.assertEqual(resp.status_code, 200)

        with self.client.application.app_context():
            row = db.session.get(CronInfos, cron_id)
            self.assertEqual(row.status, -1)
            self.assertEqual(row.retire_reason, '测试下线')
            self.assertTrue(row.retired_at)


class TestCronListRetireButtonVisibility(unittest.TestCase):
    """下线动作仅对拥有 cron:retire 的账号展示。"""

    def setUp(self):
        app = Flask(
            __name__,
            template_folder=os.path.join(ROOT, 'app', 'templates'),
            static_folder=os.path.join(ROOT, 'app', 'static'),
        )
        app.secret_key = 'test'
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        from app import db
        db.init_app(app)
        register_hms_filters(app)
        app.register_blueprint(main_blueprint)
        from app.rbac import rbac as rbac_blueprint
        app.register_blueprint(rbac_blueprint)
        self.app = app
        self.client = app.test_client()
        self.db = db
        with app.app_context():
            from datas.model.cron_infos import CronInfos  # noqa: F401
            from datas.model.rbac_registration_request import RbacRegistrationRequest  # noqa: F401
            from datas.model.rbac_user import RbacUser  # noqa: F401
            from datas.model.tag import Tag  # noqa: F401
            from datas.model.task_group import TaskGroup  # noqa: F401
            from datas.model.task_tag import TaskTag  # noqa: F401
            db.create_all()
            for name, role in (('admin', 'admin'), ('ops_admin', 'admin'), ('operator', 'operator'), ('viewer', 'viewer')):
                user = RbacUser(username=name, role=role, is_active=1)
                user.set_password('test-password')
                db.session.add(user)
            cif = CronInfos(
                task_name='visible-retire',
                task_keyword='说明',
                req_url='https://example.com/r',
                status=1,
                created_at=utc_now_hms(),
                updated_at=utc_now_hms(),
            )
            db.session.add(cif)
            db.session.commit()

    def _login(self, role):
        from sqlalchemy import select

        from datas.model.rbac_user import RbacUser
        with self.app.app_context():
            user_id = self.db.session.scalar(
                select(RbacUser.id).where(RbacUser.username == role)
            )
        with self.client.session_transaction() as sess:
            sess['is_login'] = True
            sess['role'] = role
            sess['username'] = role
            sess['user_id'] = user_id
            sess['auth_version'] = 0
            # 全权限 admin 不得用种子用户名 admin（种子无 cron:write/retire）
            sess['username'] = 'ops_admin' if role == 'admin' else role
            sess['group_ids'] = []
            with self.app.app_context():
                sess['user_id'] = self.db.session.scalar(
                    select(RbacUser.id).where(RbacUser.username == sess['username'])
                )

    def test_operator_has_no_retire_action(self):
        self._login('operator')
        html = self.client.get('/cron_list').get_data(as_text=True)
        tbody = html.split('</tbody>')[0].split('id="cp-dashboard-tbody"')[1]
        self.assertNotIn('onclick="cpRetire(', tbody)
        self.assertNotIn('/cron_retire?id=', html)

    def test_viewer_has_no_retire_action(self):
        self._login('viewer')
        html = self.client.get('/cron_list').get_data(as_text=True)
        tbody = html.split('</tbody>')[0].split('id="cp-dashboard-tbody"')[1]
        self.assertNotIn('onclick="cpRetire(', tbody)
        self.assertNotIn('>下线</a>', tbody)

    def test_business_admin_has_retire_action(self):
        self._login('admin')
        html = self.client.get('/cron_list').get_data(as_text=True)
        tbody = html.split('</tbody>')[0].split('id="cp-dashboard-tbody"')[1]
        self.assertIn('onclick="cpRetire(', tbody)
        self.assertIn('>下线</a>', tbody)
        self.assertIn("$.ajax({url: '/cron_retire', type: 'POST'", html)

    def test_seed_admin_has_no_retire_action(self):
        with self.client.session_transaction() as sess:
            sess['is_login'] = True
            sess['role'] = 'admin'
            sess['username'] = 'admin'
            sess['user_id'] = 1
            sess['auth_version'] = 0
            sess['group_ids'] = []
        html = self.client.get('/cron_list').get_data(as_text=True)
        tbody = html.split('</tbody>')[0].split('id="cp-dashboard-tbody"')[1]
        self.assertNotIn('onclick="cpRetire(', tbody)
        self.assertNotIn('>下线</a>', tbody)


class TestNotFound(unittest.TestCase):
    def setUp(self):
        app = Flask(
            __name__,
            template_folder=os.path.join(ROOT, 'app', 'templates'),
            static_folder=os.path.join(ROOT, 'app', 'static'),
        )
        app.secret_key = 'test'
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        from app import db
        db.init_app(app)
        app.config['TESTING'] = True
        app.register_blueprint(main_blueprint)
        from app.rbac import rbac as rbac_blueprint
        app.register_blueprint(rbac_blueprint)
        register_hms_filters(app)
        self.client = app.test_client()
        with app.app_context():
            from datas.model.rbac_user import RbacUser
            db.create_all()
            user = RbacUser(id=1, username='notfound', role='viewer', is_active=1)
            user.set_password('test-password')
            db.session.add(user)
            db.session.commit()

    def test_guest_404_renders_minimal_page(self):
        resp = self.client.get('/__no_such_route__')
        self.assertEqual(resp.status_code, 404)
        body = resp.get_data(as_text=True)
        self.assertIn('页面不存在', body)
        self.assertIn('前往登录', body)
        self.assertNotIn('任务中心', body)

    def test_logged_in_404_renders_nav_and_home_link(self):
        with self.client.session_transaction() as sess:
            sess['is_login'] = True
            sess['username'] = 'notfound'
            sess['user_id'] = 1
            sess['auth_version'] = 0
        resp = self.client.get('/__no_such_route__')
        self.assertEqual(resp.status_code, 404)
        body = resp.get_data(as_text=True)
        self.assertIn('页面不存在', body)
        self.assertIn('返回任务中心', body)
        self.assertIn('任务中心', body)


class TestApiDocReadonly(unittest.TestCase):
    def setUp(self):
        app = Flask(
            __name__,
            template_folder=os.path.join(ROOT, 'app', 'templates'),
            static_folder=os.path.join(ROOT, 'app', 'static'),
        )
        app.secret_key = 'test'
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        from app import db
        db.init_app(app)
        register_hms_filters(app)
        app.register_blueprint(main_blueprint)
        from app.rbac import rbac as rbac_blueprint
        app.register_blueprint(rbac_blueprint)
        self.client = app.test_client()
        with app.app_context():
            from datas.model.rbac_user import RbacUser
            db.create_all()
            user = RbacUser(
                username='viewer',
                role='viewer',
                is_active=1,
                must_reset_password=0,
                create_time=utc_now_hms(),
            )
            user.set_password('viewer-pass')
            db.session.add(user)
            db.session.commit()

    def test_api_doc_page_shows_query_semantic_docs_only(self):
        with self.client.session_transaction() as sess:
            sess['is_login'] = True
            sess['username'] = 'viewer'
            sess['role'] = 'viewer'
            sess['user_id'] = 1
            sess['auth_version'] = 0
            sess['group_ids'] = []
        resp = self.client.get('/api_doc')
        self.assertEqual(resp.status_code, 200)
        body = resp.get_data(as_text=True)
        self.assertIn('API 查询文档（权限内）', body)
        self.assertIn('本页仅展示当前账号权限范围内、且具备"查询语义"的接口', body)
        self.assertIn('/api/test', body)
        self.assertIn('/api/openapi.json', body)
        self.assertIn('/api/cron/query', body)
        self.assertIn('/api/cron/logs', body)
        self.assertIn('/api/cron/detail', body)
        self.assertIn('/api/cron/log/detail', body)
        self.assertIn('调用示例', body)
        self.assertIn('Authorization: Bearer &lt;token&gt;', body)
        self.assertNotIn('/api/auth/token', body)
        self.assertNotIn('/api/cron/status', body)
        self.assertNotIn('暂无可展示的查询接口', body)


class TestRbacUsersManage(unittest.TestCase):
    def setUp(self):
        app = Flask(
            __name__,
            template_folder=os.path.join(ROOT, 'app', 'templates'),
            static_folder=os.path.join(ROOT, 'app', 'static'),
        )
        app.secret_key = 'test'
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        from app import db
        db.init_app(app)
        register_hms_filters(app)
        app.register_blueprint(main_blueprint)
        from app.rbac import rbac as rbac_blueprint
        app.register_blueprint(rbac_blueprint)
        self.app = app
        self.client = app.test_client()
        self.db = db
        with app.app_context():
            from datas.model.rbac_audit_log import RbacAuditLog  # noqa: F401
            from datas.model.rbac_user import RbacUser  # noqa: F401
            from datas.model.resource_group import ResourceGroup  # noqa: F401
            from datas.model.user_group import UserGroup  # noqa: F401
            db.create_all()
            g = ResourceGroup(
                name='Default',

                description='',
                create_time=utc_now_hms(),
            )
            db.session.add(g)
            db.session.commit()
            self.group_id = g.id
            for name, role in (('operator', 'operator'), ('viewer', 'viewer'), ('ops_admin', 'admin')):
                user = RbacUser(username=name, role=role, is_active=1)
                user.set_password('test-password')
                db.session.add(user)
            db.session.commit()

    def _login(self, role='admin', user_id=None):
        username = 'ops_admin' if role == 'admin' else role
        if user_id not in (None, 999):
            from sqlalchemy import select

            from datas.model.rbac_user import RbacUser
            with self.app.app_context():
                username = self.db.session.scalar(
                    select(RbacUser.username).where(RbacUser.id == user_id)
                ) or username
        if user_id is None or user_id == 999:
            from sqlalchemy import select

            from datas.model.rbac_user import RbacUser
            with self.app.app_context():
                user_id = self.db.session.scalar(
                    select(RbacUser.id).where(RbacUser.username == username)
                )
        with self.client.session_transaction() as sess:
            sess['is_login'] = True
            sess['role'] = role
            sess['username'] = username
            if user_id is not None:
                sess['user_id'] = user_id
                sess['auth_version'] = 0

    def _edit_token(self, user_id):
        response = self.client.get('/rbac/users/edit?id=%s' % user_id)
        match = re.search(
            r'name="edit_snapshot_token"\s+value="([^"]+)"',
            response.get_data(as_text=True),
        )
        self.assertIsNotNone(match)
        return match.group(1)

    def test_operator_users_list_403(self):
        self._login('operator')
        resp = self.client.get('/rbac/users')
        self.assertEqual(resp.status_code, 403)

    def test_admin_create_and_list_users(self):
        self._login('admin')
        resp = self.client.post(
            '/rbac/users/add',
            data={
                'username': 'alice',
                'role': 'viewer',
                'group_ids': str(self.group_id),
                'job_title': 'tech',
            },
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertEqual(payload.get('errcode'), 0)
        self.assertEqual(payload.get('url'), '/rbac/users')
        resp = self.client.get('/rbac/users')
        self.assertEqual(resp.status_code, 200)
        body = resp.get_data(as_text=True)
        self.assertIn('alice', body)
        self.assertIn('待重置', body)
        with self.app.app_context():
            from sqlalchemy import select

            from app.rbac.services import DEFAULT_USER_PASSWORD
            from datas.model.rbac_user import RbacUser
            alice = self.db.session.scalars(
                select(RbacUser).where(RbacUser.username == 'alice')
            ).first()
            self.assertIsNotNone(alice)
            self.assertEqual(alice.must_reset_password, 1)
            self.assertTrue(alice.check_password(DEFAULT_USER_PASSWORD))

    def test_add_form_has_ajax_submit_button(self):
        self._login('admin')
        resp = self.client.get('/rbac/users/add')
        body = resp.get_data(as_text=True)
        self.assertIn('js-ajax-form', body)
        self.assertIn('js-ajax-submit', body)
        self.assertIn('changeme', body)
        self.assertNotIn('name="password"', body)

    def test_native_post_add_redirects_to_list(self):
        """无 Ajax 头时成功应 302 回列表，避免浏览器落在裸 JSON 页。"""
        self._login('admin')
        resp = self.client.post(
            '/rbac/users/add',
            data={
                'username': 'bob',
                'role': 'viewer',
                'group_ids': str(self.group_id),
                'job_title': 'tech',
            },
        )
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/rbac/users', resp.headers['Location'])

    def test_edit_role_keeps_existing_group_without_unique_conflict(self):
        from sqlalchemy import select

        from datas.model.rbac_user import RbacUser
        from datas.model.user_group import UserGroup

        with self.app.app_context():
            user = RbacUser(username='davy', role='viewer', is_active=1, create_time=utc_now_hms())
            user.set_password('x')
            self.db.session.add(user)
            self.db.session.commit()
            user_id = user.id
            self.db.session.add(UserGroup(user_id=user_id, group_id=self.group_id))
            self.db.session.commit()

        self._login('admin', user_id=999)
        token = self._edit_token(user_id)
        resp = self.client.post(
            '/rbac/users/edit',
            data={
                'id': str(user_id),
                'edit_snapshot_token': token,
                'role': 'operator',
                'is_active': '0',
                'group_ids': str(self.group_id),
                'email': '',
                'job_title': 'tech',
            },
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json().get('errcode'), 0)
        with self.app.app_context():
            user = self.db.session.get(RbacUser, user_id)
            rows = self.db.session.scalars(
                select(UserGroup).where(UserGroup.user_id == user_id)
            ).all()
            self.assertEqual(user.role, 'operator')
            self.assertEqual([row.group_id for row in rows], [self.group_id])

    def test_cannot_disable_last_admin(self):
        from sqlalchemy import select

        from app.rbac.services import update_user
        from datas.model.rbac_user import RbacUser

        with self.app.app_context():
            # Keep this scenario to exactly one enabled administrator.  The
            # class fixture seeds ``ops_admin`` for other tests, so demote it
            # before creating the dedicated last-admin subject.
            seeded_admin = self.db.session.scalar(
                select(RbacUser).where(RbacUser.username == 'ops_admin')
            )
            seeded_admin.role = 'viewer'
            admin = RbacUser(username='solo', role='admin', is_active=1, create_time=utc_now_hms())
            admin.set_password('x')
            self.db.session.add(admin)
            self.db.session.commit()
            admin_id = admin.id

        with self.app.test_request_context('/rbac/users/edit', method='POST'):
            result = update_user(admin_id, role='viewer', is_active=1)
        self.assertFalse(result['ok'])
        self.assertIn('最后一名', result['msg'])
        with self.app.app_context():
            updated = self.db.session.get(RbacUser, admin_id)
            self.assertEqual(updated.role, 'admin')
            self.assertEqual(updated.is_active, 1)

    def test_cannot_disable_self(self):
        from datas.model.rbac_user import RbacUser

        with self.app.app_context():
            a1 = RbacUser(username='a1', role='admin', is_active=1, create_time=utc_now_hms())
            a1.set_password('x')
            a2 = RbacUser(username='a2', role='admin', is_active=1, create_time=utc_now_hms())
            a2.set_password('x')
            self.db.session.add_all([a1, a2])
            self.db.session.commit()
            self_id = a1.id

        self._login('admin', user_id=self_id)
        edit = self.client.post(
            '/rbac/users/edit',
            data={'id': str(self_id), 'role': 'admin', 'is_active': '0'},
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(edit.status_code, 200)
        self.assertIn('修改密码', edit.get_json().get('errmsg', ''))
        resp = self.client.post(
            '/rbac/users/set_active',
            data={'id': str(self_id), 'is_active': '0', 'reason': '自测停用'},
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertIn('当前登录', resp.get_json().get('errmsg', ''))

    def test_cannot_disable_seed_admin_via_set_active_or_edit(self):
        """全局业务管理员可编辑种子，但任何路径不可停用种子 admin。"""
        from datas.model.rbac_user import RbacUser

        with self.app.app_context():
            seed = RbacUser(username='admin', role='admin', is_active=1, create_time=utc_now_hms())
            seed.set_password('x')
            global_admin = RbacUser(
                username='globalbiz', role='admin', is_active=1, create_time=utc_now_hms()
            )
            global_admin.set_password('x')
            self.db.session.add_all([seed, global_admin])
            self.db.session.commit()
            seed_id = seed.id
            actor_id = global_admin.id

        self._login('admin', user_id=actor_id)
        with self.client.session_transaction() as sess:
            sess['username'] = 'globalbiz'
            sess['group_ids'] = []
        resp = self.client.post(
            '/rbac/users/set_active',
            data={'id': str(seed_id), 'is_active': '0', 'reason': '试图停用种子'},
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.get_json().get('errcode'), 1)
        self.assertIn('系统管理员账号不可停用', resp.get_json().get('errmsg', ''))

        token = self._edit_token(seed_id)
        edit = self.client.post(
            '/rbac/users/edit',
            data={
                'id': str(seed_id),
                'edit_snapshot_token': token,
                'role': 'admin',
                'is_active': '0',
                'group_ids': '__ALL__',
                'email': '',
                'nickname': '',
                'job_title': 'tech',
            },
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(edit.status_code, 200)
        self.assertEqual(edit.get_json().get('errcode'), 0)

        with self.app.app_context():
            seed = self.db.session.get(RbacUser, seed_id)
            self.assertEqual(seed.is_active, 1)

        # 列表不展示种子停用按钮；编辑页状态只读
        listing = self.client.get('/rbac/users')
        body = listing.get_data(as_text=True)
        self.assertNotIn('aria-label="停用用户 admin"', body)
        edit_page = self.client.get('/rbac/users/edit?id=%s' % seed_id)
        edit_body = edit_page.get_data(as_text=True)
        self.assertIn('状态不可在编辑页修改', edit_body)
        self.assertNotIn('name="is_active"', edit_body)


class TestForcedPasswordReset(unittest.TestCase):
    """新建用户强制改密 + 管理员触发重置。"""

    def setUp(self):
        app = Flask(
            __name__,
            template_folder=os.path.join(ROOT, 'app', 'templates'),
            static_folder=os.path.join(ROOT, 'app', 'static'),
        )
        app.secret_key = 'test'
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        from app import db
        db.init_app(app)
        register_hms_filters(app)
        app.register_blueprint(main_blueprint)
        from app.rbac import rbac as rbac_blueprint
        app.register_blueprint(rbac_blueprint)
        self.app = app
        self.client = app.test_client()
        self.db = db
        with app.app_context():
            from datas.model.cron_infos import CronInfos  # noqa: F401
            from datas.model.rbac_audit_log import RbacAuditLog  # noqa: F401
            from datas.model.rbac_user import RbacUser
            from datas.model.resource_group import ResourceGroup
            from datas.model.tag import Tag  # noqa: F401
            from datas.model.task_group import TaskGroup  # noqa: F401
            from datas.model.task_tag import TaskTag  # noqa: F401
            from datas.model.user_group import UserGroup  # noqa: F401
            db.create_all()
            g = ResourceGroup(
                name='Default',

                description='',
                create_time=utc_now_hms(),
            )
            db.session.add(g)
            admin = RbacUser(
                username='mgr',
                role='admin',
                is_active=1,
                must_reset_password=0,
                create_time=utc_now_hms(),
            )
            admin.set_password('admin-pass')
            existing = RbacUser(
                username='oldie',
                role='viewer',
                is_active=1,
                must_reset_password=0,
                create_time=utc_now_hms(),
            )
            existing.set_password('oldie-pass')
            db.session.add_all([admin, existing])
            db.session.commit()
            self.group_id = g.id
            self.admin_id = admin.id
            self.existing_id = existing.id

    def _login_session(self, username, role, user_id, group_ids=None):
        with self.client.session_transaction() as sess:
            sess['is_login'] = True
            sess['username'] = username
            sess['role'] = role
            sess['user_id'] = user_id
            sess['auth_version'] = 0
            sess['group_ids'] = list(group_ids or [])

    def _edit_token(self, user_id):
        response = self.client.get('/rbac/users/edit?id=%s' % user_id)
        match = re.search(
            r'name="edit_snapshot_token"\s+value="([^"]+)"',
            response.get_data(as_text=True),
        )
        self.assertIsNotNone(match)
        return match.group(1)

    def test_existing_user_not_migrated_to_force_reset(self):
        with self.app.app_context():
            from datas.model.rbac_user import RbacUser
            u = self.db.session.get(RbacUser, self.existing_id)
            self.assertEqual(u.must_reset_password, 0)
        resp = self.client.post(
            '/rbac/login',
            data={'username': 'oldie', 'password': 'oldie-pass', 'next': '/cron_list'},
        )
        self.assertEqual(resp.status_code, 302)
        self.assertIn('/cron_list', resp.headers['Location'])

    def test_new_user_login_forces_password_change(self):
        from app.rbac.services import DEFAULT_USER_PASSWORD

        self._login_session('mgr', 'admin', self.admin_id)
        resp = self.client.post(
            '/rbac/users/add',
            data={
                'username': 'newbie',
                'role': 'viewer',
                'group_ids': str(self.group_id),
                'job_title': 'tech',
                'password': 'ignored-secret',
            },
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(resp.get_json().get('errcode'), 0)
        with self.client.session_transaction() as sess:
            sess.clear()
        login = self.client.post(
            '/rbac/login',
            data={
                'username': 'newbie',
                'password': DEFAULT_USER_PASSWORD,
                'next': '/cron_list',
            },
        )
        self.assertEqual(login.status_code, 302)
        self.assertIn('/rbac/password', login.headers['Location'])
        blocked = self.client.get('/cron_list')
        self.assertEqual(blocked.status_code, 302)
        self.assertIn('/rbac/password', blocked.headers['Location'])
        form = self.client.get('/rbac/password')
        self.assertEqual(form.status_code, 200)
        body = form.get_data(as_text=True)
        self.assertIn('须先修改密码', body)
        self.assertNotIn('返回任务中心', body)

    def test_failed_reset_keeps_force_and_success_clears(self):
        from app.rbac.services import DEFAULT_USER_PASSWORD, create_user, set_user_groups

        with self.app.app_context():
            created = create_user('force_me', 'viewer')
            self.assertTrue(created['ok'])
            set_user_groups(created['user_id'], [self.group_id], role='viewer')
            user_id = created['user_id']

        login = self.client.post(
            '/rbac/login',
            data={'username': 'force_me', 'password': DEFAULT_USER_PASSWORD},
        )
        self.assertIn('/rbac/password', login.headers['Location'])
        fail = self.client.post(
            '/rbac/password',
            data={
                'old_password': 'wrong',
                'new_password': 'newpass1',
                'confirm_password': 'newpass1',
            },
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(fail.get_json().get('errcode'), 1)
        with self.app.app_context():
            from datas.model.rbac_user import RbacUser
            u = self.db.session.get(RbacUser, user_id)
            self.assertEqual(u.must_reset_password, 1)
        blocked = self.client.get('/cron_list')
        self.assertEqual(blocked.status_code, 302)
        self.assertIn('/rbac/password', blocked.headers['Location'])

        ok = self.client.post(
            '/rbac/password',
            data={
                'old_password': DEFAULT_USER_PASSWORD,
                'new_password': 'newpass1',
                'confirm_password': 'newpass1',
            },
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(ok.get_json().get('errcode'), 0)
        with self.app.app_context():
            from datas.model.rbac_user import RbacUser
            u = self.db.session.get(RbacUser, user_id)
            self.assertEqual(u.must_reset_password, 0)
            self.assertTrue(u.check_password('newpass1'))
        relogin = self.client.post(
            '/rbac/login',
            data={'username': 'force_me', 'password': 'newpass1', 'next': '/cron_list'},
        )
        self.assertEqual(relogin.status_code, 302)
        self.assertIn('/cron_list', relogin.headers['Location'])
        self.assertEqual(self.client.get('/cron_list').status_code, 200)

    def test_admin_trigger_reset_restricts_active_session(self):
        from app.rbac.services import DEFAULT_USER_PASSWORD

        with self.app.app_context():
            from datas.model.rbac_user import RbacUser
            target = RbacUser(
                username='session_user',
                role='operator',
                is_active=1,
                must_reset_password=0,
                create_time=utc_now_hms(),
            )
            target.set_password('live-pass')
            self.db.session.add(target)
            self.db.session.commit()
            target_id = target.id

        self._login_session('session_user', 'operator', target_id, [self.group_id])
        self.assertEqual(self.client.get('/cron_list').status_code, 200)

        admin_client = self.app.test_client()
        with admin_client.session_transaction() as sess:
            sess['is_login'] = True
            sess['username'] = 'mgr'
            sess['role'] = 'admin'
            sess['user_id'] = self.admin_id
            sess['auth_version'] = 0
            sess['group_ids'] = []
        reset = admin_client.post(
            '/rbac/users/reset_password?id=%s' % target_id,
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(reset.get_json().get('errcode'), 0)
        with self.app.app_context():
            from datas.model.rbac_user import RbacUser
            u = self.db.session.get(RbacUser, target_id)
            self.assertEqual(u.must_reset_password, 1)
            self.assertTrue(u.check_password(DEFAULT_USER_PASSWORD))
            self.assertFalse(u.check_password('live-pass'))

        blocked = self.client.get('/cron_list')
        self.assertEqual(blocked.status_code, 302)
        self.assertIn('/rbac/password', blocked.headers['Location'])
        ajax_blocked = self.client.get(
            '/cron_list',
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(ajax_blocked.get_json().get('errcode'), 1)
        self.assertIn('/rbac/password', ajax_blocked.get_json().get('url', ''))

    def test_admin_cannot_reset_self(self):
        self._login_session('mgr', 'admin', self.admin_id)
        resp = self.client.post(
            '/rbac/users/reset_password?id=%s' % self.admin_id,
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(resp.get_json().get('errcode'), 1)
        self.assertIn('当前登录', resp.get_json().get('errmsg', ''))

    def test_user_can_reset_own_token_on_api_token_page(self):
        from app.rbac.services import issue_user_api_token

        with self.app.app_context():
            issued = issue_user_api_token(self.existing_id)
            self.assertTrue(issued['ok'])
            old_token = issued['token']

        self._login_session('oldie', 'viewer', self.existing_id, [self.group_id])
        page = self.client.get('/rbac/api_token')
        self.assertEqual(page.status_code, 200)
        body = page.get_data(as_text=True)
        self.assertIn('重置', body)
        self.assertIn('/rbac/api_token/reset', body)

        reset = self.client.post(
            '/rbac/api_token/reset',
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(reset.get_json().get('errcode'), 0)
        self.assertIn('/rbac/api_token', reset.get_json().get('url', ''))
        with self.app.app_context():
            from datas.model.rbac_user import RbacUser
            user = self.db.session.get(RbacUser, self.existing_id)
            self.assertNotEqual(user.api_token, old_token)
            self.assertTrue(bool(user.api_token_expires_at))

    def test_edit_ignores_password_field(self):
        self._login_session('mgr', 'admin', self.admin_id)
        token = self._edit_token(self.existing_id)
        resp = self.client.post(
            '/rbac/users/edit',
            data={
                'id': str(self.existing_id),
                'edit_snapshot_token': token,
                'role': 'viewer',
                'is_active': '1',
                'group_ids': str(self.group_id),
                'email': '',
                'nickname': '',
                'job_title': 'tech',
                'password': 'hacked-pass',
            },
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(resp.get_json().get('errcode'), 0)
        with self.app.app_context():
            from datas.model.rbac_user import RbacUser
            u = self.db.session.get(RbacUser, self.existing_id)
            self.assertTrue(u.check_password('oldie-pass'))
            self.assertFalse(u.check_password('hacked-pass'))
            self.assertEqual(u.must_reset_password, 0)

    def test_users_list_shows_reset_and_reactivate_actions(self):
        with self.app.app_context():
            from datas.model.rbac_user import RbacUser
            disabled = RbacUser(
                username='paused',
                role='viewer',
                is_active=0,
                must_reset_password=1,
                status_reason='请假停用',
                create_time=utc_now_hms(),
            )
            disabled.set_password('x')
            self.db.session.add(disabled)
            self.db.session.commit()
            disabled_id = disabled.id

        self._login_session('mgr', 'admin', self.admin_id)
        html = self.client.get('/rbac/users').get_data(as_text=True)
        # 启用用户仍有重置密码按钮（Redesign 为 icon + data-tooltip）
        self.assertIn('data-tooltip="重置密码"', html)
        self.assertIn('/rbac/users/reset_password?id=%s' % self.existing_id, html)
        # 停用用户：无重置密码/Token/编辑按钮，只有查看
        self.assertNotIn('/rbac/users/reset_password?id=%s' % disabled_id, html)
        self.assertIn('data-tooltip="查看信息"', html)
        self.assertIn('cp-opacity-60', html)
        self.assertIn('请假停用', html)
        # 启用用户有查看详情 icon
        self.assertIn('data-tooltip="查看详情"', html)
        self.assertIn('修改密码', html)
        self.assertIn('/rbac/password', html)
        self.assertIn('账号/角色不可自改', html)

    def test_cannot_edit_self_via_users_edit(self):
        self._login_session('mgr', 'admin', self.admin_id)
        resp = self.client.get(
            '/rbac/users/edit?id=%s' % self.admin_id,
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(resp.get_json().get('errcode'), 1)
        self.assertIn('修改密码', resp.get_json().get('errmsg', ''))
        self.assertIn('/rbac/password', resp.get_json().get('url', ''))
        post = self.client.post(
            '/rbac/users/edit',
            data={
                'id': str(self.admin_id),
                'role': 'viewer',
                'is_active': '1',
                'group_ids': str(self.group_id),
            },
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(post.get_json().get('errcode'), 1)
        with self.app.app_context():
            from datas.model.rbac_user import RbacUser
            u = self.db.session.get(RbacUser, self.admin_id)
            self.assertEqual(u.role, 'admin')

    def test_set_active_requires_reason_and_can_reactivate(self):
        self._login_session('mgr', 'admin', self.admin_id)
        form = self.client.get(
            '/rbac/users/set_active?id=%s&is_active=0' % self.existing_id
        )
        self.assertEqual(form.status_code, 200)
        body = form.get_data(as_text=True)
        self.assertIn('停用缘由', body)
        self.assertIn('js-ajax-submit', body)

        missing = self.client.post(
            '/rbac/users/set_active',
            data={'id': str(self.existing_id), 'is_active': '0', 'reason': ''},
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(missing.get_json().get('errcode'), 1)
        self.assertIn('缘由', missing.get_json().get('errmsg', ''))

        disable = self.client.post(
            '/rbac/users/set_active',
            data={
                'id': str(self.existing_id),
                'is_active': '0',
                'reason': '违规操作暂停',
            },
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(disable.get_json().get('errcode'), 0)
        with self.app.app_context():
            from sqlalchemy import select

            from datas.model.rbac_audit_log import RbacAuditLog
            from datas.model.rbac_user import RbacUser
            u = self.db.session.get(RbacUser, self.existing_id)
            self.assertEqual(u.is_active, 0)
            self.assertEqual(u.status_reason, '违规操作暂停')
            row = self.db.session.scalars(
                select(RbacAuditLog).where(RbacAuditLog.action == 'user:disable')
            ).first()
            self.assertIsNotNone(row)
            self.assertIn('违规操作暂停', row.resource or '')

        # 停用后不可恢复启用（"停用不可恢复"策略）
        enable = self.client.post(
            '/rbac/users/set_active',
            data={
                'id': str(self.existing_id),
                'is_active': '1',
                'reason': '问题已处理，恢复使用',
            },
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(enable.get_json().get('errcode'), 1)
        self.assertIn('不可恢复', enable.get_json().get('errmsg', ''))
        with self.app.app_context():
            from datas.model.rbac_user import RbacUser
            u = self.db.session.get(RbacUser, self.existing_id)
            self.assertEqual(u.is_active, 0)  # 仍为停用状态

    def test_cannot_disable_self_via_set_active(self):
        self._login_session('mgr', 'admin', self.admin_id)
        resp = self.client.post(
            '/rbac/users/set_active',
            data={
                'id': str(self.admin_id),
                'is_active': '0',
                'reason': '自测停用',
            },
            headers={'X-Requested-With': 'XMLHttpRequest'},
        )
        self.assertEqual(resp.get_json().get('errcode'), 1)
        self.assertIn('当前登录', resp.get_json().get('errmsg', ''))


class TestRbacAuditLogs(unittest.TestCase):
    def setUp(self):
        app = Flask(
            __name__,
            template_folder=os.path.join(ROOT, 'app', 'templates'),
            static_folder=os.path.join(ROOT, 'app', 'static'),
        )
        app.secret_key = 'test'
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        from app import db
        db.init_app(app)
        register_hms_filters(app)
        app.register_blueprint(main_blueprint)
        from app.rbac import rbac as rbac_blueprint
        app.register_blueprint(rbac_blueprint)
        self.app = app
        self.client = app.test_client()
        self.db = db
        with app.app_context():
            from datas.model.rbac_audit_log import RbacAuditLog  # noqa: F401
            from datas.model.rbac_user import RbacUser
            db.create_all()
            for name, role in (('admin', 'admin'), ('operator', 'operator')):
                user = RbacUser(username=name, role=role, is_active=1)
                user.set_password('test-password')
                db.session.add(user)
            db.session.commit()

    def _login(self, role='admin'):
        from sqlalchemy import select

        from datas.model.rbac_user import RbacUser
        with self.app.app_context():
            user_id = self.db.session.scalar(
                select(RbacUser.id).where(RbacUser.username == role)
            )
        with self.client.session_transaction() as sess:
            sess['is_login'] = True
            sess['role'] = role
            sess['username'] = role
            sess['user_id'] = user_id
            sess['auth_version'] = 0

    def test_operator_audit_logs_403(self):
        self._login('operator')
        resp = self.client.get('/rbac/audit-logs')
        self.assertEqual(resp.status_code, 403)

    def test_admin_lists_audit_rows(self):
        from datas.model.rbac_audit_log import RbacAuditLog

        with self.app.app_context():
            self.db.session.add(
                RbacAuditLog(
                    username='admin',
                    user_id=1,
                    action='user:login',
                    resource='admin',
                    ip='127.0.0.1',
                    status='allow',
                    create_time=str_to_hms('2026-07-14 10:00:00'),
                )
            )
            self.db.session.commit()

        self._login('admin')
        resp = self.client.get('/rbac/audit-logs')
        self.assertEqual(resp.status_code, 200)
        body = resp.get_data(as_text=True)
        self.assertIn('登录成功', body)
        self.assertIn('admin', body)
        self.assertIn('账号 admin', body)
        self.assertIn('允许', body)
        self.assertNotIn('js-ajax-form', body)
        self.assertNotIn('legacy_admin', body)

    def test_audit_labels_unit(self):
        from app.rbac.services import (
            audit_action_label,
            audit_resource_label,
            audit_status_label,
        )
        self.assertEqual(audit_action_label('user:login'), '登录')
        self.assertEqual(audit_status_label('deny'), '拒绝')
        self.assertEqual(
            audit_resource_label('permission:deny', 'user:manage'),
            '缺少权限 user:manage',
        )
        self.assertEqual(audit_action_label('unknown:x'), 'unknown:x')


class TestRbacTriangularAcceptance(unittest.TestCase):
    """阶段 7：viewer / operator / admin 真实登录矩阵。"""

    def setUp(self):
        app = Flask(
            __name__,
            template_folder=os.path.join(ROOT, 'app', 'templates'),
            static_folder=os.path.join(ROOT, 'app', 'static'),
        )
        app.secret_key = 'test'
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        from app import db
        db.init_app(app)
        register_hms_filters(app)
        app.register_blueprint(main_blueprint)
        from app.rbac import rbac as rbac_blueprint
        app.register_blueprint(rbac_blueprint)
        self.app = app
        self.client = app.test_client()
        self.db = db
        app.config['CRON_CONFIG'] = {'is_dev': '0'}
        with app.app_context():
            from datas.model.cron_infos import CronInfos  # noqa: F401
            from datas.model.operation_log import OperationLog  # noqa: F401
            from datas.model.rbac_audit_log import RbacAuditLog  # noqa: F401
            from datas.model.rbac_user import RbacUser
            from datas.model.resource_group import ResourceGroup  # noqa: F401
            from datas.model.tag import Tag  # noqa: F401
            from datas.model.task_group import TaskGroup  # noqa: F401
            from datas.model.task_tag import TaskTag  # noqa: F401
            from datas.model.user_group import UserGroup  # noqa: F401
            db.create_all()
            for name, role, pwd in (
                ('tri_admin', 'admin', 'admin-pass'),
                ('tri_op', 'operator', 'op-pass'),
                ('tri_view', 'viewer', 'view-pass'),
            ):
                u = RbacUser(username=name, role=role, is_active=1, create_time=utc_now_hms())
                u.set_password(pwd)
                db.session.add(u)
            db.session.commit()

    def _login(self, username, password):
        with self.client.session_transaction() as sess:
            sess.clear()
        return self.client.post(
            '/rbac/login',
            data={'username': username, 'password': password, 'next': '/cron_list'},
        )

    def test_viewer_operator_admin_route_matrix(self):
        # viewer：只读
        self.assertEqual(self._login('tri_view', 'view-pass').status_code, 302)
        self.assertEqual(self.client.get('/cron_list').status_code, 200)
        self.assertEqual(self.client.get('/cron_add').status_code, 403)
        self.assertEqual(self.client.get('/cron_retire?id=1').status_code, 403)
        self.assertEqual(self.client.get('/rbac/users').status_code, 403)
        self.assertEqual(self.client.get('/rbac/audit-logs').status_code, 403)
        self.assertEqual(self.client.get('/operation_log_list').status_code, 403)

        # operator：可写任务 + 变更记录；不可退休/管用户/访问审计
        self.assertEqual(self._login('tri_op', 'op-pass').status_code, 302)
        self.assertEqual(self.client.get('/cron_list').status_code, 200)
        self.assertEqual(self.client.get('/cron_add').status_code, 200)
        self.assertEqual(self.client.get('/cron_retire?id=1').status_code, 403)
        self.assertEqual(self.client.get('/rbac/users').status_code, 403)
        self.assertEqual(self.client.get('/rbac/audit-logs').status_code, 403)
        self.assertEqual(self.client.get('/operation_log_list').status_code, 200)

        # admin：用户管理 + 访问审计 + 变更记录
        self.assertEqual(self._login('tri_admin', 'admin-pass').status_code, 302)
        self.assertEqual(self.client.get('/cron_add').status_code, 200)
        self.assertEqual(self.client.get('/rbac/users').status_code, 200)
        self.assertEqual(self.client.get('/rbac/audit-logs').status_code, 200)
        self.assertEqual(self.client.get('/operation_log_list').status_code, 200)
        list_html = self.client.get('/cron_list').get_data(as_text=True)
        self.assertIn('用户管理', list_html)
        self.assertIn('访问审计', list_html)
        self.assertIn('变更记录', list_html)
        self.assertEqual(self._login('tri_op', 'op-pass').status_code, 302)
        op_list = self.client.get('/cron_list').get_data(as_text=True)
        self.assertIn('变更记录', op_list)
        self.assertNotIn('用户管理', op_list)
        self.assertNotIn('/rbac/audit-logs', op_list)


class TestRbacPolicy(unittest.TestCase):
    def test_viewer_cannot_write(self):
        self.assertFalse(has_permission('viewer', 'cron:write'))

    def test_operator_cannot_retire_cron(self):
        self.assertFalse(has_permission('operator', 'cron:retire'))

    def test_admin_has_retire(self):
        self.assertTrue(has_permission('admin', 'cron:retire'))

    def test_admin_has_user_manage(self):
        self.assertTrue(has_permission('admin', 'user:manage'))

    def test_admin_has_audit_read(self):
        self.assertTrue(has_permission('admin', 'audit:read'))

    def test_operator_has_operation_read_not_audit(self):
        self.assertTrue(has_permission('operator', 'operation:read'))
        self.assertFalse(has_permission('operator', 'audit:read'))
        self.assertFalse(has_permission('operator', 'user:manage'))

    def test_viewer_no_operation_or_audit(self):
        self.assertFalse(has_permission('viewer', 'operation:read'))
        self.assertFalse(has_permission('viewer', 'audit:read'))
        self.assertFalse(has_permission('viewer', 'user:manage'))

    def test_no_delete_permissions(self):
        self.assertFalse(has_permission('admin', 'cron:delete'))
        self.assertFalse(has_permission('operator', 'log:delete'))


class TestMakeHasPerm(unittest.TestCase):
    def test_has_perm_respects_role(self):
        app = Flask(__name__)
        app.secret_key = 'test'
        app.config['TESTING'] = True
        with app.test_request_context():
            session['role'] = 'viewer'
            has_perm = make_has_perm()
            self.assertTrue(has_perm('cron:read'))
            self.assertFalse(has_perm('cron:write'))
            self.assertFalse(has_perm('cron:retire'))

    def test_rbac_enabled_uses_preloaded_set(self):
        app = Flask(__name__)
        app.secret_key = 'test'
        app.config['TESTING'] = True
        with app.test_request_context():
            session['role'] = 'viewer'
            with patch('app.rbac.context.get_role_permission_set', return_value={'cron:read'}) as mocked_perms:
                has_perm = make_has_perm()
                self.assertTrue(has_perm('cron:read'))
                self.assertFalse(has_perm('cron:write'))
                for _ in range(198):
                    has_perm('cron:read')
                mocked_perms.assert_called_once_with('viewer', username='')

    def test_admin_permission_set(self):
        perms = get_role_permission_set('admin')
        self.assertIn('user:manage', perms)
        self.assertIn('operation:read', perms)
        self.assertIn('audit:read', perms)
        self.assertIn('cron:write', perms)


class TestSeedAdminPermissions(unittest.TestCase):
    """种子用户名 admin：只读 + 用户管理；任务写/下线须非种子的 admin 角色用户。"""

    def test_seed_username_strips_write_and_retire(self):
        from app.rbac.policy import has_permission

        self.assertTrue(has_permission('admin', 'user:manage', username='admin'))
        self.assertTrue(has_permission('admin', 'cron:read', username='admin'))
        self.assertTrue(has_permission('admin', 'audit:read', username='admin'))
        self.assertFalse(has_permission('admin', 'cron:write', username='admin'))
        self.assertFalse(has_permission('admin', 'cron:retire', username='admin'))

    def test_created_admin_keeps_full_matrix(self):
        from app.rbac.policy import has_permission

        self.assertTrue(has_permission('admin', 'cron:write', username='ops_admin'))
        self.assertTrue(has_permission('admin', 'cron:retire', username='ops_admin'))
        self.assertTrue(has_permission('admin', 'user:manage', username='ops_admin'))


class TestUserTopbar(unittest.TestCase):
    """管理端顶栏：身份 / 角色 / Scope / 退出。"""

    def setUp(self):
        app = Flask(
            __name__,
            template_folder=os.path.join(ROOT, 'app', 'templates'),
            static_folder=os.path.join(ROOT, 'app', 'static'),
        )
        app.secret_key = 'test'
        app.config['TESTING'] = True
        app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        from app import db
        db.init_app(app)
        register_hms_filters(app)
        app.register_blueprint(main_blueprint)
        from app.rbac import rbac as rbac_blueprint
        app.register_blueprint(rbac_blueprint)
        self.app = app
        self.client = app.test_client()
        self.db = db
        with app.app_context():
            from datas.model.rbac_audit_log import RbacAuditLog  # noqa: F401
            from datas.model.rbac_user import RbacUser  # noqa: F401
            from datas.model.resource_group import ResourceGroup
            db.create_all()
            g = ResourceGroup(
                name='支付业务',

                description='',
                create_time=utc_now_hms(),
            )
            db.session.add(g)
            db.session.commit()
            self.group_id = g.id
            for name, role in (('admin', 'admin'), ('summer', 'admin'), ('operator', 'operator'), ('op1', 'operator'), ('op2', 'operator'), ('u1', 'admin')):
                user = RbacUser(username=name, role=role, is_active=1)
                user.set_password('test-password')
                db.session.add(user)
            db.session.commit()

    def _login(self, role='admin', username='u1', group_ids=None):
        from sqlalchemy import select

        from datas.model.rbac_user import RbacUser
        with self.app.app_context():
            user_id = self.db.session.scalar(
                select(RbacUser.id).where(RbacUser.username == username)
            )
        with self.client.session_transaction() as sess:
            sess['is_login'] = True
            sess['username'] = username
            sess['role'] = role
            sess['user_id'] = user_id
            sess['auth_version'] = 0
            sess['group_ids'] = list(group_ids or [])

    def test_admin_shows_no_scope_labels(self):
        self._login('admin', 'summer', group_ids=[self.group_id])
        resp = self.client.get('/rbac/password')
        self.assertEqual(resp.status_code, 200)
        body = resp.get_data(as_text=True)
        self.assertIn('cp-topbar', body)
        self.assertIn('cp-topbar-username', body)
        self.assertIn('summer', body)
        self.assertIn('cp-topbar-urole', body)
        self.assertIn('业务管理员', body)
        self.assertNotIn('系统管理员', body)
        self.assertNotIn('全局可见', body)
        self.assertNotIn('支付业务', body)
        self.assertNotIn('未分配业务组', body)
        self.assertIn('/rbac/logout', body)
        self.assertEqual(body.count('退出登录'), 1)
        self.assertNotIn('href="/logout"', body)

    def test_seed_admin_shows_system_admin_label(self):
        self._login('admin', 'admin', group_ids=[])
        resp = self.client.get('/rbac/password')
        body = resp.get_data(as_text=True)
        self.assertIn('系统管理员', body)
        self.assertIn('cp-topbar-urole', body)
        self.assertNotIn('业务管理员', body)

    def test_operator_with_groups_shows_names(self):
        self._login('operator', 'op1', group_ids=[self.group_id])
        resp = self.client.get('/rbac/password')
        body = resp.get_data(as_text=True)
        self.assertIn('cp-topbar-username', body)
        self.assertIn('op1', body)
        self.assertIn('cp-topbar-urole', body)
        self.assertIn('operator', body)
        # Redesign topbar 不展示业务组名称
        self.assertNotIn('支付业务', body)
        self.assertNotIn('全局可见', body)
        self.assertNotIn('未分配业务组', body)

    def test_operator_without_groups_warns(self):
        self._login('operator', 'op2', group_ids=[])
        resp = self.client.get('/rbac/password')
        body = resp.get_data(as_text=True)
        self.assertIn('cp-topbar-username', body)
        self.assertIn('op2', body)
        self.assertIn('operator', body)
        # Redesign topbar 不展示未分配业务组警告
        self.assertNotIn('未分配业务组', body)
        self.assertNotIn('全局可见', body)

    def test_guest_404_has_no_topbar(self):
        resp = self.client.get('/no-such-page-xyz')
        self.assertEqual(resp.status_code, 404)
        body = resp.get_data(as_text=True)
        self.assertNotIn('class="rbac-topbar"', body)
        self.assertIn('前往登录', body)

    def test_get_current_user_groups_uses_session_ids(self):
        from app.rbac.context import get_current_user_groups

        with self.app.test_request_context():
            session['is_login'] = True
            session['role'] = 'operator'
            session['group_ids'] = [self.group_id]
            groups = get_current_user_groups()
            self.assertEqual(len(groups), 1)
            self.assertEqual(groups[0]['name'], '支付业务')
            # 请求内缓存
            session['group_ids'] = []
            self.assertEqual(get_current_user_groups()[0]['name'], '支付业务')


class TestContextProcessorResilience(unittest.TestCase):
    """context processor 异常保护：DB 表缺失时不应导致 500。"""

    def setUp(self):
        self.app = Flask(
            __name__,
            template_folder=os.path.join(ROOT, 'app', 'templates'),
            static_folder=os.path.join(ROOT, 'app', 'static'),
        )
        self.app.secret_key = 'test'
        self.app.config['TESTING'] = True
        self.app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
        self.app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        from app import db
        db.init_app(self.app)
        # 不调用 db.create_all()：故意缺表以测试防御性代码

    def test_get_current_user_groups_survives_missing_table(self):
        """resource_groups 表不存在时返回空列表而非抛异常。"""
        with self.app.app_context():
            from flask import g, session

            from app.rbac.context import get_current_user_groups
            with self.app.test_request_context():
                session['is_login'] = True
                session['group_ids'] = [99999]
                result = get_current_user_groups()
                self.assertIsInstance(result, list)


if __name__ == '__main__':
    unittest.main()
