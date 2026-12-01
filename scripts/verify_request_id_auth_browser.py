"""Memory-only B4b HTTP observer. Browser actions are performed separately by CUA."""
import argparse
import json
import logging
import sys
import time
import uuid
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def verify(output):
    rows = [json.loads(line) for line in (output / 'http.jsonl').read_text().splitlines()]
    logs = [json.loads(line) for line in (output / 'request-events.jsonl').read_text().splitlines()]
    def require(ok, reason):
        if not ok:
            fail(reason)
    for row in rows:
        require(row['id'] == row['response_id'], 'response_mismatch')
        if row['navigation_ids']:
            require(row['navigation_ids'] == [row['id']] and row['generated'] == 0, 'carrier_mismatch')
        if row['incoming_id']:
            require(row['incoming_id'] == row['id'], 'header_mismatch')
    chains = {}
    for row in rows:
        chains.setdefault(row['id'], []).append(row)
    for rid, chain in chains.items():
        expected = Counter((r['method'], r['endpoint'], r['status']) for r in chain)
        actual = Counter((r.get('method'), r.get('endpoint'), r.get('status_code')) for r in logs
                         if r.get('event') == 'request.completed' and r.get('request_id') == rid)
        require(actual == expected, 'file_log_mismatch')
    profiles = [r for r in rows if r['path'] == '/rbac/profile' and r['status'] == 302]
    require(profiles, 'protected_root_missing')
    chain = chains[profiles[0]['id']]
    require(sum(r['generated'] for r in chain) == 1, 'root_count_mismatch')
    require(sum(r['method'] == 'POST' and r['path'] == '/rbac/login' for r in chain) >= 2,
            'login_correction_missing')
    require(any(r['path'] == '/rbac/profile' and r.get('errcode') == 0 for r in chain), 'profile_save_missing')
    completions = [r for r in rows if r['path'] == '/rbac/login' and r['method'] == 'GET'
                   and r['completion'] == ['1']]
    require(len(completions) >= 2, 'logout_result_missing')
    for row in completions:
        primary = next((f for f in row['forms'] if f['path'] == '/rbac/login'), None)
        require(primary and primary['id'] != row['id'] and primary['navigation_ids'] == [primary['id']],
                'future_form_not_independent')
    refreshed = [r for r in rows if r['path'] == '/rbac/profile' and r['method'] == 'GET'
                 and r['completion'] == ['1']]
    require(refreshed, 'profile_result_missing')
    for row in refreshed:
        primary = next(f for f in row['forms'] if f['path'] == '/rbac/profile')
        require(primary['id'] != row['id'], 'profile_future_form_reused')
    require(any(r['path'] == '/rbac/password' and r['status'] == 200 for r in rows), 'force_reset_missing')
    require(any(r['path'] == '/cron_add' and r['status'] == 403 for r in rows), 'viewer_denial_missing')
    require(any(r['path'] == '/rbac/complete_profile' and r['method'] == 'POST' and r['status'] == 302
                for r in rows), 'completion_write_missing')
    require(rows[-1]['completed_profile'] is True, 'profile_effect_missing')
    return {'status': 'PASS', 'http_observations': len(rows), 'chains': len(chains),
            'scope': 'CUA login correction, profile reload, logout, forced gate and role denial; no browser credential change'}


def fail(reason):
    raise ValueError(reason)


def serve(output, port):
    from bs4 import BeautifulSoup
    from sqlalchemy import select
    from werkzeug.serving import make_server

    from app import db
    from app.logging_config import _ContextInjectFilter, _CronPilotJsonFormatter
    from app.request_tracking import _STATE_KEY
    from config import TestingConfig
    from datas.model.rbac_user import RbacUser
    from datas.model.user_group import UserGroup
    from tests.test_request_trace_forms import TestRequestTraceForms as Fixture

    if any(output.iterdir()):
        raise SystemExit('Refusing non-empty fixture output directory')
    with patch.object(TestingConfig, 'SQLALCHEMY_ENGINE_OPTIONS',
                      dict(TestingConfig.SQLALCHEMY_ENGINE_OPTIONS, pool_recycle=-1)):
        Fixture.setUpClass()
    app = Fixture.app
    app.config['TESTING'] = False  # Exercise the actual profile-completion gate.
    with app.app_context():
        for username, reset in (('auth-profile', 0), ('auth-reset', 1)):
            user = RbacUser(username=username, role='viewer', is_active=1, auth_version=1,
                            nickname='' if not reset else 'Reset fixture', email=username + '@example.invalid',
                            job_title='tech', must_reset_password=reset)
            user.set_password('auth-isolated-browser')
            db.session.add(user)
            db.session.flush()
            db.session.add(UserGroup(user_id=user.id, group_id=Fixture.group_id))
        db.session.commit()
    generated = Mock(wraps=uuid.uuid4)
    handler = logging.FileHandler(output / 'request-events.jsonl', encoding='utf-8')
    handler.addFilter(_ContextInjectFilter())
    handler.setFormatter(_CronPilotJsonFormatter('%(message)s'))
    logger = logging.getLogger('cronpilot.request')
    logger.handlers, logger.propagate = [handler], False
    logger.setLevel(logging.INFO)
    tracker = patch('app.request_tracking.uuid', SimpleNamespace(uuid4=generated))
    tracker.start()
    inner = app.wsgi_app

    def observe(environ, start_response):
        before, result = generated.call_count, {}
        def accept(status, headers, exc_info=None):
            result.update(status=int(status.split()[0]), response_id=next(
                (v for k, v in headers if k.lower() == 'x-request-id'), None),
                location=next((v for k, v in headers if k.lower() == 'location'), None))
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
        result.update(method=environ['REQUEST_METHOD'], path=environ['PATH_INFO'],
                      id=state.get('id'), endpoint=state.get('endpoint'), source=state.get('source'),
                      generated=generated.call_count - before, navigation_ids=query.get('_cp_trace', []),
                      completion=query.get('_cp_form_new', []), incoming_id=environ.get('HTTP_X_REQUEST_ID'))
        try:
            data = json.loads(payload)
            result.update(errcode=data.get('errcode'), url=data.get('url'))
        except (ValueError, UnicodeError):
            pass
        soup = BeautifulSoup(payload, 'html.parser')
        result['forms'] = [{'path': urlsplit(f.get('action', '')).path, 'id': f.get('data-cp-trace-id'),
                            'navigation_ids': parse_qs(urlsplit(f.get('action', '')).query).get('_cp_trace', [])}
                           for f in soup.select('form[data-cp-trace-id]')]
        with app.app_context():
            user = db.session.scalar(select(RbacUser).where(RbacUser.username == 'auth-profile'))
            result['completed_profile'] = bool(user.nickname)
        with (output / 'http.jsonl').open('a') as stream:
            stream.write(json.dumps(result) + '\n')
        return chunks

    app.wsgi_app = observe
    (output / 'fixture.json').write_text(json.dumps({'memory_only': True, 'testing': False,
                                                    'pool_recycle': -1, 'started_at': time.time()}) + '\n')
    print('AUTH_FIXTURE_READY 127.0.0.1:%s memory-only, actual profile gate' % port, flush=True)
    try:
        make_server('127.0.0.1', port, app).serve_forever()
    finally:
        tracker.stop()
        handler.close()
        Fixture.tearDownClass()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serve', action='store_true')
    parser.add_argument('--port', type=int, default=50998)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.serve:
        serve(args.output_dir, args.port)
    else:
        print(json.dumps(verify(args.output_dir), indent=2))
