#!/usr/bin/env python3
"""Real loopback HTTP and scheduler for the rev.4 retirement contract."""
import argparse
import http.cookiejar
import importlib
import json
import re
import secrets
import sys
import threading
import time
import urllib.request
from contextlib import ExitStack, contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from flask import Flask, request as incoming
from sqlalchemy import event, select, text
from sqlalchemy.engine import Engine, make_url
from werkzeug.serving import WSGIRequestHandler, make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.api_gates.http_contract import NoRedirect, request
from scripts.backend_test_resources import OwnedDockerService, OwnedSQLiteDirectory, require_owned_mysql


class QuietHandler(WSGIRequestHandler):
    def log_request(self, *args, **kwargs):
        pass


@contextmanager
def listening(application):
    server = make_server('127.0.0.1', 0, application, threaded=True, request_handler=QuietHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}'
    finally:
        server.shutdown()
        thread.join(5)
        server.server_close()
        assert not thread.is_alive()


def until(check):
    deadline = time.monotonic() + 9
    while time.monotonic() < deadline:
        value = check()
        if value:
            return value
        threading.Event().wait(.035)
    raise AssertionError('condition did not become true')


@contextmanager
def crossed(action, reached, resume):
    result = []
    def call():
        try:
            result.append(action())
        except Exception as error:
            result.append(error)
    thread = threading.Thread(target=call, daemon=True)
    thread.start()
    try:
        assert reached.wait(7), result
        yield result
    finally:
        resume.set()
        thread.join(7)
        assert not thread.is_alive()


