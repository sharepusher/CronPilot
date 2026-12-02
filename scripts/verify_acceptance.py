#!/usr/bin/env python3
"""Owned acceptance profiles. Existing application, source and services are never adopted."""
import argparse
import configparser
import json
import os
import secrets
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTAINER_READY_TIMEOUT_SECONDS = 90
sys.path.insert(0, str(ROOT))
from scripts.acceptance_resources import OwnedContainer, OwnedImage, OwnedWorkspace, ResourceError, safe_output


class AcceptanceCancelled(BaseException):
    """Control flow that must not be translated into an HTTP/OSError result."""


def environment():
    # Drop inherited app/backend/venv/python/proxy configuration. Never inherit credentials.
    env = {k: os.environ[k] for k in ('PATH', 'SYSTEMROOT', 'LANG', 'LC_ALL', 'TMPDIR') if k in os.environ}
    if sys.platform == 'darwin':
        # Old-SDK Python otherwise reports 10.16 and rejects valid macOS 11+ wheels.
        env['SYSTEM_VERSION_COMPAT'] = '0'
    env.update(PYTHONDONTWRITEBYTECODE='1', PYTHONUNBUFFERED='1', SECRET_KEY=secrets.token_hex(32),
               FLASK_CONFIG='development', CRONPILOT_SCHEDULER_ENABLED='false')
    return env


def configure(owner, container=False):
    owner.verify()
    work = owner.work
    data = work / 'datas'
    (data / 'logs').mkdir(parents=True, exist_ok=True)
    cp = configparser.ConfigParser()
    cp.read(work / 'conf.local.sqlite.example')
    for name, value in {'cron_db_url': 'sqlite:///' + (('/owned/source/datas/cron.sqlite') if container else str(data / 'cron.sqlite')),
                        'cron_job_log_db_url': 'sqlite:///' + (('/owned/source/datas/job_log.sqlite') if container else str(data / 'job_log.sqlite')),
                        'login_pwd': secrets.token_urlsafe(24), 'api_access_token': secrets.token_urlsafe(32)}.items():
        cp.set('default', name, value)
    with (work / 'conf.ini').open('x') as f:
        cp.write(f)
    (work / 'conf.ini').chmod(0o600)
    owner.secrets.extend([cp.get('default', 'login_pwd'), cp.get('default', 'api_access_token')])
    return cp.get('default', 'login_pwd'), cp.get('default', 'api_access_token')


