"""B5a memory-only fixture and redacted HTTP evidence verifier; UI uses CUA."""
import argparse
import json
import logging
import sys
import uuid
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def require(value, reason):
    if not value:
        raise ValueError(reason)


def verify(output):
    rows = [json.loads(line) for line in (output / 'http.jsonl').read_text().splitlines()]
    logs = [json.loads(line) for line in (output / 'request-events.jsonl').read_text().splitlines()]
    checks = json.loads((output.parent / 'interaction-checks.json').read_text())
    require(checks['cancel_before'] == checks['cancel_after'], 'cancel_sent_post')
    posts = [r for r in rows if r['path'] == '/cron_run_now' and r.get('errcode') == 0]
    require(len(posts) == 3, 'missing_three_confirmed_actions')
    require(len({r['id'] for r in posts}) == 3, 'independent_actions_reused_id')
    page_ids = {r['id'] for r in rows if r['method'] == 'GET' and r['path'] in ('/cron_list', '/task_detail')}
    for index, post in enumerate(posts):
        rid = post['id']
        require(rid not in page_ids and post['incoming_id'] == rid and post['generated'] == 0,
                'action_root_or_header_mismatch')
        require('_cp_trace' not in parse_qs(urlsplit(post['url']).query), 'json_contract_changed')
        chain = [r for r in rows if r['id'] == rid]
        if index < 2:
            require(len(chain) == 1 and chain[0]['method'] == 'POST', 'list_unexpected_navigation')
        else:
            require(len(chain) == 2 and chain[1]['path'] == '/job_log_detail'
                    and chain[1]['navigation_ids'] == [rid] and chain[1]['generated'] == 0,
                    'detail_result_not_adopted')
            require(parse_qs(urlsplit(post['url']).query).get('id') == [chain[1]['resource_id']],
                    'detail_wrong_resource')
        expected = Counter((r['method'], r['endpoint'], r['status']) for r in chain)
        actual = Counter((r.get('method'), r.get('endpoint'), r.get('status_code')) for r in logs
                         if r.get('event') == 'request.completed' and r.get('request_id') == rid)
        require(expected == actual, 'file_completion_mismatch')
    for row in rows:
        require(row['id'] == row['response_id'], 'response_mismatch')
    require(any(r['role'] == 'viewer' and r['status'] == 200 and not r['has_run_button']
                and r['path'] == '/cron_list' for r in rows), 'viewer_visibility_missing')
    require(any(r['role'] == 'operator' and r['path'] == '/task_detail' and r['status'] == 403
                for r in rows), 'scope_denial_missing')
    executions = rows[-1]['execution_boundary_calls']
    require(len(executions) == 3 and all(e['execution_id'] != e['request_id'] for e in executions),
            'execution_identity_changed')
    require({e['request_id'] for e in executions} == {r['id'] for r in posts}, 'boundary_calls_mismatch')
    return {'status': 'PASS', 'http_observations': len(rows), 'confirmed_actions': 3,
            'list_result_gets': 0, 'detail_result_gets': 1,
            'scope': 'real CUA transport/auth/scope/HTTP file logs; synthetic cron_do boundary, no actual trigger HTTP'}


def serve(output, port):
    from bs4 import BeautifulSoup
    from flask import g, request, session
    from werkzeug.serving import make_server

    from app import db
    from app.logging_config import _ContextInjectFilter, _CronPilotJsonFormatter
    from app.request_tracking import _STATE_KEY
    from config import TestingConfig
    from datas.model.job_log import JobLog
    from tests.test_request_trace_run_now import TestRunNowTrace as Fixture

    require(not any(output.iterdir()), 'refuse_nonempty_fixture_directory')
    with patch.object(TestingConfig, 'SQLALCHEMY_ENGINE_OPTIONS',
                      dict(TestingConfig.SQLALCHEMY_ENGINE_OPTIONS, pool_recycle=-1)):
        Fixture.setUpClass()
    app = Fixture.app
    app.config['TESTING'] = False
    execution_calls = []
    def execution(cron_id, trigger_source='manual'):
        run_id = Fixture.execution_boundary(cron_id, trigger_source)
        row = db.session.get(JobLog, run_id)
        execution_calls.append({'run_id': run_id, 'task_id': cron_id, 'request_id': g.request_id,
                                'execution_id': row.trace_id, 'synthetic': True})
        return run_id
    generated = Mock(wraps=uuid.uuid4)
    patches = [patch('app.crons.cron_do', side_effect=execution),
               patch('app.request_tracking.uuid', SimpleNamespace(uuid4=generated))]
    for item in patches:
        item.start()
    handler = logging.FileHandler(output / 'request-events.jsonl', encoding='utf-8')
    handler.addFilter(_ContextInjectFilter())
    handler.setFormatter(_CronPilotJsonFormatter('%(message)s'))
    logger = logging.getLogger('cronpilot.request')
    logger.handlers, logger.propagate = [handler], False
    logger.setLevel(logging.INFO)

    @app.after_request
    def role_observation(response):
        request.environ['b5.fixture.role'] = session.get('role')
        return response

    inner = app.wsgi_app
    def observe(environ, start_response):
        before, result = generated.call_count, {}
        def accept(status, headers, exc_info=None):
            result.update(status=int(status.split()[0]), response_id=next(
                (v for k, v in headers if k.lower() == 'x-request-id'), None))
            return start_response(status, headers, exc_info)
        body = inner(environ, accept)
        if not result.get('response_id'):
            return body
        try:
            chunks = list(body)
        finally:
            if hasattr(body, 'close'):
                body.close()
        state = environ.get(_STATE_KEY) or {}
        query = parse_qs(environ.get('QUERY_STRING', ''))
        payload = b''.join(chunks)
        result.update(method=environ['REQUEST_METHOD'], path=environ['PATH_INFO'], id=state.get('id'),
                      endpoint=state.get('endpoint'), role=environ.get('b5.fixture.role'),
                      incoming_id=environ.get('HTTP_X_REQUEST_ID'), navigation_ids=query.get('_cp_trace', []),
                      generated=generated.call_count - before, resource_id=query.get('id', [None])[0],
                      execution_boundary_calls=list(execution_calls))
        try:
            data = json.loads(payload)
            result.update(errcode=data.get('errcode'), url=data.get('url'))
        except (ValueError, UnicodeError):
            pass
        result['has_run_button'] = bool(BeautifulSoup(payload, 'html.parser').select('[onclick^="cpRunNow("]'))
        with (output / 'http.jsonl').open('a') as stream:
            stream.write(json.dumps(result) + '\n')
        return chunks
    app.wsgi_app = observe
    (output / 'fixture.json').write_text(json.dumps({'memory_only': True, 'testing': False,
        'scheduler_and_outbound_forbidden': True, 'execution_boundary': 'synthetic HTTP 503 JobLog, no trigger HTTP',
        'task_id': Fixture.active_id, 'outside_task_id': Fixture.outside_id}) + '\n')
    print('B5A_FIXTURE_READY 127.0.0.1:%s; memory-only synthetic execution boundary' % port, flush=True)
    try:
        make_server('127.0.0.1', port, app).serve_forever()
    finally:
        for item in reversed(patches):
            item.stop()
        handler.close()
        Fixture.tearDownClass()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serve', action='store_true')
    parser.add_argument('--port', type=int, default=51001)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.serve:
        serve(args.output_dir, args.port)
    else:
        print(json.dumps(verify(args.output_dir), indent=2))
