#!/usr/bin/env python3
"""B3 isolated browser fixture / evidence verifier. UI is driven through CUA.

No browser-control library is used. --serve creates only a memory database and
an inert scheduler seam. Verification consumes redacted HTTP and file-log data.
"""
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


def serve(output, port, batch='b3'):
    from flask import g, jsonify, render_template_string, request
    from sqlalchemy import func, select
    from werkzeug.serving import make_server

    from app import db
    from app.logging_config import _ContextInjectFilter, _CronPilotJsonFormatter
    from app.rbac.decorators import require_login
    from app.request_tracking import _STATE_KEY
    from app.security.csrf import ensure_csrf_token
    from config import TestingConfig
    from datas.model.cron_infos import CronInfos
    from datas.model.rbac_user import RbacUser
    from datas.model.resource_group import ResourceGroup
    from tests.test_request_trace_forms import TestRequestTraceForms

    if any(output.iterdir()):
        raise SystemExit('Refusing non-empty fixture output directory')
    # A recycled SQLite :memory: connection loses the complete fixture schema.
    # Disable only fixture recycling; preserve the application's other options.
    options = dict(TestingConfig.SQLALCHEMY_ENGINE_OPTIONS, pool_recycle=-1)
    fixture = TestRequestTraceForms
    if batch == 'b4a':
        from tests.test_request_trace_b4a import TestTraceB4a
        fixture = TestTraceB4a
    with patch.object(TestingConfig, 'SQLALCHEMY_ENGINE_OPTIONS', options):
        fixture.setUpClass()
    app = fixture.app
    if batch == 'b4a':
        with app.app_context():
            disabled = RbacUser(username='b4-disabled', role='viewer', is_active=0, auth_version=1,
                                nickname='Disabled fixture', email='disabled@example.invalid', job_title='tech')
            disabled.set_password('b4-unused-disabled')
            db.session.add(disabled)
            db.session.commit()
        (output / 'fixture-resources.json').write_text(json.dumps({
            'task_id': fixture.edit_id, 'group_id': fixture.group_id, 'target_user_id': fixture.ids['viewer'],
        }) + '\n')
    # Exercise a real checkout past the production recycle interval. With a
    # mistakenly inherited pool_recycle this loses the in-memory schema.
    with app.app_context():
        initial = db.session.scalar(select(func.count()).select_from(RbacUser))
        db.session.remove()
        with patch('sqlalchemy.pool.base.time.time', return_value=time.time() + 3601):
            retained = db.session.scalar(select(func.count()).select_from(RbacUser))
        if initial != retained:
            raise RuntimeError('memory_fixture_lifetime_check_failed')
    (output / 'fixture-preflight.json').write_text(json.dumps({
        'memory_only': True, 'pool_recycle': -1, 'simulated_checkout_seconds': 3601,
        'users_retained': retained == initial, 'production_options_unchanged':
        TestingConfig.SQLALCHEMY_ENGINE_OPTIONS.get('pool_recycle') != -1,
    }) + '\n')
    handler = logging.FileHandler(output / 'request-events.jsonl', encoding='utf-8')
    handler.addFilter(_ContextInjectFilter())
    handler.setFormatter(_CronPilotJsonFormatter('%(message)s'))
    for name in ('cronpilot.request', 'app.services.cron_service'):
        logger = logging.getLogger(name)
        logger.handlers = [handler]
        logger.setLevel(logging.INFO)
        logger.propagate = False
    generated = Mock(wraps=uuid.uuid4)
    patches = [patch('app.request_tracking.uuid', SimpleNamespace(uuid4=generated)),
               patch('app.services.cron_service.register_cron_job'),
               patch('app.services.url_security._resolve_host_ips', return_value=['93.184.216.34'])]
    for item in patches:
        item.start()

    @app.get('/__b3__/lifecycle')
    @require_login
    def lifecycle():
        # Test-only page: distinct forms, held request, synthetic pageshow branch.
        return render_template_string('''<!doctype html><meta charset="utf-8"><h1>B3 isolated lifecycle test</h1>
<form id="a" method="post" action="/cron_add" data-cp-trace-id="{{ a }}"></form>
<form id="b" method="post" action="/cron_add" data-cp-trace-id="{{ b }}"></form>
<button id="run" type="button">Test recovery branch</button><output id="result">Ready</output>
<script src="/static/js/request-trace.js"></script><script>
document.getElementById('run').onclick=function(){
 var a=document.getElementById('a'),b=document.getElementById('b');
 var oldA=a.getAttribute('data-cp-trace-id'),oldB=b.getAttribute('data-cp-trace-id');
 var held=CpTrace.capture(a);
 window.dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}));
 var deferred=a.getAttribute('data-cp-trace-id')===oldA;
 held.finish();
 var newA=a.getAttribute('data-cp-trace-id'),newB=b.getAttribute('data-cp-trace-id');
 var ok=deferred&&held.ctx.id===oldA&&newA!==oldA&&newB!==oldB&&newA!==newB&&
 new URL(a.action).searchParams.get('_cp_trace')===newA&&new URL(b.action).searchParams.get('_cp_trace')===newB;
 document.getElementById('result').textContent=ok?'PASS: independent forms, deferred rotation, immutable snapshot':'FAIL';
 fetch('/__b3__/result',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({pass:ok,synthetic:true})});
};</script>''', a=str(uuid.uuid4()), b=str(uuid.uuid4()))

    @app.post('/__b3__/result')
    @require_login
    def result():
        payload = request.get_json()
        (output / 'lifecycle.json').write_text(json.dumps({'pass': payload.get('pass') is True,
                                                        'synthetic': True}) + '\n')
        return jsonify(ok=True)

    @app.get('/__b3__/native')
    @require_login
    def native():
        return render_template_string('''<!doctype html><meta charset="utf-8"><h1>B3 native form.submit transport</h1>
<form id="native" method="post" action="/cron_add?_cp_trace={{ rid }}">
{% for k,v in fields.items() %}<input type="hidden" name="{{ k }}" value="{{ v }}">{% endfor %}
</form><button type="button" id="send" onclick="document.getElementById('native').submit()">Native submit</button>''',
                                      rid=g.request_id,
                                      fields={'task_name': 'b3-native-browser', 'task_keyword': 'native transport',
                                              'ds_ms': '2', 'minute': '*/5', 'group_id': TestRequestTraceForms.group_id,
                                              'req_url': 'https://example.com/never-executed', 'csrf_token': ensure_csrf_token()})

    inner = app.wsgi_app

    def observe(environ, start_response):
        count = generated.call_count
        observed = {}
        def accept(status, headers, exc_info=None):
            observed['status'] = int(status.split(' ', 1)[0])
            observed['response_id'] = next((v for k, v in headers if k.lower() == 'x-request-id'), None)
            return start_response(status, headers, exc_info)
        body = inner(environ, accept)
        path = environ.get('PATH_INFO')
        paths = {'/cron_add', '/cron_list', '/api/tags/suggest', '/__b3__/native'}
        if batch == 'b4a':
            paths.update({'/cron_edit', '/cron_retire', '/rbac/users/add', '/rbac/users/edit',
                          '/rbac/users', '/rbac/groups/add', '/rbac/groups/edit', '/rbac/groups'})
        if path not in paths:
            return body
        try:
            chunks = list(body)
        finally:
            if hasattr(body, 'close'):
                body.close()
        payload = b''.join(chunks)
        state = environ.get(_STATE_KEY) or {}
        row = dict(observed, path=path, method=environ['REQUEST_METHOD'],
                   incoming_id=environ.get('HTTP_X_REQUEST_ID'),
                   navigation_ids=parse_qs(environ.get('QUERY_STRING', '')).get('_cp_trace', []),
                   generated=generated.call_count - count, id=state.get('id'), source=state.get('source'))
        try:
            data = json.loads(payload)
            if isinstance(data, dict):
                row['errcode'] = data.get('errcode')
                row['url'] = data.get('url')
                if isinstance(data.get('data'), dict):
                    row['outcome'] = data['data'].get('outcome')
                    row['confirm_reactivation'] = data['data'].get('confirm_reactivation') is True
        except (ValueError, UnicodeError):
            pass
        with app.app_context():
            row['tasks'] = db.session.scalar(select(func.count()).select_from(CronInfos))
            if batch == 'b4a':
                row['facts'] = {
                    'tasks': [{'id': t.id, 'description': t.task_keyword, 'status': t.status}
                              for t in db.session.scalars(select(CronInfos))],
                    'groups': [{'id': group.id, 'name': group.name, 'description': group.description}
                               for group in db.session.scalars(select(ResourceGroup))],
                    'users': [{'id': user.id, 'username': user.username, 'nickname': user.nickname,
                               'has_email': bool(user.email), 'role': user.role, 'active': user.is_active,
                               'auth_version': user.auth_version} for user in db.session.scalars(select(RbacUser))],
                }
        with (output / 'http.jsonl').open('a') as stream:
            stream.write(json.dumps(row) + '\n')
        return chunks

    app.wsgi_app = observe
    print('%s_FIXTURE_READY 127.0.0.1:%s memory-only; CUA real-role verification' % (batch.upper(), port), flush=True)
    try:
        make_server('127.0.0.1', port, app).serve_forever()
    finally:
        for item in reversed(patches):
            item.stop()
        handler.close()
        fixture.tearDownClass()