def worker():
    """Delegated owned child; check config/identity BEFORE importing config/app/engines."""
    import stat
    source = Path(__file__).resolve().parents[1]
    workspace = source.parent
    nonce = os.environ.get('CP_ACCEPTANCE_NONCE')
    marker = workspace / '.acceptance-owner'
    if (not nonce or workspace.is_symlink() or marker.is_symlink() or not marker.is_file()
            or marker.stat().st_nlink != 1 or marker.read_text() != nonce):
        raise ResourceError('worker_owner_invalid')
    cp = configparser.ConfigParser()
    cp.read(source / 'conf.ini')
    from sqlalchemy.engine import Engine, make_url
    connect = Engine.connect
    allowed = {str(source / 'datas' / name) for name in ('cron.sqlite', 'job_log.sqlite')}
    for key in ('cron_db_url', 'cron_job_log_db_url'):
        url = make_url(cp.get('default', key))
        if url.drivername != 'sqlite' or url.query or url.database not in allowed:
            raise ResourceError('worker_db_not_owned')
    for path in [workspace, source, source / 'datas', source / 'conf.ini']:
        if path.is_symlink():
            raise ResourceError('worker_link')
    def only_owned(engine, *args, **kwargs):
        url = engine.url
        if url.drivername != 'sqlite' or url.query or url.database not in allowed:
            raise ResourceError('engine_not_owned')
        p = Path(url.database)
        if p.exists() and (p.is_symlink() or not stat.S_ISREG(p.stat().st_mode) or p.stat().st_nlink != 1):
            raise ResourceError('engine_file_not_owned')
        return connect(engine, *args, **kwargs)
    Engine.connect = only_owned
    from scripts.ensure_business_tables import main as migrate
    if migrate() != 0:
        raise ResourceError('migration_failed')
    # Migration used the actual factory with scheduler disabled. Serve a separate
    # fresh process invocation on each restart, using real scheduler initialization.
    import app as project
    application = project.create_app('development')
    from datas.model.cron_infos import CronInfos
    from datas.model.rbac_user import RbacUser
    from datas.model.resource_group import ResourceGroup
    with application.app_context():
        count = CronInfos.query.count()
        if count != 0:
            raise ResourceError('fresh_cron_count')
        sentinel = ResourceGroup.query.filter_by(name='acceptance-owned-sentinel').first()
        prior = sentinel is not None
        if sentinel is None:
            project.db.session.add(ResourceGroup(name='acceptance-owned-sentinel'))
        for role in ('admin', 'operator', 'viewer'):
            user = RbacUser.query.filter_by(username='acceptance-' + role).first()
            if user is None:
                user = RbacUser(username='acceptance-' + role, role=role, is_active=1, auth_version=1,
                                nickname='Acceptance ' + role, email=role + '@example.invalid', job_title='tech')
                user.set_password(cp.get('default', 'login_pwd'))
                project.db.session.add(user)
        if os.environ.get('CP_ACCEPTANCE_DISABLED_TOKEN'):
            disabled = RbacUser.query.filter_by(username='acceptance-disabled').first()
            if disabled is None:
                disabled = RbacUser(username='acceptance-disabled', role='viewer', is_active=0, auth_version=1,
                                    nickname='Disabled fixture', email='disabled@example.invalid', job_title='tech',
                                    api_token=os.environ['CP_ACCEPTANCE_DISABLED_TOKEN'])
                disabled.set_password(cp.get('default', 'login_pwd'))
                project.db.session.add(disabled)
        project.db.session.commit()
    if os.environ.get('CP_ACCEPTANCE_CALIBRATION') == '1':
        from flask import make_response, request
        @application.after_request
        def controlled_mutation(response):
            mode = request.headers.get('X-Acceptance-Mutation')
            if not mode:
                return response
            if request.path == '/rbac/login' and request.method == 'POST':
                if mode == 'login200':
                    return make_response('<form id="login-form">login</form>', 200)
                if mode in ('login302', 'cross_origin'):
                    response.status_code = 302
                    response.headers['Location'] = '/rbac/login' if mode == 'login302' else 'http://127.0.0.1:9/forbidden'
            if request.path == '/cron_list':
                if mode == 'protected403':
                    response.status_code = 403
                elif mode == 'missing_main':
                    response.set_data(response.get_data(as_text=True).replace('<main ', '<section ').replace('</main>', '</section>'))
                elif mode == 'wrong_user':
                    response.set_data(response.get_data(as_text=True).replace('cp-topbar-username">acceptance-operator', 'cp-topbar-username">other'))
            if request.path == '/rbac/profile':
                if mode == 'wrong_role':
                    response.set_data(response.get_data(as_text=True).replace('<dd>operator</dd>', '<dd>viewer</dd>'))
                elif mode == 'expired_session':
                    response.status_code = 302
                    response.headers['Location'] = '/rbac/login'
            if request.path == '/rbac/users' and mode == 'denial401':
                response.status_code = 401
            if request.path.startswith('/api/'):
                if mode == 'api_business':
                    response.set_data('{"errcode":1,"data":{}}')
                elif mode == 'api_shape' and request.path == '/api/cron/query':
                    response.set_data('{"errcode":0,"data":{"items":"wrong"}}')
                elif mode == 'api_media':
                    response.content_type = 'text/html'
            return response
    from werkzeug.serving import make_server
    server = make_server('0.0.0.0' if os.environ.get('CP_ACCEPTANCE_CONTAINER') else '127.0.0.1',
                         5860 if os.environ.get('CP_ACCEPTANCE_CONTAINER') else 0, application, threaded=False)
    ready = {'base': 'http://127.0.0.1:%s' % server.server_port, 'pid': os.getpid(),
             'nonce': nonce, 'cron_count': count, 'sentinel_preexisting': prior, 'scheduler': 'disabled_by_approved_contract'}
    target = workspace / 'ready.json'
    tmp = workspace / 'ready.tmp'
    tmp.write_text(json.dumps(ready))
    tmp.replace(target)
    server.serve_forever()


