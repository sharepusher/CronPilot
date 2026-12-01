"""B5b memory-owned CUA fixture and HTTP/file-log evidence verifier."""
import argparse
import json
import logging
import sys
import uuid
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def require(value, reason):
    if not value:
        raise ValueError(reason)


def verify(output, *, check_headers=True):
    rows = [json.loads(s) for s in (output / 'http.jsonl').read_text().splitlines()]
    logs = [json.loads(s) for s in (output / 'request-events.jsonl').read_text().splitlines()]
    checks = json.loads((output / 'interaction-checks.json').read_text())
    require(checks['cancel_before'] == checks['cancel_after'], 'cancel_sent_http')
    require(checks['empty_retire_before'] == checks['empty_retire_after'], 'invalid_retire_sent_post')
    roots = [r for r in rows if r['path'] in ('/update_status', '/cron_retire', '/cron_reschedule')]
    recon = [r for r in rows if r['path'] == '/cron_status_check']
    require(len(roots) == 4 and len(recon) == 1, 'missing_actions')
    actions = sorted(roots + recon, key=lambda r: rows.index(r))
    require(len({r['id'] for r in actions}) == 5, 'actions_not_independent')
    expected_paths = [
        ['/update_status', '/cron_status_apply', '/task_detail'],
        ['/cron_status_check', '/cron_status_apply', '/task_detail'],
        ['/update_status', '/task_detail'],
        ['/cron_reschedule', '/cron_list'],
        ['/cron_retire', '/cron_list'],
    ]
    for index, root in enumerate(actions):
        chain = [r for r in rows if r['id'] == root['id']]
        require([r['path'] for r in chain] == expected_paths[index], 'chain_paths_mismatch')
        if check_headers:
            require(all(r['incoming_id'] == root['id'] for r in chain[:-1]), 'request_header_mismatch')
        require(all(r['response_id'] == root['id'] and r['generated'] == 0 for r in chain),
                'response_or_generation_mismatch')
        require(chain[-1]['navigation_ids'] == [root['id']] and chain[-1]['status'] == 200,
                'result_not_adopted')
        require(chain[-1]['query_id'] == '1' if index < 3 else chain[-1]['task_filter'] == 'B5b',
                'result_business_query_changed')
        require(chain[-1]['has_main'] and chain[-1]['role'] == root['role'], 'result_page_identity')
        require(all(r['errcode'] == 0 for r in chain[:-1]) if index else
                chain[0]['errcode'] == 1 and chain[0]['has_retry_token'] and chain[1]['errcode'] == 0,
                'business_branch_mismatch')
        if index == 4:
            require(chain[-1]['task_states'].get(str(root['body_id'])) == -1, 'retire_not_persisted')
        expected = Counter((r['method'], r['endpoint'], r['status']) for r in chain)
        actual = Counter((r['method'], r['endpoint'], r['status_code']) for r in logs
                         if r.get('event') == 'request.completed' and r.get('request_id') == root['id'])
        require(expected == actual, 'file_completion_mismatch')
    require(any(r['path'] == '/task_detail' and r['status'] == 403 and r['role'] == 'operator'
                for r in rows), 'scope_denial_missing')
    require(any(r['path'] == '/cron_list' and r['status'] == 200 and r['role'] == 'viewer'
                and not r['write_button'] for r in rows), 'viewer_visibility_missing')
    return {'status': 'PASS', 'actions': 5, 'http_observations': len(rows),
            'boundary': 'real production HTTP/auth/CSRF/scope/services/DB; scheduler seams synthetic; UI via CUA'}