def verify(output, scenario):
    rows = [json.loads(line) for line in (output / 'http.jsonl').read_text().splitlines()]
    logs = [json.loads(line) for line in (output / 'request-events.jsonl').read_text().splitlines()]
    if scenario in ('chain', 'all'):
        # Select a real successful AJAX chain by its explicit Header, not endpoint count.
        posts = [r for r in rows if r['method'] == 'POST' and r.get('errcode') == 0 and r['incoming_id']]
        if not posts:
            raise ValueError('missing_successful_ajax_write')
        post = posts[-1]
        rid = post['id']
        chain = [r for r in rows if r['id'] == rid]
        needed = {('GET', '/cron_add'), ('GET', '/api/tags/suggest'), ('POST', '/cron_add'), ('GET', '/cron_list')}
        if not needed.issubset({(r['method'], r['path']) for r in chain}):
            raise ValueError('missing_chain_leg')
        if sum(r['generated'] for r in chain) != 1 or any(r['response_id'] != rid for r in chain):
            raise ValueError('root_or_response_mismatch')
        root = chain[0]
        if (root['path'], root['method'], root['generated'], root['incoming_id'], root['navigation_ids']) != (
                '/cron_add', 'GET', 1, None, []):
            raise ValueError('root_owner_mismatch')
        for row in chain[1:]:
            if row['generated'] != 0:
                raise ValueError('downstream_generation')
            if row['method'] == 'POST' and (row['incoming_id'] != rid or row['navigation_ids'] != [rid]):
                raise ValueError('downstream_carrier_mismatch')
            if row['path'] == '/api/tags/suggest' and row['incoming_id'] != rid:
                raise ValueError('downstream_carrier_mismatch')
        if not any(r.get('errcode') not in (None, 0) for r in chain):
            raise ValueError('missing_validation_failure')
        if post['navigation_ids'] != [rid] or parse_qs(urlsplit(post['url']).query).get('_cp_trace') != [rid]:
            raise ValueError('post_url_carrier_mismatch')
        completed = [r for r in logs if r.get('event') == 'request.completed' and r.get('request_id') == rid]
        endpoints = {'/cron_add': 'main.cron_add', '/cron_list': 'main.cron_list',
                     '/api/tags/suggest': 'main.tag_suggest'}
        expected = Counter((r['method'], endpoints[r['path']], r['status']) for r in chain)
        actual = Counter((r.get('method'), r.get('endpoint'), r.get('status_code')) for r in completed)
        if actual != expected or not any(r.get('event') == 'cron.created' and r.get('request_id') == rid for r in logs):
            raise ValueError('file_log_or_service_chain_mismatch')
        if post['tasks'] <= next(r['tasks'] for r in chain if r['method'] == 'GET' and r['path'] == '/cron_add'):
            raise ValueError('task_not_written')
    if scenario in ('negative', 'all'):
        if not json.loads((output / 'lifecycle.json').read_text()).get('pass'):
            raise ValueError('lifecycle_not_passed')
        native = [r for r in rows if r['method'] == 'POST' and r.get('errcode') == 0 and not r['incoming_id']]
        if not native or native[-1]['generated'] != 0 or native[-1]['navigation_ids'] != [native[-1]['id']]:
            raise ValueError('native_transport_not_adopted')
    print(json.dumps({'status': 'PASS', 'scenario': scenario, 'http_observations': len(rows),
                      'scope': 'isolated real browser transport and service/file-log evidence; synthetic lifecycle branch'}, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--serve', action='store_true')
    parser.add_argument('--scenario', choices=('chain', 'negative', 'all'), default='all')
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--port', type=int, default=50994)
    parser.add_argument('--batch', choices=('b3', 'b4a'), default='b3')
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.serve:
        serve(args.output_dir, args.port, args.batch)
    elif args.batch == 'b4a':
        from verify_request_id_b4a_evidence import verify as verify_b4a
        print(json.dumps(verify_b4a(args.output_dir), indent=2))
    else:
        verify(args.output_dir, args.scenario)


if __name__ == '__main__':
    main()