def start(owner, env):
    ready = owner.root / 'ready.json'
    ready.unlink(missing_ok=True)
    child = owner.spawn([sys.executable, '-B', 'scripts/verify_acceptance.py', '--worker'], env)
    deadline = time.monotonic() + 50
    while not ready.exists():
        if child.poll() is not None:
            raise ResourceError('owned_server_start_failed:' + ((owner.root / 'worker-error.json').read_text() if (owner.root / 'worker-error.json').exists() else 'no_diagnostic'))
        if time.monotonic() > deadline:
            raise ResourceError('owned_server_ready_timeout')
        time.sleep(.1)
    value = json.loads(ready.read_text())
    if value['nonce'] != owner.nonce or value['pid'] != child.pid:
        raise ResourceError('ready_identity')
    return child, value


def local(owner, result, profile, output):
    from scripts.acceptance_http import run_live
    password, token = configure(owner)
    env = environment()
    env['CP_ACCEPTANCE_NONCE'] = owner.nonce
    if profile == 'live-contract':
        env['CP_ACCEPTANCE_CALIBRATION'] = '1'
        env['CP_ACCEPTANCE_DISABLED_TOKEN'] = secrets.token_urlsafe(32)
    restarts = 0 if profile == 'live-contract' else 2
    for index in range(restarts + 1):
        child, ready = start(owner, env)
        result['scenes'].append({'id': 'local.start.%s' % index, 'status': 'PASS', 'required': True,
                                 'fresh_cron_count': ready['cron_count'], 'sentinel_preexisting': ready['sentinel_preexisting']})
        if ready['sentinel_preexisting'] != (index > 0):
            raise AssertionError('restart_persistence')
        for role, username in (('admin', 'admin'), ('admin', 'acceptance-admin'), ('operator', 'acceptance-operator'), ('viewer', 'acceptance-viewer')):
            live = run_live(ready['base'], username, password, role, token, 'all', owned=True)
            for scene in live['scenes']:
                scene['id'] = '%s.%s.%s' % (index, username, scene['id'])
            result['scenes'].extend(live['scenes'])
        if profile == 'live-contract':
            result['live_target'] = ready['base']
            calibrate_live(ready['base'], password, token, result)
            api_denials(ready['base'], env['CP_ACCEPTANCE_DISABLED_TOKEN'], result)
            browser_contract(ready['base'], password, output, result)
        owner.stop(child)
    result['boundary'] = 'private source/config/file SQLite; real migration/factory/HTTP; scheduler disabled; initial start + %s restarts; no outbound job' % restarts


def installation(owner, result, wheelhouse):
    record = {'id': 'installation.owned_environment', 'required': True, 'status': 'NOT_RUN'}
    result['scenes'].append(record)
    if not wheelhouse:
        record['reason'] = 'offline_wheelhouse_required'
        return
    wheelhouse = Path(wheelhouse)
    if wheelhouse.is_symlink() or not wheelhouse.is_dir() or not list(wheelhouse.glob('*.whl')):
        raise ResourceError('offline_wheelhouse_invalid')
    owner.verify()
    env = environment()
    env.update(CRONPILOT_OFFLINE='1', PIP_NO_INDEX='1', PIP_DISABLE_PIP_VERSION_CHECK='1')
    tag = '.venv-py%s%s' % sys.version_info[:2]
    venv = owner.work / tag
    commands = [[sys.executable, '-m', 'venv', '--copies', str(venv)],
                [str(venv / 'bin/python'), '-m', 'pip', 'install', '--no-index', '--no-cache-dir',
                 '--find-links', str(wheelhouse.resolve()), '-r', 'requirements-core.txt'],
                ['bash', 'scripts/bootstrap_venv.sh'],
                ['bash', 'scripts/cronpilot.sh', 'python'],
                [str(venv / 'bin/python'), '-m', 'flask', '--app', 'manage:app', 'db', '--help']]
    for number, command in enumerate(commands):
        child = owner.spawn(command, env)
        try:
            code = child.wait(timeout=180)
        except subprocess.TimeoutExpired:
            owner.stop(child)
            raise ResourceError('installation_timeout') from None
        if code:
            record.update(status='ERROR', reason='offline_installation_step_%s' % number)
            return
        # venv's known lib64 -> lib alias is entirely inside this allocation;
        # remove only that link so recursive ownership never permits arbitrary links.
        lib64 = venv / 'lib64'
        if number == 0 and lib64.is_symlink() and lib64.resolve() == venv / 'lib':
            lib64.unlink()
    record.update(status='PASS', commands=len(commands), boundary='new owned venv; offline only; shared runtime not modified')


