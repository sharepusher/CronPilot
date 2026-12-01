#!/usr/bin/env python3
"""Owned memory-only CUA fixture; production auth/templates/services, inert scheduler."""
import argparse
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def serve(output, port):
    from bs4 import BeautifulSoup
    from flask import request, session
    from sqlalchemy import func, select
    from werkzeug.serving import make_server

    import tests.test_request_trace_status as status
    from app import db
    from config import TestingConfig
    from datas.model.cron_infos import CronInfos
    from datas.model.operation_log import OperationLog
    from tests.test_retire_button_permissions import TestRetireButtonPermissions as Fixture

    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        raise ValueError('evidence_directory_not_empty')
    output.mkdir(parents=True, exist_ok=True)
    # The reused fixture installs Engine.connect memory ownership and outbound/start guards.
    initialized = False
    try:
        with patch.object(TestingConfig, 'SQLALCHEMY_ENGINE_OPTIONS', {'pool_recycle': -1}):
            Fixture.setUpClass()
        initialized = True
        app = Fixture.app
        app.config['TESTING'] = False
        normal, orphan, retired = (status.TestStatusTrace.active_id,
                                   status.TestStatusTrace.extra_ids[0], status.TestStatusTrace.extra_ids[1])
        with app.app_context():
            for task_id, name, state in ((normal, 'Permission normal', 1),
                                         (orphan, 'Permission orphan', 1),
                                         (retired, 'Permission retired', -1)):
                row = db.session.get(CronInfos, task_id)
                row.task_name, row.status = name, state
            db.session.commit()
        calls = []

        def remove(*args, **kwargs):
            calls.append({'operation': 'remove', 'args': list(args)})

        scheduler = SimpleNamespace(get_job=Mock(return_value=None), remove_job=remove,
                                    add_job=Mock(side_effect=AssertionError('register_not_in_this_scenario')))
        cache = {'orphan_ids': {orphan}, 'orphan_count': 1, 'total_scanned': 4, 'updated_at': 0}

        @app.after_request
        def observe(response):
            if request.path.startswith('/static/'):
                return response
            payload = response.get_json(silent=True)
            html = payload.get('rows', '') if isinstance(payload, dict) else response.get_data(as_text=True)
            soup = BeautifulSoup(html, 'html.parser')
            rows = soup.select('#cp-dashboard-tbody > tr') if not request.args.get('partial') else soup.select('tr')
            actions = []
            for row in rows:
                name = row.select_one('a.tc-name')
                if name:
                    actions.append({'name': name.get_text(), 'retire': len(row.select('[onclick^="cpRetire("]')),
                                    'reschedule': len(row.select('[onclick^="cpReschedule("]')),
                                    'dividers': len(row.select('.c-div'))})
            entry = {'method': request.method, 'path': request.path, 'query': request.query_string.decode(),
                     'actor': session.get('username'), 'role': session.get('role'),
                     'status': response.status_code, 'actions': actions,
                     'errcode': payload.get('errcode') if isinstance(payload, dict) else None,
                     'reason': payload.get('errmsg') if isinstance(payload, dict) else None,
                     'tasks': {str(t.id): {'status': t.status, 'reason': t.retire_reason,
                                          'retired_at': t.retired_at} for t in db.session.scalars(select(CronInfos))},
                     'operation_logs': db.session.scalar(select(func.count()).select_from(OperationLog)),
                     'scheduler_calls': list(calls)}
            with (output / 'http.jsonl').open('a') as stream:
                stream.write(json.dumps(entry, ensure_ascii=False) + '\n')
            return response

        manifest = {'owned_port': port, 'memory_only': True, 'outbound_forbidden': True,
                    'scheduler_boundary': 'remove recorded; scheduler start/outbound/register forbidden',
                    'normal': normal, 'orphan': orphan, 'retired': retired, 'outside': Fixture.outside_id,
                    'users': {'operator': 'b3-operator', 'viewer': 'b3-viewer',
                              'business_admin': 'b5b-admin', 'seed': 'admin'}}
        (output / 'fixture.json').write_text(json.dumps(manifest, indent=2) + '\n')
        with patch('app.crons._orphan_cache', cache), patch('app.services.cron_service.scheduler', scheduler):
            server = make_server('127.0.0.1', port, app)
            try:
                print('RETIRE_FIXTURE_READY http://127.0.0.1:%s' % server.server_port, flush=True)
                server.serve_forever()
            finally:
                server.server_close()
    finally:
        if initialized:
            Fixture.tearDownClass()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--port', type=int, default=51017)
    args = parser.parse_args()
    serve(args.output_dir.resolve(), args.port)
