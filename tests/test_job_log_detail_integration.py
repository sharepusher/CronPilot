# -*- coding: utf-8 -*-
"""执行记录详情页端到端渲染测试。

验证 View → Repository → Template 完整链路，
防止跨模块重命名（如 log_id → trace_id）导致运行时 AttributeError。
"""
import os
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from flask import Flask


def _make_app():
    app = Flask(
        __name__,
        template_folder=os.path.join(ROOT, 'app', 'templates'),
        static_folder=os.path.join(ROOT, 'app', 'static'),
    )
    app.secret_key = 'test-secret-key-logdetail'
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['WTF_CSRF_ENABLED'] = False
    app.config['CRON_CONFIG'] = {
        'is_dev': '0',
        'block_private_ip': '0',
        'url_allow_hosts': '',
        'url_ssrf_observe_only': '1',
    }
    from app import db, register_hms_filters
    db.init_app(app)
    register_hms_filters(app)
    from app.services.cron_schedule_display import (
        format_cron_expression,
        format_duration,
        humanize_schedule,
    )
    from app.services.job_log_display import (
        job_log_badge,
        job_log_content_preview,
        job_log_status_badge_class,
        job_log_status_line,
    )
    app.jinja_env.filters['job_log_status_line'] = job_log_status_line
    app.jinja_env.filters['job_log_content_preview'] = job_log_content_preview
    app.jinja_env.filters['job_log_badge'] = job_log_badge
    app.jinja_env.filters['job_log_status_badge_class'] = job_log_status_badge_class
    app.jinja_env.filters['humanize_schedule'] = humanize_schedule
    app.jinja_env.filters['format_cron_expression'] = format_cron_expression
    app.jinja_env.filters['format_duration'] = format_duration
    from app.main import main as main_blueprint
    app.register_blueprint(main_blueprint)
    from app.rbac import rbac as rbac_blueprint
    app.register_blueprint(rbac_blueprint)
    return app, db


def _seed_user_and_log(db):
    """Seed admin user + one task + one job_log row."""
    import uuid

    from app.auth.password import hash_password
    from datas.model.cron_infos import CronInfos
    from datas.model.job_health import JobHealth  # noqa: F401
    from datas.model.job_log import JobLog
    from datas.model.job_log_event import JobLogEvent
    from datas.model.job_log_items import JobLogItems
    from datas.model.rbac_user import RbacUser
    from datas.model.resource_group import ResourceGroup  # noqa: F401
    from datas.model.tag import Tag  # noqa: F401
    from datas.model.task_tag import TaskTag  # noqa: F401
    from datas.utils.times import utc_now_hms

    u = RbacUser(
        username='admin', password_hash=hash_password('changeme'),
        role='admin', is_active=1, status_reason='seed',
        must_reset_password=0, email='', job_title='', nickname='',
        api_token='', api_token_expires_at=0, last_login_at=0,
        create_time=utc_now_hms(),
    )
    db.session.add(u)
    db.session.flush()
    for username, role in (('operator', 'operator'), ('viewer', 'viewer')):
        db.session.add(RbacUser(
            username=username, password_hash=hash_password('changeme'),
            role=role, is_active=1, status_reason='seed',
            must_reset_password=0, email='', job_title='', nickname='',
            api_token='fixture-{}-token'.format(username), api_token_expires_at=0,
            last_login_at=0,
            create_time=utc_now_hms(),
        ))

    cif = CronInfos(
        task_name='test-task',
        req_url='https://client:password@example.com/test?token=secret-value&limit=20',
        minute='*/5', status=1, scope_type='GLOBAL',
        last_operator_name=u.username, req_method='GET', req_body='',
        timeout_sec=5,
        created_at=utc_now_hms(), updated_at=utc_now_hms(),
    )
    db.session.add(cif)
    db.session.flush()

    trace_uuid = str(uuid.uuid4())
    jl = JobLog(
        trace_id=trace_uuid, cron_info_id=cif.id,
        content='HTTP 200 OK', http_status=200,
        status='success', fail_reason='',
        create_time=utc_now_hms(), take_time=0,
        started_at=utc_now_hms(), finished_at=utc_now_hms(),
        actual_url='https://example.com/test?token=secret-value&cronpilot_sign=signature',
    )
    db.session.add(jl)
    db.session.flush()

    jli = JobLogItems(trace_id=trace_uuid, content='step 1: done')
    db.session.add(jli)

    db.session.add(JobLogEvent(
        trace_id=trace_uuid, cron_id=cif.id, seq=1,
        event_type='http.start', occurred_at_ms=1_700_000_000_000,
        offset_ms=24, outcome='ok',
        detail='{"method":"GET","url":"https://internal.example/leak"}',
    ))
    db.session.add(JobLogEvent(
        trace_id=trace_uuid, cron_id=cif.id, seq=2,
        event_type='http.error', occurred_at_ms=1_700_000_000_100,
        offset_ms=124, outcome='fail',
        detail='{"exc_detail":"SENSITIVE_STACK_TRACE","exc_type":"Timeout"}',
    ))

    db.session.commit()
    return u, cif, jl, trace_uuid


