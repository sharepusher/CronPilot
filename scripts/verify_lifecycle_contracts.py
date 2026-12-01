"""Explicit B4.4 real lifecycle controls; never run from unittest discovery."""
import json
import os
import signal
import sys
import time
import urllib.request
from pathlib import Path

from scripts import verify_acceptance as controller
from scripts.acceptance_resources import ResourceError

LOCAL_REQUIRED = tuple('process.' + name for name in (
    'config_exists', 'config_missing', 'config_concurrent', 'interrupt_ready', 'terminate_initializing',
    'startup_fail', 'restart_fail', 'ready_timeout', 'primary_cleanup_fail', 'concurrent_wrappers',
    'occupied_port', 'interrupt_initializing', 'terminate_ready', 'interrupt_restarting',
    'terminate_restarting', 'child_exit', 'preallocation_wrappers'))
CONTAINER_REQUIRED = tuple('container.' + transport + '.' + name
                           for transport in ('docker', 'compose')
                           for name in ('start_restart_keeper', 'preexisting_name', 'lost_response',
                                        'identity_and_cleanup_failure', 'startup_failure', 'ready_timeout')) + tuple(
    'container.%s-%s-%s' % (transport, phase, name)
    for transport in ('docker', 'compose') for phase in ('initializing', 'ready', 'restarting')
    for name in ('SIGINT', 'SIGTERM')) + ('container.compose.external_network',
                                       'container.external_default_project_sentinel',
                                       'container.compose.wrapper_preconditions_retained')


def validate_matrix(scenes, expected):
    names = [row['id'] for row in scenes]
    require(len(names) == len(set(names)) and set(names) == set(expected)
            and all(row['status'] == 'PASS' for row in scenes), 'lifecycle_required_matrix_incomplete')


def require(value, reason):
    if not value:
        raise AssertionError(reason)


def wait_child(owner, child, timeout=180):
    try:
        code = child.wait(timeout=timeout)
    except __import__('subprocess').TimeoutExpired:
        owner.stop(child)
        raise ResourceError('lifecycle_child_timeout') from None
    owner.stop(child)  # Reap/drain only the registered child, even after normal exit.
    return code


def wrapper_env():
    env = controller.environment()
    env['PATH'] = str(Path(sys.executable).parent) + os.pathsep + env.get('PATH', '')
    return env


def records(path):
    values = []
    if path.exists():
        for line in path.read_text().splitlines():
            try:
                values.append(json.loads(line))
            except ValueError:
                pass  # The observer may currently be appending its final line.
    return values