def serve(output, port):
    from bs4 import BeautifulSoup
    from flask import g, request, session
    from werkzeug.serving import make_server

    from app import db
    from app.logging_config import _ContextInjectFilter, _CronPilotJsonFormatter
    from app.request_tracking import _STATE_KEY
    from app.services.cron_edit_apply import EditWriteError
    from config import TestingConfig
    from datas.model.cron_infos import CronInfos
    from tests.test_request_trace_status import TestStatusTrace as Fixture

    require(not any(output.iterdir()), 'fixture_directory_not_empty')
    with patch.object(TestingConfig, 'SQLALCHEMY_ENGINE_OPTIONS',
                      dict(TestingConfig.SQLALCHEMY_ENGINE_OPTIONS, pool_recycle=-1)):
        Fixture.setUpClass()
    patches = []
    handler = None
    try:
        app = Fixture.app
        app.config['TESTING'] = False
        with app.app_context():
            task = db.session.get(CronInfos, Fixture.active_id)
            task.task_name, task.status = 'B5b-status-probe', 0
            db.session.commit()
        orphan = {'orphan_ids': {Fixture.extra_ids[1]}, 'orphan_count': 1, 'total_scanned': 4, 'updated_at': 0}
        calls = []
        def apply(task_id, revision, target, *, retry=False):
            calls.append({'operation': 'status', 'task_id': task_id, 'target': target['status'],
                          'retry': retry, 'id': g.request_id})
            if len(calls) == 1:
                raise EditWriteError('B5b隔离调度边界：首次应用失败，请人工重试')
            return 'B5b隔离调度边界：已应用明确目标'
        def seam(operation):
            def record(*args, **kwargs):
                calls.append({'operation': operation, 'id': g.request_id})
                return None
            return record
        generated = Mock(wraps=uuid.uuid4)
        replacements = (
            patch('app.services.cron_status_apply.apply_status', side_effect=apply),
            patch('app.services.cron_service.scheduler', SimpleNamespace(
                get_job=Mock(return_value=None), add_job=seam('register'), remove_job=seam('remove'))),
            patch('app.crons._orphan_cache', orphan),
            patch('app.request_tracking.uuid', SimpleNamespace(uuid4=generated)),
        )
        for replacement in replacements:
            replacement.start()
            patches.append(replacement)
        handler = logging.FileHandler(output / 'request-events.jsonl', encoding='utf-8')
        handler.addFilter(_ContextInjectFilter())
        handler.setFormatter(_CronPilotJsonFormatter('%(message)s'))
        logger = logging.getLogger('cronpilot.request')
        old_handlers, old_level, old_propagate = logger.handlers, logger.level, logger.propagate
        logger.handlers, logger.level, logger.propagate = [handler], logging.INFO, False
        @app.after_request
        def observer(response):
            request.environ['b5b.observation'] = {
                'role': session.get('role'), 'body_id': request.form.get('id'),
                'task_states': {str(t.id): t.status for t in db.session.query(CronInfos).all()}}
            return response
        inner = app.wsgi_app
        def observe(environ, start_response):
            before, row = generated.call_count, {}
            def accept(status, headers, exc_info=None):
                row.update(status=int(status.split()[0]), response_id=next(
                    (v for k, v in headers if k.lower() == 'x-request-id'), None))
                return start_response(status, headers, exc_info)
            body = inner(environ, accept)
            if not row.get('response_id'):
                return body
            try:
                chunks = list(body)
            finally:
                if hasattr(body, 'close'):
                    body.close()
            state = environ.get(_STATE_KEY) or {}
            query = parse_qs(environ.get('QUERY_STRING', ''), keep_blank_values=True)
            row.update(environ.get('b5b.observation', {}))
            row.update(id=state.get('id'), method=environ['REQUEST_METHOD'], path=environ['PATH_INFO'],
                       endpoint=state.get('endpoint'), incoming_id=environ.get('HTTP_X_REQUEST_ID'),
                       navigation_ids=query.get('_cp_trace', []), query_id=query.get('id', [None])[0],
                       task_filter=query.get('task_name', [None])[0], generated=generated.call_count-before,
                       scheduler_calls=list(calls))
            payload = b''.join(chunks)
            try:
                data = json.loads(payload)
                row.update(errcode=data.get('errcode'), has_retry_token=bool((data.get('result') or {}).get('retry_token')))
            except (ValueError, UnicodeError, AttributeError):
                pass
            soup = BeautifulSoup(payload, 'html.parser')
            row.update(has_main=bool(soup.select_one('.cp-page-task-detail, .cp-page-dashboard')),
                       write_button=bool(soup.select_one('[onclick^="CpStatus"], [onclick^="cpToggle"], [onclick^="cpReschedule"]')))
            with (output / 'http.jsonl').open('a') as stream:
                stream.write(json.dumps(row) + '\n')
            return chunks
        app.wsgi_app = observe
        (output / 'fixture.json').write_text(json.dumps({'memory_only': True, 'scheduler_outbound_forbidden': True,
            'owned_port': port, 'task_ids': [Fixture.active_id] + Fixture.extra_ids,
            'boundary': 'synthetic scheduler application/register/remove; real services/DB/signature'})+'\n')
        print('B5B_FIXTURE_READY 127.0.0.1:%s' % port, flush=True)
        make_server('127.0.0.1', port, app).serve_forever()
    finally:
        if handler:
            logger.handlers, logger.level, logger.propagate = old_handlers, old_level, old_propagate
            handler.close()
        for replacement in reversed(patches):
            replacement.stop()
        Fixture.tearDownClass()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serve', action='store_true')
    parser.add_argument('--port', type=int, default=51002)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.serve:
        serve(args.output_dir, args.port)
    else:
        print(json.dumps(verify(args.output_dir), indent=2))
