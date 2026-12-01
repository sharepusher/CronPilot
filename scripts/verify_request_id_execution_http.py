#!/usr/bin/env python3
"""Owned B7 HTTP/proxy/async proof; explicit loopback URL-validation seam, no SSRF claim."""
import argparse
import hashlib
import http.client
import io
import json
import logging
import queue
import re
import sys
import threading
import uuid
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def validate_chain(record, *, check_header=True):
    """Cause-specific oracle, also exercised by its mutation calibration."""
    require(record['manual_status'] == 200 and record['manual_errcode'] == 0, 'manual_failed')
    require(record['trigger_status'] == 'success', 'trigger_failed')
    require(record['progress_status'] == 200 and record['progress_errcode'] == 0, 'progress_failed')
    require(record['progress_delta'] == 1, 'progress_not_persisted_once')
    require(record['execution_id'] != record['root'], 'execution_id_conflated')
    require(record['business_preserved'], 'business_changed')
    if check_header:
        require(record['root'] == record['manual_id'] == record['proxy_id']
                == record['partner_id'] == record['progress_id'],
                'header_chain_broken')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    require(not output.exists() or not any(output.iterdir()), 'output_not_empty')
    output.mkdir(parents=True, exist_ok=True)
    (output / 'ownership.json').write_text(json.dumps({
        'bind': '127.0.0.1 ephemeral ports', 'database': 'sqlite:///:memory:',
        'resources': ['CronPilot factory HTTP', 'partner HTTP', 'forward proxy', 'async worker'],
        'boundary': 'URL resolver replaced only for owned loopback transport; production SSRF unchanged',
        'cleanup': 'shutdown and join only servers/threads allocated by this process',
    }, indent=2))
    import requests
    from werkzeug.serving import make_server

    import app as project
    from app.logging_config import _ContextInjectFilter, _CronPilotJsonFormatter
    from app.services.url_security import make_pinned_session
    from config import TestingConfig
    from datas.model.cron_infos import CronInfos
    from datas.model.job_log import JobLog
    from datas.model.job_log_items import JobLogItems
    from datas.model.rbac_user import RbacUser
    from datas.model.resource_group import ResourceGroup
    from datas.model.user_group import UserGroup
    from scripts.test_preflight import inspect_environment
    from tests.test_request_trace_forms import TestRequestTraceForms as Fixture

    before = inspect_environment(ROOT)
    raw_request = requests.sessions.Session.request
    allowed_ports = set()
    servers, started_servers, threads = [], [], []
    initial_threads = set(threading.enumerate())
    work = queue.Queue()
    done = queue.Queue()
    release = threading.Event()
    state = {'mode': 'keep', 'proxy_id': None, 'partner_id': None}
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.addFilter(_ContextInjectFilter())
    handler.setFormatter(_CronPilotJsonFormatter('%(message)s'))
    attached = []
    fixture_started = False
    results = {'status': 'ERROR', 'production_partners': 'NOT_RUN', 'cases': []}
    try:
        with patch.object(TestingConfig, 'SQLALCHEMY_ENGINE_OPTIONS', {'pool_recycle': -1}):
            Fixture.setUpClass()
        fixture_started = True
        app, db = Fixture.app, project.db
        previous_scheduler_app = getattr(project.scheduler, 'app', None)
        project.scheduler.app = app
        app.config['CRON_CONFIG'] = dict(app.config['CRON_CONFIG'], api_key='B7-fixture-signing-key')
        for logger in (app.logger, logging.getLogger('cronpilot.request')):
            attached.append((logger, logger.level))
            logger.setLevel(logging.INFO)
            logger.addHandler(handler)
        operator_token, viewer_token, outside_token = [uuid.uuid4().hex for _ in range(3)]
        with app.app_context():
            require(str(db.engine.url) == 'sqlite:///:memory:', 'non_memory_database')
            for role, token in (('operator', operator_token), ('viewer', viewer_token)):
                db.session.get(RbacUser, Fixture.user_ids[role]).api_token = token
            group = ResourceGroup(name='B7-outside')
            db.session.add(group)
            db.session.flush()
            outsider = RbacUser(username='b7-outside', role='operator', is_active=1, auth_version=1,
                                api_token=outside_token, email='b7-outside@example.invalid')
            outsider.set_password(uuid.uuid4().hex)
            db.session.add(outsider)
            db.session.flush()
            db.session.add(UserGroup(user_id=outsider.id, group_id=group.id))
            db.session.commit()

        def owned_request(session, method, url, **kwargs):
            parsed = urlsplit(url)
            require(parsed.scheme == 'http' and parsed.hostname == '127.0.0.1'
                    and parsed.port in allowed_ports, 'unowned_outbound_refused')
            return raw_request(session, method, url, **kwargs)

        class SilentHandler(BaseHTTPRequestHandler):
            def log_message(self, *_args):
                pass

        class Partner(SilentHandler):
            def do_GET(self):
                self.trigger(False)

            def do_POST(self):
                self.trigger(True)

            def trigger(self, post):
                if post:
                    body = json.loads(self.rfile.read(int(self.headers.get('Content-Length', '0'))))
                else:
                    body = {key: values[-1] for key, values in parse_qs(urlsplit(self.path).query).items()}
                correlation = self.headers.get('X-Request-Id')
                state['partner_id'] = correlation
                state['partner_execution'] = body['cronpilot_trace_id']
                state['business_preserved'] = body.get('business') == 'keep'
                from app.common.functions import get_cronpilot_sign
                state['signature_preserved'] = body['cronpilot_sign'] == get_cronpilot_sign(
                    {'business': 'keep', 'cronpilot_trace_id': body['cronpilot_trace_id']},
                    'B7-fixture-signing-key')
                work.put((correlation, body['cronpilot_trace_id']))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"accepted":true}')

        partner = ThreadingHTTPServer(('127.0.0.1', 0), Partner)
        servers.append(partner)
        partner_port = partner.server_port
        allowed_ports.add(partner_port)

        class Proxy(SilentHandler):
            def do_GET(self):
                self.forward()

            def do_POST(self):
                self.forward()

            def forward(self):
                parsed = urlsplit(self.path)
                require(parsed.hostname == '127.0.0.1' and parsed.port == partner_port, 'proxy_target_refused')
                headers = {k: v for k, v in self.headers.items() if k.lower() not in ('connection', 'proxy-connection')}
                state['proxy_id'] = self.headers.get('X-Request-Id')
                if state['mode'] in ('drop', 'replace'):
                    headers = {k: v for k, v in headers.items() if k.lower() != 'x-request-id'}
                if state['mode'] == 'replace':
                    headers['X-Request-Id'] = str(uuid.uuid4())
                body = self.rfile.read(int(self.headers.get('Content-Length', '0')))
                connection = http.client.HTTPConnection('127.0.0.1', partner_port, timeout=5)
                try:
                    connection.request(self.command, parsed.path + ('?' + parsed.query if parsed.query else ''),
                                       body=body, headers=headers)
                    response = connection.getresponse()
                    data = response.read()
                    self.send_response(response.status)
                    self.end_headers()
                    self.wfile.write(data)
                finally:
                    connection.close()

        proxy = ThreadingHTTPServer(('127.0.0.1', 0), Proxy)
        servers.append(proxy)
        allowed_ports.add(proxy.server_port)
        cronpilot = make_server('127.0.0.1', 0, app, threaded=True)
        servers.append(cronpilot)
        allowed_ports.add(cronpilot.server_port)
        base = 'http://127.0.0.1:' + str(cronpilot.server_port)
        (output / 'resources.json').write_text(json.dumps({'owned_ports': sorted(allowed_ports)}, indent=2))

        def session():
            value = requests.Session()
            value.trust_env = False
            return value

        def progress(correlation, execution, token=operator_token):
            headers = {'Authorization': 'Bearer ' + token} if token else {}
            if correlation:
                headers['X-Request-Id'] = correlation
            with session() as client:
                return client.post(base + '/api/cron/add_log', headers=headers,
                                   data={'cronpilot_trace_id': execution, 'content': 'B7-owned-progress'}, timeout=5)

        def worker():
            while True:
                item = work.get()
                if item is None:
                    return
                try:
                    require(release.wait(10), 'async_release_timeout')
                    done.put(progress(*item))
                except Exception as exc:
                    done.put(exc)

        def pinned(ip, hostname, scheme):
            value = make_pinned_session(ip, hostname, scheme)
            value.trust_env = False
            value.proxies = {'http': 'http://127.0.0.1:' + str(proxy.server_port)}
            return value

        with ExitStack() as stack:
            stack.enter_context(patch('requests.sessions.Session.request', owned_request))
            stack.enter_context(patch('app.common.functions.configs', return_value={'is_single': '1'}))
            # Existing API guard reads its global-token setting here, then resolves real user tokens.
            import configs as configuration
            original_config = configuration.configs

            def config(key=None):
                return 'B7-fixture-requires-auth' if key == 'api_access_token' else original_config(key)

            stack.enter_context(patch.object(configuration, 'configs', side_effect=config))
            stack.enter_context(patch('app.crons.validate_and_resolve_url', return_value=(True, '', '127.0.0.1')))
            stack.enter_context(patch('app.crons.make_pinned_session', side_effect=pinned))
            stack.enter_context(patch('app.crons.wechat_info_err'))
            for server in servers:
                thread = threading.Thread(target=server.serve_forever, daemon=True)
                threads.append(thread)
                thread.start()
                started_servers.append(server)
            thread = threading.Thread(target=worker, daemon=True)
            threads.append(thread)
            thread.start()
            with session() as client:
                login = client.get(base + '/rbac/login', timeout=5)
                csrf = re.search(r'name="csrf_token"[^>]*value="([^"]+)"', login.text).group(1)
                logged_in = client.post(base + '/rbac/login', data={
                    'username': 'b3-operator', 'password': 'b3-isolated-browser', 'csrf_token': csrf,
                }, timeout=5, allow_redirects=False)
                require(logged_in.status_code == 302, 'login_failed')
                from bs4 import BeautifulSoup
                home = client.get(base + '/cron_list', timeout=5)
                require(home.status_code == 200, 'home_failed')
                csrf = BeautifulSoup(home.text, 'html.parser').select_one('meta[name="csrf-token"]')['content']
                for method, mode in (('GET', 'keep'), ('POST', 'keep'), ('GET', 'drop'), ('POST', 'replace')):
                    state['mode'] = mode
                    release.clear()
                    root = str(uuid.uuid4())
                    with app.app_context():
                        task = db.session.get(CronInfos, Fixture.edit_id)
                        task.status, task.req_method = 1, method
                        task.req_url = 'http://127.0.0.1:' + str(partner_port) + '/trigger?business=keep'
                        task.req_body = '{"business":"keep"}'
                        db.session.commit()
                        before_count = db.session.query(JobLogItems).count()
                    manual = client.post(base + '/cron_run_now', headers={'X-Request-Id': root},
                                         data={'id': Fixture.edit_id, 'csrf_token': csrf}, timeout=10)
                    require(manual.status_code == 200 and manual.json().get('errcode') == 0,
                            'manual_http_business_failed')
                    release.set()  # Real async progress after original manual HTTP has completed.
                    progress_response = done.get(timeout=10)
                    if isinstance(progress_response, Exception):
                        raise progress_response
                    with app.app_context():
                        row = db.session.query(JobLog).order_by(JobLog.id.desc()).first()
                        execution, status = row.trace_id, row.status
                        delta = db.session.query(JobLogItems).count() - before_count
                    record = {'method': method, 'proxy_mode': mode, 'root': root,
                              'proxy_id': state['proxy_id'], 'partner_id': state['partner_id'],
                              'progress_id': progress_response.headers.get('X-Request-Id'),
                              'execution_id': execution, 'manual_status': manual.status_code,
                              'manual_id': manual.headers.get('X-Request-Id'),
                              'manual_errcode': manual.json().get('errcode'), 'trigger_status': status,
                              'progress_status': progress_response.status_code, 'progress_errcode': progress_response.json()['errcode'],
                              'progress_delta': delta, 'business_preserved': state['business_preserved']
                              and state['signature_preserved'] and state['partner_execution'] == execution}
                    if mode == 'keep':
                        validate_chain(record)
                    else:
                        try:
                            validate_chain(record)
                        except AssertionError as exc:
                            require(str(exc) == 'header_chain_broken', 'wrong_negative_reason')
                        else:
                            raise AssertionError('broken_header_accepted')
                        validate_chain(record, check_header=False)  # Disabled check must admit this mutant.
                    results['cases'].append(record)
                # Oracle calibration: unrelated business failure cannot stand in for header detection.
                damaged = dict(results['cases'][0], trigger_status='fail')
                try:
                    validate_chain(damaged)
                except AssertionError as exc:
                    require(str(exc) == 'trigger_failed', 'unrelated_error_misclassified')
                else:
                    raise AssertionError('business_failure_accepted')
                negatives = []
                for role, token, expected_status, expected_message in (
                    ('unauthenticated', None, 401, 'access_token错误或缺失'),
                    ('viewer', viewer_token, 403, '权限不足'),
                    ('outside', outside_token, 200, '任务不存在'),
                ):
                    with app.app_context():
                        count = db.session.query(JobLogItems).count()
                    denied = progress(str(uuid.uuid4()), execution, token)
                    require(denied.status_code == expected_status and denied.json()['errmsg'] == expected_message,
                            'wrong_auth_rejection_' + role)
                    with app.app_context():
                        require(db.session.query(JobLogItems).count() == count, 'unauthorized_progress_written')
                    negatives.append({'role': role, 'status': expected_status, 'zero_write': True})
                results['auth_negatives'] = negatives
                invalid = progress('invalid-request-id', execution)
                require(invalid.status_code == 200 and invalid.json()['errcode'] == 0, 'invalid_id_business_changed')
                invalid_id = invalid.headers.get('X-Request-Id')
                require(invalid_id != 'invalid-request-id' and uuid.UUID(invalid_id).int != 0,
                        'invalid_id_not_replaced')
                results['invalid_header_new_fragment'] = 'PASS'
            require(len({r['root'] for r in results['cases']}) == 4, 'independent_root_reused')
            records = [json.loads(line) for line in stream.getvalue().splitlines()]
            for case in results['cases'][:2]:
                sending = [r for r in records if r.get('event') == 'cron.http_sending'
                           and r.get('request_id') == case['root']]
                require(len(sending) == 1 and sending[0].get('trace_id') == case['root']
                        and sending[0].get('execution_trace_id') == case['execution_id'], 'execution_log_unlinked')
                for endpoint in ('main.cron_run_now', 'api.cron_add_log'):
                    completed = [r for r in records if r.get('event') == 'request.completed'
                                 and r.get('endpoint') == endpoint and r.get('request_id') == case['root']]
                    require(len(completed) == 1 and completed[0].get('execution_trace_id') is None,
                            'http_log_scope_not_restored')
            results['execution_and_http_logs'] = 'PASS'
            results.update(boundary='real HTTP/proxy/async/auth; loopback URL validation replaced',
                           header_mutants_detected=2, disabled_check_calibration='PASS', unrelated_error_calibration='PASS')
        after = inspect_environment(ROOT)
        require(before['source_sha256'] == after['source_sha256'], 'source_changed_during_run')
        results['source_sha256'] = before['source_sha256']
        results['status'] = 'PASS'
        return 0
    finally:
        release.set()
        work.put(None)
        for server in reversed(servers):
            # shutdown blocks without a serve_forever thread; call only started servers.
            if server in started_servers:
                server.shutdown()
            server.server_close()
        for thread in threads:
            thread.join(timeout=6)
        for logger, level in attached:
            logger.removeHandler(handler)
            logger.setLevel(level)
        if fixture_started:
            project.scheduler.app = previous_scheduler_app
            Fixture.tearDownClass()
        results['cleanup'] = {'owned_threads_stopped': all(not thread.is_alive() for thread in threads)
                                                        and not (set(threading.enumerate()) - initial_threads),
                              'owned_servers_closed': all(server.socket.fileno() == -1 for server in servers)}
        if not all(results['cleanup'].values()):
            results['status'] = 'ERROR'
        # No Authorization/sign/body retained: only sanitized structured correlation fields.
        events = []
        for line in stream.getvalue().splitlines():
            record = json.loads(line)
            events.append({key: record.get(key) for key in (
                'event', 'request_id', 'trace_id', 'execution_trace_id', 'status', 'endpoint')})
        (output / 'events.json').write_text(json.dumps(events, indent=2))
        (output / 'result.json').write_text(json.dumps(results, indent=2))
        inventory = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in output.iterdir() if p.is_file()}
        (output / 'sha256.json').write_text(json.dumps(inventory, indent=2))
        print(json.dumps({'status': results['status'], 'cases': len(results['cases']),
                          'production_partners': results['production_partners'], 'cleanup': results['cleanup']}))
        require(all(results['cleanup'].values()), 'owned_cleanup_failed')


if __name__ == '__main__':
    sys.exit(main())