def unit_gate(owner, result, output):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    child = owner.spawn([sys.executable, '-B', str(ROOT / 'scripts/run_test_gates.py'),
                          '--gates', 'unit', '--output-dir', str(output / 'unit')], env, cwd=ROOT)
    try:
        code = child.wait(timeout=600)
    except subprocess.TimeoutExpired:
        owner.stop(child)
        raise ResourceError('unit_gate_timeout') from None
    result['scenes'].append({'id': 'unit.existing_runner', 'required': True,
                             'status': 'PASS' if code == 0 else 'ERROR',
                             'boundary': 'existing unit gate; skipped optional scenes remain skipped in linked report'})


def calibrate_live(base, password, token, result):
    from unittest.mock import patch

    from scripts import acceptance_http as http
    controls = {'login200': 'login_final_path', 'login302': 'redirect_path',
                'cross_origin': 'redirect_origin', 'protected403': 'http_status',
                'missing_main': 'page_identity', 'wrong_user': 'subject_identity',
                'wrong_role': 'profile_subject_role', 'expired_session': 'redirect_path',
                'denial401': 'http_status', 'api_business': 'api_business_code',
                'api_shape': 'api_query_items', 'api_media': 'api_media'}
    factory = http.new_session
    for mutation, reason in controls.items():
        def mutated():
            session = factory()
            session.headers['X-Acceptance-Mutation'] = mutation
            return session
        username, role = ('acceptance-viewer', 'viewer') if mutation == 'denial401' else ('acceptance-operator', 'operator')
        with patch.object(http, 'new_session', mutated):
            observed = http.run_live(base, username, password, role, token, 'all', owned=True)
        detected = any(s.get('reason') == reason for s in observed['scenes'])
        result['scenes'].append({'id': 'calibration.' + mutation, 'required': True,
                                 'status': 'PASS' if detected and observed['status'] == 'FAIL' else 'FAIL',
                                 'expected_reason': reason, 'mutation_result': observed['status'],
                                 'boundary': 'real owned socket with fixture-only response mutation'})


def api_denials(base, disabled_token, result):
    from scripts import acceptance_http as http
    for name, token, message in (('missing', None, 'access_token错误或缺失'),
                                 ('invalid', 'acceptance-unknown-token', 'access_token错误或缺失'),
                                 ('disabled', disabled_token, '用户已停用')):
        record = {'id': 'api.denial.' + name, 'required': True, 'status': 'NOT_RUN',
                  'expected_status': 401, 'auth': 'owned_config_and_user_token'}
        result['scenes'].append(record)
        try:
            with http.new_session() as session:
                if token:
                    session.headers['Authorization'] = 'Bearer ' + token
                response = http.request(session, base, '/api/test')
                data = http.api_contract(response, expected_code=1, status=401)
                http.require(data.get('errmsg') == message, 'api_denial_reason')
                record.update(status='PASS', actual_status=response.status_code)
        except http.ContractError as error:
            record.update(status='FAIL', reason=str(error))
        except Exception as error:
            record.update(status='ERROR', reason=type(error).__name__)


