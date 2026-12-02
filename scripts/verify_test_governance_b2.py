#!/usr/bin/env python3
"""Owned memory-only HTTP fixture and B2 assertion calibration; no browser driver.

--serve also supports CUA page verification. The execution/scheduler edges are
explicit substitutes; this does not validate outbound triggers or a JobStore.
"""
import argparse
import contextlib
import importlib
import io
import json
import os
import subprocess
import sys
import time
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PASSWORD = 'Governance-isolated-fixture-2026!'


def prepare(output):
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError('evidence_directory_not_empty')
    output.mkdir(parents=True, exist_ok=True)


def serve(output, port):
    from flask import jsonify, request, session
    from sqlalchemy import func, select
    from sqlalchemy.engine import Engine
    from werkzeug.serving import make_server

    import app as project
    from app.rbac.decorators import require_permission
    from config import TestingConfig
    from datas.model.cron_infos import CronInfos
    from datas.model.job_log import JobLog
    from datas.model.rbac_user import RbacUser
    from datas.model.resource_group import ResourceGroup
    from datas.model.user_group import UserGroup
    from datas.utils.times import utc_now_hms

    prepare(output)
    connect = Engine.connect
    observed = []
    executions = []

    def only_memory(engine, *args, **kwargs):
        if engine.url.drivername != 'sqlite' or engine.url.database != ':memory:':
            raise RuntimeError('governance_fixture_forbids_nonmemory_connection')
        return connect(engine, *args, **kwargs)

    def execution_boundary(task_id, trigger_source='manual'):
        executions.append(task_id)
        now = utc_now_hms()
        row = JobLog(trace_id=str(uuid.uuid4()), cron_info_id=task_id, status='success',
                     content='isolated execution substitute', trigger_source=trigger_source,
                     create_time=now, started_at=now, finished_at=now)
        project.db.session.add(row)
        project.db.session.commit()
        return row.id

    with contextlib.ExitStack() as stack:
        for replacement in (
            patch.object(TestingConfig, 'SQLALCHEMY_DATABASE_URI', 'sqlite:///:memory:'),
            patch.object(TestingConfig, 'SQLALCHEMY_ENGINE_OPTIONS', {'pool_recycle': -1}),
            patch.object(TestingConfig, 'CRONPILOT_SCHEDULER_ENABLED', False),
            patch.object(project, 'setup_logging'),
            patch.object(project.scheduler, 'init_app'),
            patch.object(project.scheduler, 'start', side_effect=AssertionError('scheduler_start_forbidden')),
            patch.object(Engine, 'connect', only_memory),
            patch('requests.sessions.Session.request', side_effect=AssertionError('outbound_forbidden')),
        ):
            stack.enter_context(replacement)
        app = project.create_app('testing')
        app.config.update(SECRET_KEY='governance-owned-memory-secret', CSRF_BYPASS_IN_TESTING=False)
        for source in (ROOT / 'datas/model').glob('*.py'):
            importlib.import_module('datas.model.' + source.stem)
        with app.app_context():
            project.db.create_all()
            group = ResourceGroup(name='governance-owned-group')
            project.db.session.add(group)
            project.db.session.flush()
            for role in ('admin', 'operator', 'viewer'):
                user = RbacUser(username='gov-' + role, role=role, is_active=1, auth_version=1,
                                nickname='Governance ' + role, email=role + '@example.invalid', job_title='tech')
                user.set_password(PASSWORD)
                project.db.session.add(user)
                project.db.session.flush()
                if role != 'admin':
                    project.db.session.add(UserGroup(user_id=user.id, group_id=group.id))
            project.db.session.commit()
        for replacement in (
            patch('app.services.url_security._resolve_host_ips', return_value={'93.184.216.34'}),
            patch('app.services.cron_service.register_cron_job'),
            patch('app.services.cron_status_apply.apply_status', return_value='isolated scheduler boundary'),
            patch('app.crons.cron_do', side_effect=execution_boundary),
        ):
            stack.enter_context(replacement)

        @app.after_request
        def record(response):
            if request.method == 'POST' and request.path in ('/cron_run_now', '/update_status'):
                data = response.get_json(silent=True) or {}
                states = list(project.db.session.execute(select(CronInfos.id, CronInfos.status)))
                observed.append({'path': request.path, 'status': response.status_code,
                                 'role': session.get('role'), 'errcode': data.get('errcode'),
                                 'reason': data.get('errmsg'), 'executions': len(executions),
                                 'task_states': [list(row) for row in states]})
            return response

        @app.get('/__governance__/observations')
        @require_permission('user:manage')
        def observations():
            return jsonify(executions=executions, posts=observed,
                           groups=[g.name for g in project.db.session.scalars(select(ResourceGroup))],
                           users=[u.username for u in project.db.session.scalars(select(RbacUser))],
                           job_logs=project.db.session.scalar(select(func.count()).select_from(JobLog)))

        server = make_server('127.0.0.1', port, app, threaded=False)
        (output / 'ready.json').write_text(json.dumps({
            'base_url': 'http://127.0.0.1:%s' % server.server_port, 'pid': os.getpid(),
            'database': 'sqlite:///:memory:', 'outbound': 'forbidden',
            'scheduler': 'substitute', 'execution': 'substitute_with_real_job_log_write',
        }, indent=2))
        try:
            server.serve_forever()
        finally:
            server.server_close()
            with app.app_context():
                project.db.session.remove()
                project.db.engine.dispose()