def local_extra(owner, output):
    source = owner.work
    ready = owner.root / 'sentinel-ready.json'
    code = '''import http.server,json,sys
from pathlib import Path
class Handler(http.server.BaseHTTPRequestHandler):
 def do_GET(self):
  self.send_response(200);self.end_headers();self.wfile.write(b'b44-owned-external-sentinel')
 def log_message(self,*args):pass
server=http.server.HTTPServer(('127.0.0.1',0),Handler)
Path(sys.argv[1]).write_text(json.dumps({'port':server.server_port}))
server.serve_forever()
'''
    sentinel = owner.spawn([sys.executable, '-u', '-c', code, str(ready)], controller.environment())
    deadline = time.monotonic() + 10
    while not ready.exists():
        require(sentinel.poll() is None and time.monotonic() < deadline, 'external_sentinel_start')
        time.sleep(.02)
    port = json.loads(ready.read_text())['port']
    def sentinel_alive():
        with urllib.request.urlopen('http://127.0.0.1:%s/' % port, timeout=2) as response:
            require(response.status == 200 and response.read() == b'b44-owned-external-sentinel', 'sentinel_response')
        require(sentinel.poll() is None, 'external_sentinel_stopped')
    sentinel_alive()
    scenes = []
    for script, options in (
        ('verify_all.sh', ['--local-only', '--with-compose']),
        ('verify_golden_path.sh', ['--local-only']),
        ('verify_docker_compose.sh', ['--local-only']),
    ):
        target = output / ('rejected-' + script)
        child = owner.spawn(['bash', str(source / 'scripts' / script), *options,
                             '--output-dir', str(target)], wrapper_env())
        require(wait_child(owner, child) == 2 and not target.exists(), 'wrapper_preallocation_rejection')
        sentinel_alive()
    scenes.append({'id': 'process.preallocation_wrappers', 'status': 'PASS', 'required': True,
                   'three_real_entries_exit': 2, 'outputs_not_created': True, 'external_sentinel_alive': True,
                   'boundary': 'real CLI rejection; zero allocator calls separately calibrated in unit controls'})
    # Reuse the actual entry wrappers concurrently, using only installed runtime read-only.
    selected = (('verify_golden_path.sh', []), ('verify_all.sh', ['--profile', 'golden']))
    children = []
    for index, (script, options) in enumerate(selected):
        target = output / ('concurrent-%s' % index)
        child = owner.spawn(['bash', str(source / 'scripts' / script), *options,
                             '--output-dir', str(target)], wrapper_env())
        children.append((child, target))
    results = []
    for child, target in children:
        require(wait_child(owner, child) == 0, 'concurrent_wrapper_exit')
        result = json.loads((target / 'result.json').read_text())
        require(result['status'] == 'PASS' and result['cleanup'] == 'PASS', 'concurrent_wrapper_result')
        results.append(result)
    roots = [row['ownership']['workspace'] for row in results]
    pids = [{child['pid'] for child in row['ownership']['children']} for row in results]
    require(roots[0] != roots[1] and not pids[0].intersection(pids[1]), 'concurrent_resources_overlap')
    require(all(not Path(path).exists() for path in roots), 'concurrent_workspace_leak')
    sentinel_alive()
    scenes.append({'id': 'process.concurrent_wrappers', 'required': True, 'status': 'PASS',
                   'distinct_workspaces': roots, 'external_sentinel_alive': True,
                   'boundary': 'all entry explicitly selects golden; does not certify default installation/full unit'})
    # Induce an actual bind failure ONLY in a disposable source copy; no port lookup/kill.
    entry = source / 'scripts/verify_acceptance.py'
    original = entry.read_bytes()
    old = "5860 if os.environ.get('CP_ACCEPTANCE_CONTAINER') else 0, application"
    require(original.decode().count(old) == 1, 'bind_fault_source_shape')
    try:
        entry.write_text(original.decode().replace(old, "5860 if os.environ.get('CP_ACCEPTANCE_CONTAINER') else %s, application" % port))
        target = output / 'occupied-port'
        child = owner.spawn(['bash', str(source / 'scripts/verify_golden_path.sh'), '--output-dir', str(target)], wrapper_env())
        require(wait_child(owner, child) == 2, 'occupied_port_exit')
        result = json.loads((target / 'result.json').read_text())
        log = '\n'.join(path.read_text() for path in (target / 'child-logs').glob('*.log'))
        require(result['status'] == 'ERROR' and result['cleanup'] == 'PASS'
                and 'Address already in use' in log, 'occupied_port_wrong_failure')
    finally:
        entry.write_bytes(original)
    sentinel_alive()
    scenes.append({'id': 'process.occupied_port', 'required': True, 'status': 'PASS',
                   'observed_status': 'ERROR', 'observed_exit': 2, 'external_sentinel_alive': True,
                   'boundary': 'real bind to a test-owned busy port; never binds or kills user port 5001'})
    # Existing observer delegates actual resources and cleanup, only injecting phase faults.
    observer = source / 'acceptance-observer.py'
    text = observer.read_text().replace("'root':str(self.root)})\n    if mode=='ready_timeout'",
                                       "'root':str(self.root),'index':len(self.children)})\n    if mode=='ready_timeout'")
    text = text.replace("if mode=='startup_fail':argv=", "if mode=='child_exit':argv=[sys.executable,'-c','raise SystemExit(17)']\n    if mode=='startup_fail':argv=")
    observer.write_text(text)
    for mode, number, phase in (('interrupt_initializing', signal.SIGINT, 'initializing'),
                                 ('terminate_ready', signal.SIGTERM, 'ready'),
                                 ('interrupt_restarting', signal.SIGINT, 'restarting'),
                                 ('terminate_restarting', signal.SIGTERM, 'restarting'),
                                 ('child_exit', None, 'exit')):
        target, journal = output / mode, owner.root / (mode + '.jsonl')
        child = owner.spawn([sys.executable, '-B', str(observer), mode, str(journal), str(target)], controller.environment())
        sent, deadline = False, time.monotonic() + 180
        while child.poll() is None:
            rows = records(journal)
            slots = [row for row in rows if 'child' in row]
            is_ready = slots and (Path(slots[-1]['root']) / 'ready.json').exists()
            phase_reached = (slots and (phase == 'initializing' or phase == 'ready' and is_ready
                                        or phase == 'restarting' and slots[-1].get('index', 0) >= 2))
            if number and not sent and phase_reached:
                child.send_signal(number)
                sent = True
            require(time.monotonic() < deadline, 'signal_phase_timeout:' + mode)
            time.sleep(.02)
        code = wait_child(owner, child)
        result = json.loads((target / 'result.json').read_text())
        require(result['cleanup'] == 'PASS', 'signal_cleanup:' + mode)
        if number:
            require(sent and code == 128 + number and result['primary_error'] == 'cancelled', 'signal_exit:' + mode)
        else:
            require(code == 2 and result['status'] == 'ERROR'
                    and any(row['exit_code'] == 17 for row in result['ownership']['children']), 'abnormal_child_exit')
        require(all(not Path(row['root']).exists() for row in records(journal) if 'root' in row), 'signal_workspace_leak')
        sentinel_alive()
        scenes.append({'id': 'process.' + mode, 'status': 'PASS', 'required': True,
                       'observed_exit': code, 'observed_cleanup': result['cleanup'], 'external_sentinel_alive': True})
    owner.stop(sentinel)
    return scenes


def verify(owner, output, runtime_image=None):
    from tests.test_acceptance_lifecycle import verify_real_lifecycle
    scenes = verify_real_lifecycle(owner, output)
    (output / 'lifecycle-scenes.json').write_text(json.dumps(scenes, indent=2))
    require(len(scenes) == 9 and all(row['status'] == 'PASS' for row in scenes), 'existing_process_matrix')
    scenes.extend(local_extra(owner, output))
    validate_matrix(scenes, LOCAL_REQUIRED)
    (output / 'lifecycle-scenes.json').write_text(json.dumps(scenes, indent=2))
    if runtime_image:
        from scripts.verify_lifecycle_container_contracts import verify as containers
        scenes.extend(containers(owner, output, runtime_image))
        validate_matrix(scenes, LOCAL_REQUIRED + CONTAINER_REQUIRED)
    else:
        scenes.append({'id': 'lifecycle.container_runtime', 'required': True, 'status': 'NOT_RUN',
                       'reason': 'explicit_existing_runtime_image_required_no_build_or_pull'})
    names = [row['id'] for row in scenes]
    require(len(names) == len(set(names)), 'lifecycle_duplicate_scene')
    (output / 'lifecycle-scenes.json').write_text(json.dumps(scenes, indent=2))
    return scenes
