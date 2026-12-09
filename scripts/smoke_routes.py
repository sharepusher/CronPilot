#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""关键路由冒烟测试 — 验证所有核心页面渲染无 500。

用法:
    python scripts/smoke_routes.py                  # 内存 SQLite 全量冒烟
    python scripts/smoke_routes.py --check           # 同上，CI 门禁模式
    python scripts/smoke_routes.py --live             # 对运行中的服务 HTTP 冒烟
    python scripts/smoke_routes.py --live --port 5860 # 指定端口

设计目的:
    跨层重命名、模板 filter 注册、Jinja2 语法变更等改动后，
    自动验证所有核心路由的渲染不报 500 / TemplateError。
    弥补单元测试无法覆盖 view→repo→model→template 完整链路的盲区。

覆盖维度:
    1. GET 页面渲染（当前 Redesign 界面，每个声明场景一次）
    2. POST 表单提交（登录、新增任务、修改密码等）
    3. API 端点（JSON 响应）
    4. 内容断言（关键文案存在性）
    5. 错误路径（404、无权限 403、不存在的 ID）
"""

import argparse
import logging
import os
import sys
import threading
import time
from contextlib import ExitStack, contextmanager
from contextvars import ContextVar
from html.parser import HTMLParser
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


# ---------------------------------------------------------------------------
# Route definitions
#
# format: (method, path, need_login, need_data, expect, content_assert, desc)
#   need_data: 'none' | 'seed' | 'admin'
#   expect: expected HTTP status code(s) as tuple
#   content_assert: string that must appear in response body (or None)
# ---------------------------------------------------------------------------

# -- GET pages (rendered via template) --

ROUTES_PAGES = [
    ('GET', '/cron_list',            True,  'none',  (200,),    '任务中心',   '任务中心'),
    ('GET', '/',                     True,  'none',  (200, 302), None,        '首页(→任务中心)'),
    ('GET', '/job_log_all_list',     True,  'none',  (200,),    None,         '全部执行记录'),
    ('GET', '/operation_log_list',   True,  'admin', (200,),    None,         '操作日志'),
    ('GET', '/cron_add',             True,  'none',  (200, 403), None,        '新增任务表单'),
    ('GET', '/api_doc',              True,  'none',  (200,),    None,         'API 文档页'),
]

ROUTES_RBAC_GET = [
    ('GET', '/rbac/login',               False, 'none',  (200,),    'csrf_token',  '登录页'),
    ('GET', '/rbac/register',            False, 'none',  (200,),    'csrf_token',  '注册页'),
    ('GET', '/rbac/forgot_password',     False, 'none',  (200,),    None,          '忘记密码页'),
    ('GET', '/rbac/password',            True,  'none',  (200,),    None,          '修改密码'),
    ('GET', '/rbac/profile',             True,  'none',  (200,),    None,          '个人资料'),
    ('GET', '/rbac/api_token',           True,  'none',  (200,),    None,          'API Token 管理'),
    ('GET', '/rbac/users',               True,  'admin', (200,),    None,          '用户管理列表'),
    ('GET', '/rbac/users/add',           True,  'admin', (200,),    None,          '新增用户表单'),
    ('GET', '/rbac/groups',              True,  'admin', (200,),    None,          '组管理列表'),
    ('GET', '/rbac/groups/add',          True,  'admin', (200,),    None,          '新增组表单'),
    ('GET', '/rbac/audit-logs',          True,  'admin', (200,),    None,          '审计日志'),
    ('GET', '/rbac/registration_review', True,  'admin', (200,),    None,          '注册审核'),
    ('GET', '/rbac/tags',                True,  'admin', (200,),    None,          '标签管理'),
]

ROUTES_WITH_DATA = [
    ('GET', '/job_log_detail?id={log_id}',           True, 'seed', (200,),    'Trace ID',  '执行记录详情'),
    ('GET', '/task_detail?id={cron_id}',              True, 'seed', (200, 302), None,     '任务详情'),
    ('GET', '/cron_edit?id={cron_id}',                True, 'seed', (200,),    None,      '编辑任务'),
    ('GET', '/job_log_list?id={cron_id}',             True, 'seed', (200,),    None,      '任务执行记录列表'),
    ('GET', '/cron_retire?id={cron_id}',              True, 'seed', (200,),    None,      '退役任务表单'),
    ('GET', '/job_log_item_list?trace_id={trace_id}', True, 'seed', (200, 302), None,      '执行进度列表'),
    ('GET', '/rbac/users/edit?id={user_id}',          True, 'seed', (200, 302), None,      '编辑用户'),
    ('GET', '/rbac/users/view?id={user_id}',          True, 'seed', (200,),    None,      '查看用户'),
    ('GET', '/rbac/tags/tasks?tag_id={tag_id}',       True, 'seed', (200,),    None,      '标签关联任务'),
]

# -- POST form submissions --

ROUTES_POST_FORMS = [
    # (method, path, need_login, need_data, post_data_key, expect, desc)
    ('POST', '/rbac/login',     False, 'none', 'login_valid',     (200, 302), '登录提交（有效）'),
    ('POST', '/rbac/login',     False, 'none', 'login_invalid',   (200, 302), '登录提交（无效密码）'),
    ('POST', '/rbac/register',  False, 'none', 'register',        (200, 302), '注册提交'),
    ('POST', '/cron_add',       True,  'none', 'cron_add',        (200, 302, 403), '新增任务提交'),
    ('POST', '/cron_schedule_preview', True, 'admin', 'schedule_preview', (200,), '调度预览'),
    ('POST', '/rbac/display-timezone', True, 'admin', 'display_timezone', (200,), '个人时区'),
    ('POST', '/rbac/tags/create', True, 'admin', 'tag_create',    (200,),     '创建标签'),
    ('POST', '/update_status',  True,  'seed', 'status_toggle',   (200,),     '切换任务状态'),
]

# -- API endpoints --

ROUTES_API = [
    ('GET',  '/api/test',        False, 'none', (200,), 'errcode', 'API 健康检查'),
    ('GET',  '/api/cron/query',  True,  'none', (200,), None,      'API 任务列表'),
    ('GET',  '/api/cron/logs',   True,  'none', (200,), None,      'API 执行记录'),
]

ROUTES_API_WITH_DATA = [
    ('GET', '/api/cron/detail?id={cron_id}',           True, 'seed', (200,), None, 'API 任务详情'),
    ('GET', '/api/cron/log/detail?trace_id={trace_id}', True, 'seed', (200,), None, 'API 执行记录详情'),
]

# -- Error paths --

ROUTES_ERROR = [
    ('GET', '/nonexistent_page_404_probe',       True,  'none', (404,), None, '404 不存在页面'),
    ('GET', '/job_log_detail?id=999999',         True,  'none', (200,), None, '详情页不存在的 ID'),
    ('GET', '/cron_edit?id=999999',              True,  'none', (200, 302, 404), None, '编辑不存在的任务'),
    ('GET', '/rbac/users/edit?id=999999',        True,  'admin', (200, 302, 404), None, '编辑不存在的用户'),
]


# ---------------------------------------------------------------------------
# POST data factories
# ---------------------------------------------------------------------------

class ScheduleContextParser(HTMLParser):
    token = ''

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'input' and attrs.get('name') == 'schedule_context':
            self.token = attrs.get('value', '')




def _build_post_data(key, seed):
    """Build POST form data for different scenarios."""
    if key == 'login_valid':
        return {'username': seed['username'], 'password': seed['password']}
    if key == 'login_invalid':
        return {'username': seed['username'], 'password': 'wrong_password'}
    if key == 'register':
        return {
            'username': 'smoke_register_test',
            'password': 'TestPass123!',
            'password2': 'TestPass123!',
            'email': 'smoke@test.local',
        }
    if key == 'cron_add':
        return {
            'task_name': 'smoke_new_task',
            'req_url': 'http://example.com/smoke',
            'minute': '*/10',
            'ds_ms': '2',
        }
    if key == 'schedule_preview':
        return {'ds_ms': '2', 'minute': '*/10', 'scope_type': 'GLOBAL'}
    if key == 'display_timezone':
        return {'display_timezone': 'UTC'}
    if key == 'tag_create':
        return {'name': 'smoke-tag-test'}
    if key == 'status_toggle':
        return {'id': str(seed['cron_id']), 'status': '0'}
    return {}


# ---------------------------------------------------------------------------
# Internal (in-process) smoke test — uses Flask test client
# ---------------------------------------------------------------------------

class SmokeResourceError(RuntimeError):
    """A forbidden resource attempt cannot become a successful smoke result."""


_SMOKE_ACTIVE = ContextVar('cronpilot_internal_smoke', default=False)
_SMOKE_LOCK = threading.Lock()


@contextmanager
def _isolated_logging():
    """Suppress this execution context, preserving unrelated log dispatch."""
    original = logging.Logger.callHandlers

    def dispatch(logger, record):
        if not _SMOKE_ACTIVE.get():
            return original(logger, record)

    token = _SMOKE_ACTIVE.set(True)
    try:
        with patch.object(logging.Logger, 'callHandlers', dispatch):
            yield
    finally:
        _SMOKE_ACTIVE.reset(token)


@contextmanager
def _make_test_app():
    if not _SMOKE_LOCK.acquire(blocking=False):
        raise SmokeResourceError('smoke_scope_busy')
    try:
        with _isolated_logging(), _owned_test_app() as resources:
            yield resources
    finally:
        _SMOKE_LOCK.release()


def _require_memory(engine):
    if engine.url.drivername != 'sqlite' or engine.url.database != ':memory:' or engine.url.query:
        raise SmokeResourceError('smoke_nonmemory_connection')


@contextmanager
def _owned_test_app():
    """Own the full smoke lifetime, including factory failures and shared state."""
    import importlib
    from pathlib import Path

    from apscheduler.jobstores.memory import MemoryJobStore
    from apscheduler.schedulers.background import BackgroundScheduler
    from sqlalchemy.engine import Engine

    import app as project
    from config import TestingConfig

    db = project.db
    scheduler = project.scheduler
    local_scheduler = BackgroundScheduler()
    initialized = []
    observations = {'connections': [], 'violations': [], 'scheduler_start': 0, 'outbound': 0}
    connect = Engine.connect
    init_db = db.init_app

    def memory_connect(engine, *args, **kwargs):
        observations['connections'].append({'driver': engine.url.drivername, 'database': engine.url.database})
        try:
            _require_memory(engine)
        except SmokeResourceError:
            observations['violations'].append('smoke_nonmemory_connection')
            raise
        return connect(engine, *args, **kwargs)

    def deny(kind):
        def blocked(*args, **kwargs):
            observations[kind] += 1
            reason = 'smoke_forbidden_' + kind
            observations['violations'].append(reason)
            raise SmokeResourceError(reason)
        return blocked

    def remember_app(application):
        # Capture even partial init_app failures, before the factory can return.
        initialized.append(application)
        return init_db(application)

    def cleanup_apps():
        for application in reversed(initialized):
            if 'sqlalchemy' in application.extensions:
                with application.app_context():
                    try:
                        db.session.remove()
                    finally:
                        for engine in db.engines.values():
                            engine.dispose()

    with ExitStack() as stack:
        for key, value in {
            'SQLALCHEMY_DATABASE_URI': 'sqlite:///:memory:',
            'SQLALCHEMY_ENGINE_OPTIONS': {'pool_recycle': -1},
            'CRONPILOT_SCHEDULER_ENABLED': False,
            'SCHEDULER_JOBSTORES': {'default': MemoryJobStore()},
            'JOBS': [], 'SCHEDULER_JOBS': [],
        }.items():
            stack.enter_context(patch.object(TestingConfig, key, value, create=True))
        # Keep the shared wrapper identity: previously imported aliases must also
        # forward to this run's inert scheduler, never a user's existing jobs.
        for key in ('app', 'auth', 'api_enabled', 'api_prefix', 'endpoint_prefix', 'allowed_hosts'):
            stack.enter_context(patch.object(scheduler, key, getattr(scheduler, key)))
        stack.enter_context(patch.object(scheduler, '_scheduler', local_scheduler))
        stack.enter_context(patch.object(scheduler, 'start', side_effect=deny('scheduler_start')))
        stack.enter_context(patch.object(local_scheduler, 'start', side_effect=deny('scheduler_start')))
        stack.enter_context(patch.object(project, 'setup_logging'))
        stack.enter_context(patch.object(Engine, 'connect', memory_connect))
        stack.enter_context(patch('requests.sessions.Session.request', side_effect=deny('outbound')))
        stack.enter_context(patch.object(db, 'init_app', side_effect=remember_app))
        stack.callback(local_scheduler.remove_all_jobs)
        stack.callback(cleanup_apps)
        application = project.create_app('testing')
        application.config.update(TESTING=True, WTF_CSRF_ENABLED=False, SERVER_NAME='localhost')
        application.extensions['smoke_resources'] = observations
        for source in (Path(ROOT) / 'datas/model').glob('*.py'):
            importlib.import_module('datas.model.' + source.stem)
        with application.app_context():
            db.create_all()
        yield application, db
        if observations['violations']:
            raise SmokeResourceError(observations['violations'][0])


def _seed_test_data(app, db):
    """Seed minimal test data for routes that need an ID."""
    from datas.utils.times import utc_now_hms
    from datas.model.cron_infos import CronInfos
    from datas.model.job_log import JobLog
    from datas.model.job_log_items import JobLogItems
    from datas.model.rbac_user import RbacUser
    from datas.model.tag import Tag
    from datas.model.resource_group import ResourceGroup
    from app.auth.password import hash_password
    import uuid

    with app.app_context():
        now = utc_now_hms()

        user = RbacUser(
            username='smoke_admin',
            password_hash=hash_password('smoke123'),
            role='admin',
            is_active=1,
            create_time=now,
        )
        db.session.add(user)
        db.session.flush()

        grp = ResourceGroup(name='smoke-group', create_time=now)
        db.session.add(grp)
        db.session.flush()

        cron = CronInfos(
            task_name='smoke_test_task',
            req_url='http://example.com/test',
            minute='*/5',
            created_at=now,
            updated_at=now,
            last_operator_name='smoke_admin',
        )
        db.session.add(cron)
        db.session.flush()

        trace_id = str(uuid.uuid4())
        log = JobLog(
            cron_info_id=cron.id,
            trace_id=trace_id,
            status='success',
            content='smoke test ok',
            create_time=now,
            started_at=now,
            finished_at=now,
        )
        db.session.add(log)
        db.session.flush()

        item = JobLogItems(
            trace_id=trace_id,
            content='step 1 ok',
        )
        db.session.add(item)

        tag = Tag(name='smoke-tag', create_time=now, update_time=now)
        db.session.add(tag)
        db.session.flush()

        db.session.commit()

        return {
            'user_id': user.id,
            'username': 'smoke_admin',
            'password': 'smoke123',
            'cron_id': cron.id,
            'log_id': log.id,
            'trace_id': trace_id,
            'tag_id': tag.id,
            'group_id': grp.id,
        }


def _login_test_client(client, username, password):
    """Login via test client and return session."""
    client.post('/rbac/login', data={
        'username': username,
        'password': password,
    }, follow_redirects=True)


def _check_result(status, expect, body, content_assert, label, verbose):
    """Check a single route result; returns (pass_bool, error_msg_or_None)."""
    if status == 500:
        msg = f'FAIL {label} → 500 Internal Server Error'
        if verbose:
            print(msg)
            if body:
                for line in body.split('\n'):
                    if 'Traceback' in line or 'Error' in line:
                        print(f'       {line.strip()[:200]}')
        return False, msg

    if expect and status not in expect:
        msg = f'FAIL {label} → {status} (expected {expect})'
        if verbose:
            print(msg)
        return False, msg

    if content_assert and content_assert not in (body or ''):
        msg = f'FAIL {label} → {status} missing "{content_assert}" in body'
        if verbose:
            print(msg)
        return False, msg

    if verbose:
        print(f'PASS {label} → {status}')
    return True, None


def _run_internal_smoke(verbose=False):
    """Run smoke tests using Flask test client (no live server needed)."""
    with _make_test_app() as (app, db):
        return _exercise_internal_smoke(app, db, verbose)


def _exercise_internal_smoke(app, db, verbose=False):
    """All production requests execute within the caller's owned resource scope."""

    passed = 0
    failed = 0
    errors = []

    with app.app_context():
        seed = _seed_test_data(app, db)

    all_get_routes = ROUTES_PAGES + ROUTES_RBAC_GET + ROUTES_WITH_DATA + ROUTES_API + ROUTES_API_WITH_DATA + ROUTES_ERROR

    with app.test_client() as client:
        _login_test_client(client, seed['username'], seed['password'])

        # --- GET routes ---
        for method, path_tpl, need_login, need_data, expect, content_assert, desc in all_get_routes:
            path = path_tpl.format(**seed) if need_data == 'seed' else path_tpl
            label = f'{method} {path} ({desc})'

            try:
                resp = client.get(path)
                body = resp.get_data(as_text=True)
                ok, msg = _check_result(resp.status_code, expect, body, content_assert, label, verbose)
                if ok:
                    passed += 1
                else:
                    failed += 1
                    errors.append(msg)
            except Exception as exc:
                failed += 1
                msg = f'FAIL {label} → Exception: {exc}'
                errors.append(msg)
                if verbose:
                    print(msg)

        # --- POST form submissions ---
        if verbose:
            print('\n--- POST 表单提交 ---')

        for method, path, need_login, need_data, post_key, expect, desc in ROUTES_POST_FORMS:
            data = _build_post_data(post_key, seed)
            label = f'POST {path} ({desc})'

            try:
                if post_key in ('cron_add', 'schedule_preview'):
                    parser = ScheduleContextParser()
                    parser.feed(client.get('/cron_add').get_data(as_text=True))
                    data['schedule_context'] = parser.token
                resp = client.post(path, data=data, follow_redirects=False)
                body = resp.get_data(as_text=True)
                ok, msg = _check_result(resp.status_code, expect, body, None, label, verbose)
                if ok and post_key in ('schedule_preview', 'display_timezone'):
                    payload = resp.get_json() or {}
                    result = payload.get('data') or {}
                    expected = (result.get('preview_token') and result.get('instant')
                                if post_key == 'schedule_preview' else payload.get('effective') == 'UTC')
                    if payload.get('errcode') != 0 or not expected:
                        ok, msg = False, f'FAIL {label} → unexpected operation result'
                if ok:
                    passed += 1
                else:
                    failed += 1
                    errors.append(msg)
            except Exception as exc:
                failed += 1
                msg = f'FAIL {label} → Exception: {exc}'
                errors.append(msg)
                if verbose:
                    print(msg)

    return passed, failed, errors