def verify(db_url, jobs_url, scratch, stage_results):
    import configs

    sink = Flask('trigger-receiver')
    received = []
    response_gate = {}

    @sink.get('/<name>')
    def receive(name):
        received.append((name, incoming.args.get('cronpilot_trace_id')))
        if name in response_gate:
            assert response_gate[name].wait(7)
        return ('accepted', 500 if name == 'one-failure' else 200)

    token, password = secrets.token_urlsafe(24), secrets.token_urlsafe(22)
    config_text = (ROOT / 'conf.ci.ini').read_text()
    (scratch / 'conf.ini').write_text(config_text.replace('api_access_token=', 'api_access_token=' + token))
    with listening(sink) as receiver, ExitStack() as stack:
        stack.enter_context(patch.object(configs, '_proj_root', str(scratch)))
        import app as project
        from app import crons, db, scheduler
        from app.services import cron_service
        from app.services.conditional_jobstore import ConditionalJobStore, generation, remove_registration
        from config import TestingConfig
        from datas.model.cron_infos import CronInfos
        from datas.model.job_log import JobLog
        from datas.model.rbac_user import RbacUser
        from datas.model.resource_group import ResourceGroup
        from datas.model.task_group import TaskGroup
        from datas.model.user_group import UserGroup

        module = importlib.import_module('app.CuBackgroundScheduler')
        stack.enter_context(patch.object(module, '__file__', str(scratch / 'app' / 'scheduler.py')))
        allowed = {make_url(db_url), make_url(jobs_url)}
        original_connect = Engine.connect

        def connect(engine, *args, **kwargs):
            if engine.url not in allowed:
                raise AssertionError('unexpected database target')
            return original_connect(engine, *args, **kwargs)

        stack.enter_context(patch.object(Engine, 'connect', connect))
        store = ConditionalJobStore(url=jobs_url)
        settings = dict(SQLALCHEMY_DATABASE_URI=db_url, CRONPILOT_SCHEDULER_ENABLED=False,
                        SCHEDULER_JOBSTORES={'default': store}, JOBS=[], TESTING=False,
                        SECRET_KEY=secrets.token_hex(32), SERVER_NAME=None, DEBUG=False)
        for key, value in settings.items():
            stack.enter_context(patch.object(TestingConfig, key, value, create=True))
        stack.enter_context(patch.object(TestingConfig, 'init_app', lambda app: None))
        stack.enter_context(patch.object(project, 'setup_logging'))
        stack.enter_context(patch.object(crons, 'wechat_info_err'))
        stack.enter_context(patch.object(crons, '_notify_job_outcome'))

        def isolated_target(url, config):
            assert url.startswith(receiver + '/'), url
            return True, '', '127.0.0.1'

        stack.enter_context(patch.object(crons, 'validate_and_resolve_url', isolated_target))
        app = project.create_app('testing')
        for model in sorted((ROOT / 'datas/model').glob('*.py')):
            importlib.import_module(f'datas.model.{model.stem}')
        with app.app_context():
            engine = db.engine
            stack.callback(engine.dispose)
            db.create_all()
            user = RbacUser(username='rev4-owner', role='admin', is_active=1, auth_version=1,
                            email='rev4@owned.invalid', nickname='Owned', job_title='QA')
            user.set_password(password)
            restricted = RbacUser(username='rev4-restricted', role='operator', is_active=1, auth_version=1,
                                  email='restricted@owned.invalid', nickname='Owned', job_title='QA')
            restricted.set_password(password)
            db.session.add_all([user, restricted, ResourceGroup(id=1, name='outside'), ResourceGroup(id=2, name='inside')])
            db.session.flush()
            db.session.add(UserGroup(user_id=restricted.id, group_id=2))
            db.session.commit()
        scheduler.start(paused=True)
        stack.callback(scheduler.shutdown)

        def fixture(name, *, one_shot=False, registered=True, group=None):
            with app.app_context():
                run_date = (datetime.now(timezone.utc) + timedelta(seconds=3)).isoformat(timespec='seconds').replace(
                    '+00:00', 'Z') if one_shot else ''
                schedule = dict(run_date=run_date, hour='', minute='' if one_shot else '*',
                                second='' if one_shot else '*/1', day='', day_of_week='',
                                schedule_generation=secrets.token_hex(16))
                task = CronInfos(task_name=name, task_keyword='rev.4', req_url=receiver + '/' + name,
                                 status=1, schedule_is_utc=True, scope_type='GROUP' if group else 'GLOBAL', **schedule)
                db.session.add(task)
                if group:
                    db.session.flush()
                    db.session.add(TaskGroup(task_id=task.id, group_id=group))
                db.session.commit()
                task_id = task.id
                if registered:
                    cron_service.register_cron_job(task_id, schedule, replace_existing=False)
                return task_id

        def row(task_id):
            with engine.connect() as connection:
                task = connection.execute(select(CronInfos.__table__).where(CronInfos.id == task_id)).mappings().one()
                logs = connection.execute(select(JobLog.status, JobLog.fail_reason).where(
                    JobLog.cron_info_id == task_id).order_by(JobLog.id)).all()
            return task, logs

        def count(name):
            return len([item for item in received if item[0] == name])

        with listening(app) as base:
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect(),
                                                 urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            def csrf(client=opener):
                status, body, _ = request(base, 'GET', '/rbac/login', opener=client)
                if status == 302:
                    status, body, _ = request(base, 'GET', '/cron_list', opener=client)
                assert status == 200
                match = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', body)
                if not match:
                    match = re.search(r'name="csrf-token"[^>]*content="([^"]+)"', body)
                assert match
                return match.group(1)

            form_token = csrf()
            status, _, _ = request(base, 'POST', '/rbac/login',
                                   dict(username='rev4-owner', password=password, csrf_token=form_token), opener=opener)
            assert status == 302
            form_token = csrf()

            def api_retire(name):
                status, body, _ = request(base, 'POST', '/api/cron/retire',
                                          dict(task_name=name, reason='rev4 manual'), token=token)
                assert status == 200 and json.loads(body)['errcode'] == 0

            def web(path, task_id, *, code=0):
                status, body, _ = request(base, 'POST', path,
                                          dict(id=task_id, reason='rev4 manual', csrf_token=form_token), opener=opener)
                value = json.loads(body)
                assert status == 200 and value['errcode'] == code, (status, value)
                return value

            original_permit = crons.acquire_execution_permission
            for first, use_api in [('retire', False), ('retire', True), ('permit', True)]:
                name = f'{first}-{use_api}'
                task_id = fixture(name, registered=False)
                reached, resume = threading.Event(), threading.Event()
                def intercept(ident, *args):
                    assert ident == task_id
                    if first == 'permit':
                        original_permit(ident, *args)
                    reached.set()
                    assert resume.wait(7)
                    if first == 'retire':
                        original_permit(ident, *args)
                with patch.object(crons, 'acquire_execution_permission', intercept):
                    with crossed(lambda: web('/cron_run_now', task_id, code=int(first == 'retire')), reached, resume) as results:
                        if use_api:
                            api_retire(name)
                        else:
                            web('/cron_retire', task_id)
                        assert row(task_id)[0]['status'] == -1 and count(name) == 0
                    assert len(results) == 1 and not isinstance(results[0], Exception), results
                assert count(name) == (1 if first == 'permit' else 0)
                if first == 'retire':
                    assert row(task_id)[1][-1].fail_reason == 'execution_denied'
            name = 'lock-timeout'
            task_id = fixture(name, registered=False)
            other_id = fixture('different-task', registered=False) if engine.dialect.name == 'mysql' else None
            reached, resume = threading.Event(), threading.Event()
            def short_wait(connection, cursor, sql, parameters, context, many):
                if engine.dialect.name == 'sqlite' and sql.strip().upper() == 'BEGIN IMMEDIATE':
                    cursor.execute('PRAGMA busy_timeout=150')
                elif engine.dialect.name == 'mysql' and 'FOR UPDATE' in sql:
                    cursor.execute('SET SESSION innodb_lock_wait_timeout=1')
            def wait_to_admit(ident, *args):
                if ident == task_id:
                    reached.set()
                    assert resume.wait(7)
                return original_permit(ident, *args)

            event.listen(engine, 'before_cursor_execute', short_wait)
            try:
                with patch.object(crons, 'acquire_execution_permission', wait_to_admit):
                    with crossed(lambda: web('/cron_run_now', task_id, code=1), reached, resume) as results:
                        with engine.connect() as holder:
                            if engine.dialect.name == 'sqlite':
                                holder.exec_driver_sql('BEGIN IMMEDIATE')
                            else:
                                holder.execute(text('SELECT id FROM cron_infos WHERE id=:id FOR UPDATE'),
                                               {'id': task_id})
                                web('/cron_run_now', other_id)
                                assert count('different-task') == 1
                            resume.set()
                            # The production permission transaction must have failed while this lock still exists.
                            # SQLite's subsequent result-log write also needs the writer lock.
                            threading.Event().wait(.45 if engine.dialect.name == 'sqlite' else 1.35)
                            assert count(name) == 0
                            holder.rollback()
                    assert results and not isinstance(results[0], Exception), results
                assert row(task_id)[1][-1].fail_reason == 'execution_denied'
                assert count(name) == 0
                web('/cron_run_now', task_id)
                assert count(name) == 1
            finally:
                event.remove(engine, 'before_cursor_execute', short_wait)
            stage_results.append('permission and retirement orders')

            for name in ('one-success', 'one-failure', 'one-retired', 'one-permitted'):
                task_id = fixture(name, one_shot=True)
                reached, resume = threading.Event(), threading.Event()
                def hold(ident, *args):
                    if ident == task_id:
                        reached.set()
                        assert resume.wait(7)
                    return original_permit(ident, *args)
                response_gate[name] = threading.Event()
                with patch.object(crons, 'acquire_execution_permission', hold):
                    scheduler.resume()
                    try:
                        assert reached.wait(7)
                        assert row(task_id)[0]['status'] == 1 and count(name) == 0
                        until(lambda: scheduler.get_job(f'cron_{task_id}') is None)
                        if name == 'one-retired':
                            api_retire(name)
                        resume.set()
                        if name != 'one-retired':
                            until(lambda: count(name) == 1)
                            assert row(task_id)[0]['status'] == 1
                            if name == 'one-permitted':
                                api_retire(name)
                        response_gate[name].set()
                        until(lambda: row(task_id)[0]['status'] == -1 and row(task_id)[1]
                              and row(task_id)[1][-1].status not in ('pending', 'running'))
                    finally:
                        resume.set()
                        response_gate[name].set()
                        scheduler.pause()
                assert count(name) == (0 if name == 'one-retired' else 1)
                if name in ('one-retired', 'one-permitted'):
                    assert row(task_id)[0]['retire_reason'] == 'rev4 manual'
                elif name == 'one-failure':
                    assert row(task_id)[1][-1].status in ('fail', 'error')
                else:
                    assert row(task_id)[1][-1].status == 'success'
            name = 'one-misfire'
            task_id = fixture(name, one_shot=True)
            job = scheduler.scheduler.modify_job(f'cron_{task_id}', misfire_grace_time=1)
            while datetime.now(timezone.utc) <= job.next_run_time + timedelta(seconds=1):
                threading.Event().wait(.05)
            scheduler.resume()
            try:
                until(lambda: row(task_id)[0]['status'] == -1)
            finally:
                scheduler.pause()
            assert count(name) == 0 and row(task_id)[1][-1].fail_reason == 'scheduler'
            stage_results.append('one-shot success, failure, misfire, manual retirement and completion order')

            original_register = cron_service.register_cron_job
            for stop_after, use_api in [(False, False), (True, True)]:
                name = f'recovery-{stop_after}'
                task_id = fixture(name, registered=False)
                reached, resume = threading.Event(), threading.Event()
                def register(ident, *args, **kwargs):
                    assert ident == task_id and kwargs['paused']
                    if stop_after:
                        job = original_register(ident, *args, **kwargs)
                    reached.set()
                    assert resume.wait(7)
                    return job if stop_after else original_register(ident, *args, **kwargs)
                with patch.object(cron_service, 'register_cron_job', register):
                    with crossed(lambda: web('/cron_reschedule', task_id, code=1), reached, resume) as results:
                        if use_api:
                            api_retire(name)
                        else:
                            web('/cron_retire', task_id)
                    assert results and not isinstance(results[0], Exception), results
                assert row(task_id)[0]['status'] == -1
                assert scheduler.get_job(f'cron_{task_id}') is None and count(name) == 0

            name = 'recovery-positive'
            task_id = fixture(name, registered=False)
            web('/cron_reschedule', task_id)
            job_id = f'cron_{task_id}'
            previous = generation(scheduler.get_job(job_id))
            from apscheduler.jobstores.base import JobLookupError
            try:
                remove_registration(scheduler, job_id, secrets.token_hex(16))
            except JobLookupError:
                pass
            else:
                raise AssertionError('stale removal succeeded')
            assert generation(scheduler.get_job(job_id)) == previous
            scheduler.resume()
            try:
                until(lambda: count(name) >= 1)
            finally:
                scheduler.pause()
            api_retire(name)
            assert all(trace for _, trace in received)
            name = 'recovery-competing'
            task_id = fixture(name, registered=False)
            reached, resume = threading.Event(), threading.Event()
            once = threading.Lock()
            def competing(ident, *args, **kwargs):
                if once.acquire(blocking=False):
                    reached.set()
                    assert resume.wait(7)
                return original_register(ident, *args, **kwargs)
            with patch.object(cron_service, 'register_cron_job', competing):
                with crossed(lambda: web('/cron_reschedule', task_id, code=1), reached, resume) as results:
                    web('/cron_reschedule', task_id)
                    winner = generation(scheduler.get_job(f'cron_{task_id}'))
                assert results and not isinstance(results[0], Exception), results
            assert generation(scheduler.get_job(f'cron_{task_id}')) == winner
            api_retire(name)

            name = 'cleanup-error'
            task_id = fixture(name)
            job_id = f'cron_{task_id}'
            with patch.object(store, 'remove_job', side_effect=RuntimeError('owned cleanup fault')):
                api_retire(name)
                assert scheduler.get_job(job_id) is not None
                scheduler.resume()
                try:
                    until(lambda: row(task_id)[1] and row(task_id)[1][-1].fail_reason == 'execution_denied')
                    assert count(name) == 0
                finally:
                    scheduler.pause()
            assert row(task_id)[0]['status'] == -1
            name = 'registration-error'
            task_id = fixture(name, registered=False)
            with patch.object(store, 'add_job', side_effect=RuntimeError('owned registration fault')):
                web('/cron_reschedule', task_id, code=1)
            assert row(task_id)[0]['status'] == 1 and scheduler.get_job(f'cron_{task_id}') is None
            assert count(name) == 0

            name = 'scope-denial'
            task_id = fixture(name, registered=False, group=1)
            restricted = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect(),
               urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            status, _, _ = request(base, 'POST', '/rbac/login', dict(
                username='rev4-restricted', password=password, csrf_token=csrf(restricted)), opener=restricted)
            assert status == 302
            status, body, _ = request(base, 'POST', '/cron_reschedule', dict(
                id=task_id, csrf_token=csrf(restricted)), opener=restricted)
            assert status == 403 and '无权' in body
            assert row(task_id)[0]['status'] == 1 and scheduler.get_job(f'cron_{task_id}') is None
            assert count(name) == 0
            stage_results.append('recovery versus both retirement endpoints, conditional cleanup and scope denial')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backend', choices=('sqlite', 'mysql'), required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--mysql-image', help='Existing local image ID or tag')
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    results = []
    with OwnedSQLiteDirectory() as scratch:
        if args.backend == 'sqlite':
            verify(scratch.url('business.sqlite'), scratch.url('schedule.sqlite'), scratch.root, results)
        else:
            owner = OwnedDockerService('mysql', args.output_dir)
            if args.mysql_image:
                owner.IMAGES = dict(owner.IMAGES, mysql=args.mysql_image)
            with owner:
                urls = [require_owned_mysql(owner.create_database(f'cronpilot_rev4_{name}_{owner.run_id}'), owner)
                        for name in ('business', 'schedule')]
                verify(*urls, scratch.root, results)
    report = {'backend': args.backend, 'status': 'PASS', 'stages': results}
    (args.output_dir / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