@contextlib.contextmanager
def owned_service(output):
    """Only the child started here is terminated, including on setup failure."""
    prepare(output)
    server_output = output / 'server'
    server_log = (output / 'server.log').open('w')
    child = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), '--serve',
                              '--output-dir', str(server_output)], cwd=ROOT,
                             stdout=server_log, stderr=subprocess.STDOUT)
    try:
        deadline = time.monotonic() + 30
        while not (server_output / 'ready.json').exists():
            if child.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError('owned_http_fixture_not_ready')
            time.sleep(0.1)
        ready = json.loads((server_output / 'ready.json').read_text())
        yield ready
    finally:
        if child.poll() is None:
            child.terminate()
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait(timeout=10)
        server_log.close()


def verify_http(output, complete=False):
    with owned_service(output) as ready:
        with patch.dict(os.environ, {'SKIP_INTEGRATION': '1'}):
            from tests import test_cron_ops_integration as ops
        ops.BASE_URL = ready['base_url']
        ops.WRITER_USER, ops.WRITER_PASS = 'gov-operator', PASSWORD
        ops.VIEWER_USER, ops.VIEWER_PASS = 'gov-viewer', PASSWORD
        classes = [ops.TestRunNowIntegration, ops.TestUpdateStatusIntegration]
        if complete:
            with patch.dict(os.environ, {'SKIP_INTEGRATION': '1'}):
                from tests import test_csrf_integration as csrf
            csrf.BASE_URL = ready['base_url']
            csrf.LOGIN_USER, csrf.LOGIN_PASS = 'gov-admin', PASSWORD
            classes += [csrf.TestCsrfGroupsAdd, csrf.TestCsrfUsersAdd]
        for cls in classes:
            cls.__unittest_skip__ = False
        suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(cls)
                                   for cls in classes)
        expected = [case.id() for group in suite for case in group]
        stream = io.StringIO()
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        (output / 'http-tests.log').write_text(stream.getvalue())
        admin = ops._login_session('gov-admin', PASSWORD)
        response = admin.get(ops.BASE_URL + '/__governance__/observations', timeout=5)
        if response.status_code != 200:
            raise RuntimeError('observations_unavailable')
        observations = response.json()
        (output / 'observations.json').write_text(json.dumps(observations, ensure_ascii=False, indent=2))
        if not result.wasSuccessful() or result.skipped or result.testsRun != (11 if complete else 7):
            raise RuntimeError('http_assertions_failed')
        if complete and ('IntegrationWithToken' not in observations['groups'] or
                         'integration_with_token' not in observations['users'] or
                         'IntegrationNoToken' in observations['groups'] or
                         'integration_no_token' in observations['users']):
            raise RuntimeError('csrf_database_effects_mismatch')
        if len(observations['executions']) != 1 or observations['job_logs'] != 1:
            raise RuntimeError('denial_or_success_execution_count_mismatch')
        rejected = [row for row in observations['posts'] if row['errcode'] != 0]
        if len(rejected) != 5:
            raise RuntimeError('denial_matrix_incomplete')
        summary = {'status': 'PASS', 'tests': result.testsRun, 'skipped': 0,
                   'expected_scenes': expected, 'completed_scenes': expected,
                   'negative_http_posts': len(rejected), 'execution_calls': 1,
                   'boundary': 'real owned socket/factory/auth/CSRF/DB, substituted scheduler and trigger',
                   'source': ready}
        (output / 'result.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2))
        print(json.dumps(summary, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--serve', action='store_true')
    parser.add_argument('--port', type=int, default=0)
    parser.add_argument('--complete', action='store_true', help='all 11 owned HTTP cases')
    args = parser.parse_args()
    if args.serve:
        serve(args.output_dir.resolve(), args.port)
    else:
        verify_http(args.output_dir.resolve(), args.complete)


if __name__ == '__main__':
    main()