def browser_contract(base, password, output, result):
    record = {'id': 'browser.roles', 'required': True, 'status': 'NOT_RUN'}
    result['scenes'].append(record)
    try:
        from playwright.sync_api import sync_playwright
        executable = Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
        with sync_playwright() as runtime:
            browser = runtime.chromium.launch(headless=True, **({'executable_path': str(executable)} if executable.exists() else {}))
            try:
                for username, role, status in (('admin', 'admin', 403), ('acceptance-admin', 'admin', 200),
                                                ('acceptance-operator', 'operator', 200), ('acceptance-viewer', 'viewer', 403)):
                    context = browser.new_context(viewport={'width': 1440, 'height': 1000})
                    try:
                        page = context.new_page()
                        page.goto(base + '/rbac/login')
                        page.locator('[name=username]').fill(username)
                        page.locator('[name=password]').fill(password)
                        page.locator('#login-form button[type=submit]').click()
                        page.wait_for_url('**/cron_list*')
                        assert page.locator('.cp-topbar-username').inner_text() == username
                        page.screenshot(path=str(output / ('browser-' + username + '-home.png')))
                        response = page.goto(base + '/cron_add')
                        assert response.status == status
                        assert page.locator('h1').inner_text() == ('新建定时任务' if status == 200 else '无权访问')
                        page.screenshot(path=str(output / ('browser-' + username + '-boundary.png')))
                        users = page.goto(base + '/rbac/users')
                        assert users.status == (200 if role == 'admin' else 403)
                    finally:
                        context.close()
            finally:
                browser.close()
        record.update(status='PASS', roles=4, screenshots=8)
    except ImportError:
        record['reason'] = 'browser_dependency_missing'
    except Exception as error:
        record.update(status='FAIL' if isinstance(error, AssertionError) else 'ERROR', reason=type(error).__name__)


def container_scenes(owner, container, result, password, token, keep):
    from scripts.acceptance_http import run_live
    env = {'CP_ACCEPTANCE_NONCE': owner.nonce, 'SECRET_KEY': secrets.token_hex(32),
           'FLASK_CONFIG': 'development', 'CRONPILOT_SCHEDULER_ENABLED': 'false',
           'PYTHONDONTWRITEBYTECODE': '1'}
    container.create(env)
    for index in range(2):
        if index:
            (owner.root / 'ready.json').unlink(missing_ok=True)
            container.restart()
        deadline = time.monotonic() + CONTAINER_READY_TIMEOUT_SECONDS
        while not (owner.root / 'ready.json').exists():
            info = container.verify()
            if not info['State']['Running'] or time.monotonic() > deadline:
                logs = container._call('logs', container.container_id)
                category = next((word for word in ('Permission denied', 'No such file', 'ModuleNotFoundError', 'Operation not permitted', 'ImportError') if word in logs), 'unknown')
                raise ResourceError('container_ready_failed:' + category + ':' + ((owner.root / 'worker-error.json').read_text() if (owner.root / 'worker-error.json').exists() else 'no_worker_diagnostic'))
            time.sleep(.3)
        ready = json.loads((owner.root / 'ready.json').read_text())
        if ready['nonce'] != owner.nonce or ready['cron_count'] != 0 or ready['sentinel_preexisting'] != bool(index):
            raise AssertionError('container_fresh_or_persistence')
        info = container.verify()
        bindings = info['NetworkSettings']['Ports']['5860/tcp']
        if len(bindings) != 1 or bindings[0]['HostIp'] != '127.0.0.1':
            raise ResourceError('container_published_port')
        base = 'http://127.0.0.1:' + bindings[0]['HostPort']
        result['scenes'].append({'id': 'container.restart.%s' % index, 'required': True, 'status': 'PASS',
                                 'sentinel_preexisting': ready['sentinel_preexisting']})
        live = run_live(base, 'acceptance-operator', password, 'operator', token, 'all', owned=True)
        for scene in live['scenes']:
            scene['id'] = 'container.%s.%s' % (index, scene['id'])
        result['scenes'].extend(live['scenes'])
        if keep:
            result['retained_url'] = base
    result['container_identity'] = {'daemon': container.daemon, 'id': container.container_id,
                                     'image': container.image_id, 'name': container.name}