# ---------------------------------------------------------------------------
# Live (HTTP) smoke test — curls a running server
# ---------------------------------------------------------------------------

def _run_live_smoke(port=5001, password=None, verbose=False, username=None,
                    expected_role=None, profile='all', api_token=None):
    """Compatibility tuple for callers; all decisions come from shared exact contracts."""
    from scripts.acceptance_http import run_live
    result = run_live(f'http://127.0.0.1:{port}', username, password, expected_role,
                      api_token, profile)
    required = [s for s in result['scenes'] if s['required']]
    errors = [s['id'] + ': ' + s.get('reason', s['status']) for s in required if s['status'] != 'PASS']
    if verbose:
        for scene in result['scenes']:
            print(scene['status'], scene['id'])
    return sum(s['status'] == 'PASS' for s in required), len(errors), errors




# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    # Live owns a separate credential-safe parser and five-state result.
    if '--live' in sys.argv[1:]:
        from scripts.acceptance_http import live_cli
        raise SystemExit(live_cli([a for a in sys.argv[1:] if a not in ('--live', '--check', '-v', '--verbose')]))
    parser = argparse.ArgumentParser(description='CronPilot 关键路由冒烟测试', allow_abbrev=False)
    parser.add_argument('--check', action='store_true', help='CI 门禁模式')
    parser.add_argument('-v', '--verbose', action='store_true')
    args = parser.parse_args()
    start = time.time()
    passed, failed, errs = _run_internal_smoke(verbose=args.verbose or args.check)
    print(f'冒烟测试完成: {passed + failed} 请求场景, {passed} 通过, {failed} 失败 ({time.time()-start:.1f}s)')
    for error in errs:
        print(error)
    print('SMOKE_ROUTES: ' + ('FAIL' if failed else 'OK'))
    raise SystemExit(1 if failed else 0)


if __name__ == '__main__':
    main()