class TestJobLogDetailIntegration(unittest.TestCase):
    """验证 job_log_detail 路由端到端渲染链路。"""

    def setUp(self):
        self.app, self.db = _make_app()
        self.ctx = self.app.app_context()
        self.ctx.push()
        from datas.model.rbac_registration_request import RbacRegistrationRequest  # noqa: F401
        from datas.model.tag import Tag  # noqa: F401
        from datas.model.task_tag import TaskTag  # noqa: F401
        self.db.create_all()
        self.user, self.cif, self.jl, self.trace_uuid = _seed_user_and_log(self.db)

    def tearDown(self):
        self.db.session.remove()
        self.db.drop_all()
        self.ctx.pop()

    def _login(self, client):
        client.post('/rbac/login', data={
            'username': 'admin', 'password': 'changeme',
        })

    def _login_as(self, client, username):
        client.post('/rbac/login', data={
            'username': username, 'password': 'changeme',
        })

    def test_detail_renders_current_template(self):
        """The current detail route renders the Redesign inspector and run identity."""
        from flask import template_rendered

        templates = []

        def record_template(sender, template, **_context):
            templates.append(template.name)

        with self.app.test_client() as c:
            self._login(c)
            with template_rendered.connected_to(record_template, self.app):
                r = c.get(f'/job_log_detail?id={self.jl.id}')
            self.assertEqual(r.status_code, 200)
            html = r.data.decode()
            self.assertIn('Trace ID', html)
            self.assertIn(self.trace_uuid, html)
            self.assertIn(str(self.jl.id), html)
            self.assertNotIn('Internal Server Error', html)
            self.assertEqual(templates, ['redesign/run_inspector.html'])

    def test_task_detail_uses_periodic_label_for_seconds_expression(self):
        """任务详情使用周期说明，UTC 技术表达式留在调度内部。"""
        self.cif.second = '*/10'
        self.db.session.commit()
        with self.app.test_client() as c:
            self._login(c)
            r = c.get(f'/task_detail?id={self.cif.id}')
            self.assertEqual(r.status_code, 200)
            self.assertIn('周期调度', r.data.decode())
            self.assertNotIn('*/10 */5 * * * *', r.data.decode())

    def test_execution_detail_never_renders_configured_url_credentials(self):
        for username in ('admin', 'operator', 'viewer'):
            with self.subTest(role=username), self.app.test_client() as c:
                self._login_as(c, username)
                r = c.get(f'/job_log_detail?id={self.jl.id}')
                self.assertEqual(r.status_code, 200)
                html = r.data.decode()
                self.assertNotIn('secret-value', html)
                self.assertNotIn('client:password', html)
                self.assertNotIn('signature', html)
                if username == 'viewer':
                    self.assertNotIn('token=', html)
                    self.assertIn('https://***:***@example.com/test', html)
                else:
                    self.assertIn('token=***', html)
                if username == 'admin':
                    self.assertIn('参数准备：</span>已注入 trace_id / sign（敏感值已隐藏）', html)
                else:
                    self.assertNotIn('参数准备：</span>已注入 trace_id / sign（敏感值已隐藏）', html)

    def test_timeline_before_request_and_no_raw_detail_json(self):
        for username in ('admin', 'operator', 'viewer'):
            with self.subTest(role=username), self.app.test_client() as c:
                self._login_as(c, username)
                r = c.get(f'/job_log_detail?id={self.jl.id}')
                self.assertEqual(r.status_code, 200)
                html = r.data.decode()
                tl = html.find('执行时间线')
                req = html.find('ri-section-head">请求')
                if req < 0:
                    req = html.find('>请求</div>')
                self.assertGreater(tl, 0)
                self.assertGreater(req, 0)
                self.assertLess(tl, req, 'timeline must appear before request section')
                self.assertNotIn('SENSITIVE_STACK_TRACE', html)
                self.assertNotIn('ri-timeline-detail', html)
                self.assertNotIn('exc_detail', html)
                self.assertIn('ri-timeline-summary', html)

    def test_pending_shows_incomplete_banner(self):
        self.jl.status = 'pending'
        self.jl.finished_at = None
        self.db.session.commit()
        with self.app.test_client() as c:
            self._login(c)
            r = c.get(f'/job_log_detail?id={self.jl.id}')
            self.assertEqual(r.status_code, 200)
            html = r.data.decode()
            self.assertIn('ri-incomplete-banner', html)
            self.assertIn('最终结果未知', html)

    def test_transport_state_fallbacks_render_for_all_roles(self):
        """新增传输态和未知值在三种角色下都必须有可见文案。"""
        expected = {
            'client_failed': '客户端初始化失败',
            'not_started': '尚未开始请求',
            'unknown_failure': '状态未知，未确认发送',
            'future_state': '状态未知，未确认发送',
        }
        for state, label in expected.items():
            with self.subTest(state=state):
                self.jl.transport_state = state
                self.jl.response_received = False
                self.db.session.commit()
                for username in ('admin', 'operator', 'viewer'):
                    with self.subTest(role=username), self.app.test_client() as c:
                        self._login_as(c, username)
                        response = c.get(f'/job_log_detail?id={self.jl.id}')
                        self.assertEqual(response.status_code, 200)
                        html = response.data.decode()
                        marker = '<span class="key">传输状态：</span>{}'.format(label)
                        self.assertEqual(html.count(marker), 1)

    def test_viewer_hides_business_logs_and_response_body(self):
        with self.app.test_client() as c:
            self._login_as(c, 'viewer')
            r = c.get(f'/job_log_detail?id={self.jl.id}')
            html = r.data.decode()
            self.assertIn('无权限查看正文', html)
            self.assertNotIn('业务日志', html)
            self.assertNotIn('step 1: done', html)

    def test_template_has_no_raw_orm_access(self):
        path = os.path.join(ROOT, 'app', 'templates', 'redesign', 'run_inspector.html')
        with open(path, encoding='utf-8') as template_file:
            template = template_file.read()
        for forbidden in ('cif.', 'jl.', 'item.', 'event.detail'):
            self.assertNotIn(forbidden, template)

    def test_detail_not_found(self):
        """A missing record has an explicit message without an internal error."""
        with self.app.test_client() as c:
            self._login(c)
            r = c.get('/job_log_detail?id=99999')
            self.assertEqual(r.status_code, 200)
            html = r.data.decode()
            self.assertNotIn('Internal Server Error', html)
            self.assertIn('记录不存在', html)

    def test_job_log_item_list_by_trace_id(self):
        """Trace 跳转必须到本记录；Viewer 可读元数据但不能读正文。"""
        from flask import Response

        target = f'/job_log_detail?id={self.jl.id}'

        def assert_redirect(response):
            self.assertEqual(response.status_code, 302, 'trace redirect status')
            self.assertEqual(response.headers.get('Location'), target, 'trace redirect target')

        def assert_detail(response):
            self.assertEqual(response.status_code, 200, 'detail status')
            html = response.get_data(as_text=True)
            self.assertIn(f'<span class="ri-id">执行 #{self.jl.id}\n', html,
                          'detail record identity')
            self.assertIn(f'<span class="cfg-value ri-mono-value">{self.trace_uuid}</span>',
                          html, 'detail trace identity')
            self.assertIn('<span class="cfg-value">test-task</span>', html,
                          'detail task identity')
            return html

        for username in ('admin', 'operator', 'viewer'):
            with self.subTest(role=username), self.app.test_client() as c:
                self._login_as(c, username)
                r = c.get(f'/job_log_item_list?trace_id={self.trace_uuid}')
                assert_redirect(r)
                html = assert_detail(c.get(r.headers['Location']))
                if username == 'viewer':
                    self.assertIn('无权限查看正文', html)
                    for secret in ('HTTP 200 OK', 'step 1: done', 'SENSITIVE_STACK_TRACE',
                                   'secret-value', 'client:password', '业务日志'):
                        self.assertNotIn(secret, html)

        for location in ('/rbac/login', '/job_log_detail?id=99999',
                         'https://outside.invalid' + target):
            with self.subTest(location=location):
                with self.assertRaisesRegex(AssertionError, 'trace redirect target'):
                    assert_redirect(Response(status=302, headers={'Location': location}))
        with self.assertRaisesRegex(AssertionError, 'trace redirect status'):
            assert_redirect(Response('login page'))
        for html in ('<h1>登录</h1>', 'Internal Server Error',
                     '<span class="ri-id">执行 #99999\n'):
            with self.subTest(body=html):
                with self.assertRaisesRegex(AssertionError, 'detail record identity'):
                    assert_detail(Response(html))
        # A matching numeric ID alone must not hide a wrong trace or task.
        header = f'<span class="ri-id">执行 #{self.jl.id}\n'
        with self.assertRaisesRegex(AssertionError, 'detail trace identity'):
            assert_detail(Response(header + '<span>wrong trace</span>'))
        with self.assertRaisesRegex(AssertionError, 'detail task identity'):
            assert_detail(Response(header +
                          f'<span class="cfg-value ri-mono-value">{self.trace_uuid}</span>'))

        from datas.model.resource_group import ResourceGroup
        from datas.model.task_group import TaskGroup

        group = ResourceGroup(name='outside-log-group')
        self.db.session.add(group)
        self.db.session.flush()
        self.cif.scope_type = 'GROUP'
        self.db.session.add(TaskGroup(task_id=self.cif.id, group_id=group.id))
        self.db.session.commit()
        for username in ('operator', 'viewer'):
            with self.subTest(outside_role=username), self.app.test_client() as c:
                self._login_as(c, username)
                for url in (f'/job_log_item_list?trace_id={self.trace_uuid}', target):
                    with self.subTest(url=url):
                        denied = c.get(url)
                        self.assertEqual(denied.status_code, 403)
                        self.assertNotIn(self.trace_uuid, denied.get_data(as_text=True))

    def test_repo_method_names_consistent(self):
        """Repo 方法名与 views.py 调用一致。"""
        from app.repositories.job_log_repository import JobLogRepository
        repo = JobLogRepository(self.db.session)
        self.assertTrue(hasattr(repo, 'get_by_trace_id'),
                        'JobLogRepository must have get_by_trace_id')
        self.assertTrue(hasattr(repo, 'items_for_trace_id'),
                        'JobLogRepository must have items_for_trace_id')
        self.assertFalse(hasattr(repo, 'get_by_log_id'),
                         'Old method get_by_log_id should not exist')
        self.assertFalse(hasattr(repo, 'items_for_log_id'),
                         'Old method items_for_log_id should not exist')


if __name__ == '__main__':
    unittest.main()