def select(args):
    if args.profile and args.entry != 'all':
        raise ResourceError('profile_entry_conflict')
    if args.runtime_image and not (args.profile in ('image', 'compose', 'lifecycle') or args.entry in ('image', 'compose')):
        raise ResourceError('runtime_image_scope_required')
    if args.entry == 'golden':
        if any((args.local_only, args.docker_only, args.codex, args.with_compose, args.docker_fresh, args.rebuild, args.keep_running)):
            raise ResourceError('entry_option_conflict')
        return ['golden']
    if args.entry in ('compose', 'image'):
        if any((args.local_only, args.docker_only, args.codex, args.with_compose, args.keep_conf)):
            raise ResourceError('entry_option_conflict')
        return [args.entry]
    if args.local_only and any((args.docker_only, args.codex, args.with_compose, args.docker_fresh, args.rebuild)):
        raise ResourceError('local_only_conflict')
    if args.codex and any((args.docker_only, args.with_compose, args.docker_fresh)):
        raise ResourceError('codex_conflict')
    if args.keep_conf or args.keep_running:
        raise ResourceError('aggregate_retention_forbidden')
    if args.profile:
        if any((args.local_only, args.docker_only, args.codex, args.with_compose, args.docker_fresh)):
            raise ResourceError('profile_option_conflict')
        return [args.profile]
    if args.codex:
        return ['local']
    selected = [] if args.docker_only else ['local']
    if not args.local_only:
        selected.append('image')
    if args.with_compose or args.docker_fresh:
        selected.append('compose')
    return selected


def cleanup_phase(owner, container, image, result, output, keep_conf=False, keep_running=False):
    previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT, signal.SIGTERM})
    try:
        _cleanup_phase(owner, container, image, result, output, keep_conf, keep_running)
    finally:
        # Deliver a pending cancellation only after resources have been closed,
        # while retaining a structured result even during final cleanup.
        try:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        except AcceptanceCancelled as error:
            result.update(status='ERROR', primary_error=result.get('primary_error') or 'cancelled',
                          exit_code=128 + error.args[0])


