#!/usr/bin/env python3
"""Verify task scope transitions over loopback HTTP and an owned database."""
import argparse
import json
import secrets
import sys
import threading
from contextlib import ExitStack, contextmanager
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from apscheduler.jobstores.memory import MemoryJobStore
from sqlalchemy import event, select, text
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.exc import OperationalError
from werkzeug.serving import WSGIRequestHandler, make_server

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.api_gates.http_contract import request
from scripts.backend_test_resources import OwnedDockerService, OwnedSQLiteDirectory, require_owned_mysql

ENTRIES = (('POST', '/api/cron'), ('POST', '/api/cron/add'), ('GET', '/api/cron/add'))


class QuietHandler(WSGIRequestHandler):
    def log_request(self, *args, **kwargs):
        pass


@contextmanager
def service(url, owned):
    import configs

    with ExitStack() as stack:
        tokens = {role: secrets.token_urlsafe(24) for role in ('admin', 'operator', 'multi')}
        config_dir = OwnedSQLiteDirectory()
        stack.callback(config_dir.close)
        config = (ROOT / 'conf.ci.ini').read_text()
        config = config.replace('api_access_token=', 'api_access_token=' + tokens['admin'])
        (config_dir.root / 'conf.ini').write_text(config)
        stack.enter_context(patch.object(configs, '_proj_root', str(config_dir.root)))

        import app as project
        from config import TestingConfig
        from app import api as api_package
        from app import db, scheduler

        candidate_url = make_url(url)
        connect = Engine.connect

        def owned_connect(engine, *args, **kwargs):
            if engine.url != candidate_url:
                raise AssertionError('unexpected database target')
            if isinstance(owned, OwnedSQLiteDirectory):
                owned.assert_identity()
            return connect(engine, *args, **kwargs)

        stack.enter_context(patch.object(Engine, 'connect', owned_connect))
        for name, value in {
            'SQLALCHEMY_DATABASE_URI': url,
            'SECRET_KEY': secrets.token_hex(32),
            'CRONPILOT_SCHEDULER_ENABLED': False,
            'SCHEDULER_JOBSTORES': {'default': MemoryJobStore()},
            'JOBS': [],
            'TESTING': False,
            'DEBUG': False,
            'SERVER_NAME': None,
        }.items():
            stack.enter_context(patch.object(TestingConfig, name, value, create=True))
        stack.enter_context(patch.object(TestingConfig, 'init_app', lambda app: None))
        stack.enter_context(patch.object(project, 'setup_logging'))
        stack.enter_context(patch.object(api_package, '_SCOPE_CACHE', {}))
        stack.enter_context(patch('app.services.url_security._resolve_host_ips', return_value={'93.184.216.34'}))
        stack.enter_context(patch('requests.sessions.Session.request', side_effect=AssertionError('outbound HTTP blocked')))
        application = project.create_app('testing')
        from datas.model.cron_infos import CronInfos
        from datas.model.operation_log import OperationLog
        from datas.model.rbac_audit_log import RbacAuditLog
        from datas.model.rbac_user import RbacUser
        from datas.model.resource_group import ResourceGroup
        from datas.model.tag import Tag
        from datas.model.task_group import TaskGroup
        from datas.model.task_tag import TaskTag
        from datas.model.user_group import UserGroup

        with application.app_context():
            engine = db.engine
            stack.callback(engine.dispose)
            models = (CronInfos, OperationLog, RbacAuditLog, RbacUser, ResourceGroup, Tag,
                      TaskGroup, TaskTag, UserGroup)
            db.metadata.create_all(engine, tables=[model.__table__ for model in models])
            db.session.add_all([ResourceGroup(id=1, name='A'), ResourceGroup(id=2, name='B')])
            for role, groups in [('operator', [1]), ('multi', [1, 2])]:
                user = RbacUser(username='scope-' + role, role='operator', is_active=1,
                                auth_version=1, api_token=tokens[role], password_hash='unused')
                db.session.add(user)
                db.session.flush()
                db.session.add_all(UserGroup(user_id=user.id, group_id=gid) for gid in groups)

            for ident, group_id in [(1, 1), (2, None), (3, 2)]:
                db.session.add(Tag(id=ident, name='Daily', group_id=group_id))

            for ident in range(1, len(ENTRIES) + 2):
                db.session.add(CronInfos(
                    id=ident, task_name=f'scope-{ident}', task_keyword='scope verification',
                    req_url='https://example.org/owned', req_method='GET', req_body='',
                    run_date='', day_of_week='', day='', hour='1', minute='0', second='',
                    created_at=1, updated_at=1, status=1, scope_type='GROUP',
                ))
                db.session.add(TaskGroup(task_id=ident, group_id=1))
                db.session.add(TaskTag(task_id=ident, tag_id=1))
            db.session.commit()

        scheduler.start(paused=True)
        stack.callback(scheduler.shutdown)
        for ident in range(1, len(ENTRIES) + 2):
            scheduler.add_job(id=f'cron_{ident}', func=lambda: None, trigger='date',
                              run_date=datetime(2099, 1, 1, tzinfo=timezone.utc))

        server = make_server('127.0.0.1', 0, application, request_handler=QuietHandler)
        stack.callback(server.server_close)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f'http://127.0.0.1:{server.server_port}', tokens, engine, scheduler
        finally:
            server.shutdown()
            thread.join(timeout=5)
            if thread.is_alive():
                raise RuntimeError('HTTP test server did not stop')