def _cleanup_phase(owner, container, image, result, output, keep_conf=False, keep_running=False):
    output.mkdir(parents=True, exist_ok=True)
    container_cleanup_error = None
    if container is not None:
        result['container_identity'] = {'id': container.container_id, 'image': container.image_id,
                                        'daemon': container.daemon, 'name': container.name}
        try:
            container.export_logs(output)
        except BaseException as error:
            result.update(status='ERROR', container_log_error=type(error).__name__)
            if result['exit_code'] not in (130, 143):
                result['exit_code'] = 2
        try:
            container.close(retain=keep_running)
            result['container_events'] = container.events
        except BaseException as error:
            container_cleanup_error = type(error).__name__
            result.update(status='ERROR', cleanup_error=container_cleanup_error)
            if result['exit_code'] not in (130, 143):
                result['exit_code'] = 2
        finally:
            result['container_events'] = container.events
    if image is not None:
        try:
            if keep_running and container_cleanup_error is None and container is not None:
                image.events.append('retained_with_container')
            else:
                image.close()
            result['image_events'] = image.events
        except BaseException as error:
            container_cleanup_error = 'image_cleanup:' + type(error).__name__
            result.update(status='ERROR', cleanup_error=container_cleanup_error)
            if result['exit_code'] not in (130, 143):
                result['exit_code'] = 2
    if owner is not None:
        try:
            owner.close(retain=keep_conf or keep_running or bool(container_cleanup_error), evidence=output)
            result['cleanup'] = 'ERROR' if container_cleanup_error else 'RETAINED' if keep_conf or keep_running else 'PASS'
            if keep_conf or keep_running or container_cleanup_error:
                result['retained_workspace'] = str(owner.root)
        except BaseException as error:
            result['cleanup'] = 'ERROR'
            result['cleanup_error'] = str(error) if isinstance(error, ResourceError) else type(error).__name__
            result['status'] = 'ERROR'
            if result['exit_code'] not in (130, 143):
                result['exit_code'] = 2
            result['retained_workspace'] = str(owner.root)
            try:
                owner.export_logs(output)
            except Exception:
                result['log_export_error'] = 'owned_logs_unavailable'
        result['resource_events'] = owner.events
        result['ownership'] = {'workspace': str(owner.root), 'inode': list(owner.identity),
                               'children': [{'pid': r['child'].pid, 'exit_code': r['child'].poll()}
                                            for r in owner.children if r['child'] is not None]}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv == ['--worker']:
        try:
            worker()
        except Exception as error:
            Path(__file__).resolve().parents[2].joinpath('worker-error.json').write_text(json.dumps({'type': type(error).__name__, 'frames': [(Path(f.filename).name, f.lineno, f.name) for f in __import__('traceback').extract_tb(error.__traceback__)]}))
            raise
        return 0
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--entry', choices=('all', 'golden', 'image', 'compose'), default='all')
    parser.add_argument('--profile', choices=('local', 'golden', 'live-contract', 'image', 'compose', 'lifecycle'))
    parser.add_argument('--wheelhouse', type=Path, help='Explicit offline wheel directory for private installation verification')
    parser.add_argument('--runtime-image', help='Explicit existing immutable runtime for lifecycle calibration; does not validate root Dockerfile')
    for option in ('local-only', 'docker-only', 'codex', 'with-compose', 'docker-fresh', 'rebuild', 'keep-conf', 'keep-running'):
        parser.add_argument('--' + option, action='store_true')
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args(argv)
    try:
        selected = select(args)
        if args.output_dir:
            output = safe_output(args.output_dir, ROOT)
        else:
            import tempfile
            output = Path(tempfile.mkdtemp(prefix='cronpilot-acceptance-result-'))
    except ResourceError as error:
        print('ERROR:', str(error), file=sys.stderr)
        return 2
    result = {'status': 'NOT_RUN', 'selected': selected, 'scenes': [], 'cleanup': 'NOT_RUN',
              'primary_error': None, 'cleanup_error': None, 'exit_code': 2}
    owner = None
    container = None
    image = None
    old_handlers = {}
    def cancel(number, frame):
        raise AcceptanceCancelled(number)
    try:
        for number in (signal.SIGINT, signal.SIGTERM):
            old_handlers[number] = signal.signal(number, cancel)
        owner = OwnedWorkspace()
        (output / 'ownership-location.json').write_text(json.dumps({
            'root': str(owner.root), 'inode': list(owner.identity),
            'note': 'Original allocation location only; never authorize adoption from marker or name',
        }, indent=2))
        owner.snapshot(ROOT)
        result['source'] = owner.metadata
        result['python'] = sys.version.split()[0]
        (output / 'source-manifest.json').write_text(json.dumps(owner.manifest, indent=2))
        original_manifest = owner.manifest
        for phase_index, profile in enumerate(selected):
            if phase_index:
                owner.verify_source()
                cleanup_phase(owner, container, image, result, output / ('phase-%s' % (phase_index - 1)))
                result.setdefault('phases', []).append({'profile': selected[phase_index - 1],
                                                        'ownership': result['ownership'], 'cleanup': result['cleanup']})
                if result['cleanup'] == 'ERROR':
                    raise ResourceError('previous_phase_cleanup_failed')
                if result['exit_code'] in (130, 143):
                    raise AcceptanceCancelled(result['exit_code'] - 128)
                owner, container, image = None, None, None
                owner = OwnedWorkspace()
                owner.snapshot(ROOT)
                if owner.manifest != original_manifest:
                    raise ResourceError('source_changed_between_profiles')
                (output / ('phase-%s-source.json' % phase_index)).write_text(json.dumps(owner.manifest, indent=2))
            scene_start = len(result['scenes'])
            if profile in ('golden', 'local', 'live-contract'):
                local(owner, result, profile, output)
                if profile == 'local':
                    installation(owner, result, args.wheelhouse)
                    unit_gate(owner, result, output)
            elif profile in ('image', 'compose'):
                runtime = args.runtime_image
                if not runtime:
                    image = OwnedImage(owner)
                    runtime = image.build(network=args.rebuild)
                    result['scenes'].append({'id': profile + '.image_build', 'required': True, 'status': 'PASS',
                                             'image_id': runtime, 'network_explicit': args.rebuild})
                password, token = configure(owner, container=True)
                container = OwnedContainer(owner, runtime, compose=profile == 'compose')
                container_scenes(owner, container, result, password, token, args.keep_running)
                root_contract = {'id': profile + '.root_dockerfile_installation', 'required': True,
                                 'status': 'NOT_RUN', 'reason': 'runtime_image_is_not_current_root_build' if args.runtime_image else 'production_not_completed'}
                result['scenes'].append(root_contract)
                if not args.runtime_image:
                    from scripts.verify_acceptance_production import verify as verify_production
                    worker_output = output / ('worker-' + profile)
                    worker_output.mkdir()
                    container.export_logs(worker_output)
                    container.close()
                    container = OwnedContainer(owner, runtime, compose=profile == 'compose')
                    production_env = {'CP_ACCEPTANCE_PRODUCTION': owner.nonce, 'SECRET_KEY': secrets.token_hex(32),
                                      'FLASK_CONFIG': 'production', 'CRONPILOT_SCHEDULER_ENABLED': 'false',
                                      'PYTHONDONTWRITEBYTECODE': '1'}
                    container.create(production_env, production=True)
                    production_scenes, production_url = verify_production(container, password, token)
                    result['scenes'].extend(production_scenes)
                    statuses = {row['status'] for row in production_scenes if row['required']}
                    root_contract['status'] = 'ERROR' if 'ERROR' in statuses else 'PASS' if statuses == {'PASS'} else 'FAIL'
                    root_contract.pop('reason', None)
                    if args.keep_running:
                        result['retained_url'] = production_url
            elif profile == 'lifecycle':
                from scripts.verify_lifecycle_contracts import verify
                result['scenes'].extend(verify(owner, output, args.runtime_image))
            if len(selected) > 1:
                for scene in result['scenes'][scene_start:]:
                    scene['id'] = profile + '::' + scene['id']
        owner.verify_source()
        statuses = [s['status'] for s in result['scenes'] if s['required']]
        result['status'] = ('ERROR' if 'ERROR' in statuses else 'FAIL' if 'FAIL' in statuses
                            else 'NOT_RUN' if not statuses or any(s != 'PASS' for s in statuses) else 'PASS')
        result['exit_code'] = 0 if result['status'] == 'PASS' else 1 if result['status'] == 'FAIL' else 2
    except (AcceptanceCancelled, InterruptedError) as error:
        result.update(status='ERROR', primary_error='cancelled', exit_code=128 + error.args[0])
    except BaseException as error:
        result.update(status='FAIL' if isinstance(error, AssertionError) else 'ERROR',
                      primary_error=str(error) if isinstance(error, ResourceError) else type(error).__name__,
                      exit_code=1 if isinstance(error, AssertionError) else 2)
    finally:
        if 'lifecycle' in selected:
            partial = []
            for name in ('lifecycle-scenes.json', 'container-scenes.json'):
                if (output / name).exists():
                    partial.extend(json.loads((output / name).read_text()))
            if partial and not result['scenes']:
                result['scenes'] = partial
        cleanup_phase(owner, container, image, result, output, args.keep_conf, args.keep_running)
        for number, handler in old_handlers.items():
            signal.signal(number, handler)
        (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps({'status': result['status'], 'exit_code': result['exit_code'], 'output': str(output),
                      'primary_error': result['primary_error'], 'cleanup': result['cleanup']}))
    return result['exit_code']


if __name__ == '__main__':
    raise SystemExit(main())