def snapshot(engine, task_id):
    with engine.connect() as connection:
        row = dict(connection.execute(text(
            'SELECT * FROM cron_infos WHERE id=:id'
        ), {'id': task_id}).mappings().one())
        groups = [row[0] for row in connection.execute(text(
            'SELECT group_id FROM task_groups WHERE task_id=:id'
        ), {'id': task_id})]
        labels = [tuple(row) for row in connection.execute(text(
            'SELECT tags.id, tags.name, tags.group_id FROM tags JOIN task_tags '
            'ON task_tags.tag_id=tags.id WHERE task_tags.task_id=:id ORDER BY tags.id'
        ), {'id': task_id})]
        audits = [json.loads(row[0]) for row in connection.execute(text(
            "SELECT detail_json FROM operation_log WHERE target_id=:id AND action='update_cron' ORDER BY id"
        ), {'id': task_id})]
        definitions = [tuple(row) for row in connection.execute(text(
            'SELECT id, name, group_id FROM tags ORDER BY id'
        ))]
    return row, groups, labels, audits, definitions


def verify(base, tokens, engine, scheduler):
    results = []
    sibling_id = len(ENTRIES) + 1
    untouched = snapshot(engine, sibling_id)
    dml = []
    control = {'mode': None, 'hits': 0}

    def observe(connection, cursor, sql, parameters, context, many):
        normalized = ' '.join(sql.lower().replace('`', '').split())
        command = normalized.split(' ', 1)[0]
        if command in ('insert', 'update', 'delete'):
            dml.append(' '.join(normalized.split()[:3]))
        if (normalized.startswith('insert into task_tags') and control['mode'] == 'rollback'
                and 'insert into tags' in dml):
            assert 'delete from task_groups' in dml, dml
            control.update(mode=None, hits=control['hits'] + 1)
            raise OperationalError('injected task tag link failure', None, RuntimeError('owned fault'))
        if normalized.startswith('update cron_infos') and control['mode'] == 'conflict':
            task_id = control['task_id']
            control.update(mode=None, hits=control['hits'] + 1)
            with engine.begin() as other:
                other.execute(text(
                    "UPDATE cron_infos SET task_keyword='concurrent edit', "
                    'edit_revision=edit_revision+1 WHERE id=:id'
                ), {'id': task_id})

    event.listen(engine, 'before_cursor_execute', observe)
    try:
        for ident, (method, path) in enumerate(ENTRIES, 1):
            base_fields = dict(task_name=f'scope-{ident}', task_keyword='scope verification',
                               req_url='https://example.org/owned', hour='1', minute='0', ds_ms='2')
            start = snapshot(engine, ident)
            next_run = scheduler.get_job(f'cron_{ident}').next_run_time

            def send(changes, role='admin', code=0, status=200, message=None):
                http_status, body, _ = request(base, method, path, dict(base_fields, **changes), tokens[role])
                payload = json.loads(body)
                assert (http_status, payload['errcode']) == (status, code), (http_status, payload)
                if message:
                    assert message in payload['errmsg'], payload

            def transition(changes, scope, group, tag):
                previous = snapshot(engine, ident)
                send(changes)
                result = snapshot(engine, ident)
                row, groups, labels, audits, definitions = result
                assert row['scope_type'] == scope, (scope, row['scope_type'])
                assert groups == ([group] if group is not None else []), groups
                assert labels == [(tag, 'Daily', group)], labels
                assert row['edit_revision'] == previous[0]['edit_revision'] + 1
                assert len(audits) == len(previous[3]) + 1
                old_group = previous[1][0] if previous[1] else None
                assert audits[-1]['group_id'] == {'old': old_group, 'new': group}, audits[-1]
                assert definitions == start[4]
                dml.clear()
                send(changes)
                assert not dml, dml
                assert snapshot(engine, ident) == result
                return result

            transition({} if ident == 1 else {'group_name': '   '}, 'GLOBAL', None, 2)
            transition({'group_name': 'A'}, 'GROUP', 1, 1)
            transition({'group_name': 'B'}, 'GROUP', 2, 3)

            current = snapshot(engine, ident)
            send({'group_name': 'A'}, role='operator', code=1, message='任务不存在')
            assert snapshot(engine, ident) == current
            transition({'group_name': 'A'}, 'GROUP', 1, 1)
            current = snapshot(engine, ident)
            send({'group_name': 'B'}, role='operator', code=1,
                 status=400 if path == '/api/cron' else 200, message='本人所属业务组')
            send({}, role='multi', code=1, status=400 if path == '/api/cron' else 200, message='请指定 group_name')
            assert snapshot(engine, ident) == current

            dml.clear()
            send({'timeout_sec': 10}, role='operator')
            assert not any('task_groups' in stmt or 'task_tags' in stmt for stmt in dml), dml
            updated = snapshot(engine, ident)
            assert updated[0]['timeout_sec'] == 10 and updated[1:3] == current[1:3]
            assert updated[0]['edit_revision'] == current[0]['edit_revision'] + 1
            # This label has no counterpart in B. A failed move must also undo its new definition.
            with engine.begin() as fixture:
                result = fixture.execute(text(
                    "INSERT INTO tags (name, group_id, description, created_by, create_time, update_time) "
                    "VALUES (:name, 1, '', '', 1, 1)"
                ), {'name': f'extra-{ident}'})
                fixture.execute(text(
                    'INSERT INTO task_tags (task_id, tag_id) VALUES (:task, :tag)'
                ), {'task': ident, 'tag': result.lastrowid})
            before_fault = snapshot(engine, ident)
            dml.clear()
            hits = control['hits']
            control.update(mode='rollback')
            send({'group_name': 'B', 'timeout_sec': 15}, code=1, message='保存失败')
            assert control['hits'] == hits + 1 and snapshot(engine, ident) == before_fault
            dml.clear()
            control.update(mode='conflict', task_id=ident)
            send({'group_name': 'B', 'timeout_sec': 15}, code=1, message='已被修改')
            winner = snapshot(engine, ident)
            assert control['hits'] == hits + 2
            assert winner[0]['task_keyword'] == 'concurrent edit'
            assert winner[0]['edit_revision'] == before_fault[0]['edit_revision'] + 1
            assert winner[0]['timeout_sec'] == 10 and winner[1:] == before_fault[1:]
            assert not any('task_groups' in stmt or 'task_tags' in stmt for stmt in dml), dml
            assert snapshot(engine, sibling_id)[:4] == untouched[:4]
            assert scheduler.get_job(f'cron_{ident}').next_run_time == next_run
            results.append(dict(method=method, path=path, status='PASS',
                                verified=['three scope directions', 'tag namespace and shared tags',
                                          'repeat with zero DML', 'source and target authorization',
                                          'same-group timeout', 'rollback after group DML',
                                          'version conflict', 'unchanged next execution']))
    finally:
        event.remove(engine, 'before_cursor_execute', observe)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backend', choices=('sqlite', 'mysql'), required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=False)
    if args.backend == 'sqlite':
        with OwnedSQLiteDirectory() as owner:
            with service(owner.url('scope.sqlite'), owner) as resources:
                results = verify(*resources)
    else:
        with OwnedDockerService('mysql', args.output_dir) as owner:
            url = require_owned_mysql(owner.create_database('cronpilot_api_scope_' + owner.run_id), owner)
            with service(url, owner) as resources:
                results = verify(*resources)
    report = dict(status='PASS', backend=args.backend, results=results)
    (args.output_dir / 'result.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report))


if __name__ == '__main__':
    main()
