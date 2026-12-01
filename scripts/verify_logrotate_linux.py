#!/usr/bin/env python3
"""Owned Linux Gunicorn/gevent + real logrotate integration, never a production runner.

Requires a curated disposable source copy with .logrotate-verification-owned marker.
No manage import, database connection, scheduler start, developer logs or external HTTP.
"""
import argparse
import concurrent.futures
import hashlib
import json
import logging
import os
import platform
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import uuid
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def application():
    """Minimal HTTP fixture exercising actual setup/access/context implementations."""
    from flask import Flask, jsonify

    from app.logging_config import _ctx_execution_trace_id, setup_logging
    from app.request_tracking import register_request_tracking

    app = Flask('owned-logrotate-http')
    setup_logging(app, str(ROOT))
    register_request_tracking(app)

    @app.get('/probe/<tag>')
    def probe(tag):
        execution = str(uuid.uuid5(uuid.NAMESPACE_URL, tag))
        token = _ctx_execution_trace_id.set(execution)
        try:
            logging.getLogger('rotation.probe').info('probe-info|%s|%s', tag, '中文' * 2048)
            try:
                raise ValueError('owned-fixture-traceback')
            except ValueError:
                logging.getLogger('rotation.probe').exception('probe-error|%s', tag)
        finally:
            _ctx_execution_trace_id.reset(token)
        return jsonify(pid=os.getpid(), tag=tag)

    return app


def require(value, reason):
    if not value:
        raise AssertionError(reason)


def reconcile(logs, expected):
    """Independent expected multiset: catch loss, duplication, corruption and ID drift."""
    seen = {name: Counter() for name in ('info', 'error', 'access')}
    paths = {name: set() for name in seen}
    for name in seen:
        for path in sorted(logs.glob(name + '.log*')):
            for line in path.read_text().splitlines():
                row = json.loads(line)
                if name == 'access':
                    tag = row['path'][len('/probe/'):]
                    require(row['status'] == 200, 'access_status')
                else:
                    prefix = 'probe-' + name + '|'
                    message = row.get('message', '')
                    if not message.startswith(prefix):
                        continue
                    tag = message[len(prefix):].split('|')[0]
                    require(row['request_id'] == str(uuid.uuid5(uuid.NAMESPACE_DNS, tag)), 'request_context_changed')
                    require(row['execution_trace_id'] == str(uuid.uuid5(uuid.NAMESPACE_URL, tag)), 'execution_context_changed')
                    if name == 'error':
                        require('owned-fixture-traceback' in row.get('exc_info', ''), 'exception_lost')
                seen[name][tag] += 1
                paths[name].add(path.name)
    target = Counter(expected)
    for name, values in seen.items():
        require(values == target, 'record_multiset_mismatch:' + name)
    return {'records': {name: sum(values.values()) for name, values in seen.items()},
            'files': {name: sorted(values) for name, values in paths.items()},
            'missing': 0, 'duplicate': 0, 'invalid_json': 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--preload', action='store_true')
    parser.add_argument('--mutant', choices=('no-watch', 'no-access'), help='oracle calibration only; must fail')
    args = parser.parse_args()
    require(platform.system() == 'Linux', 'linux_required')
    require((ROOT / '.logrotate-verification-owned').read_text().strip() == 'CURATED_NO_DEVELOPER_DATABASE', 'owned_copy_required')
    require(not list((ROOT / 'datas').rglob('*.sqlite')), 'database_file_in_source')
    output = args.output_dir.resolve()
    require(not output.exists() or not any(output.iterdir()), 'output_not_empty')
    output.mkdir(parents=True, exist_ok=True)
    result = {'status': 'ERROR', 'production': 'NOT_RUN', 'preload': args.preload, 'mutant': args.mutant}
    logs = ROOT / 'datas/logs'
    require(not logs.exists(), 'log_directory_must_be_new')
    logs.mkdir(parents=True)
    process = None
    expected, workers = [], set()
    try:
        with tempfile.TemporaryDirectory(prefix='owned-logrotate-') as directory:
            temp = Path(directory)
            config = temp / 'gunicorn.py'
            config.write_text(
                'from sqlalchemy.engine import Engine\n'
                'def deny_connect(*a, **k): raise RuntimeError("logrotate_fixture_forbids_database")\n'
                'Engine.connect = deny_connect\n'
                '__file__ = ' + repr(str(ROOT / 'gun.py')) + '\n'
                'exec(compile(open(__file__).read(), __file__, "exec"))\n')
            if args.mutant:
                with config.open('a') as stream:
                    if args.mutant == 'no-watch':
                        stream.write('from logging.handlers import WatchedFileHandler\n'
                                     'WatchedFileHandler.reopenIfNeeded = lambda self: None\n')
                    else:
                        stream.write('from app.gunicorn_logger import CronPilotLogger\n'
                                     'CronPilotLogger.access = lambda *a, **k: None\n')
            with socket.socket() as sock:
                sock.bind(('127.0.0.1', 0))
                port = sock.getsockname()[1]
            command = [sys.executable, '-m', 'gunicorn', '-c', str(config), '--bind', '127.0.0.1:' + str(port),
                       'scripts.verify_logrotate_linux:application()']
            if args.preload:
                command.append('--preload')
            with (output / 'gunicorn.stderr').open('w') as stderr:
                process = subprocess.Popen(command, cwd=ROOT, stdout=stderr, stderr=stderr,
                                           env=dict(os.environ, CRONPILOT_SCHEDULER_ENABLED='false'), start_new_session=True)
                def send(tag):
                    from urllib.request import Request
                    request = Request('http://127.0.0.1:%s/probe/%s' % (port, tag),
                                      headers={'X-Request-Id': str(uuid.uuid5(uuid.NAMESPACE_DNS, tag))})
                    with urlopen(request, timeout=20) as response:
                        row = json.load(response)
                        require(response.status == 200 and row['tag'] == tag, 'http_probe_failed')
                        return row['pid']

                # Wait on socket only: every HTTP request is independently counted.
                for _ in range(150):
                    require(process.poll() is None, 'gunicorn_exited')
                    try:
                        with socket.create_connection(('127.0.0.1', port), timeout=0.1):
                            break
                    except OSError:
                        time.sleep(0.1)
                else:
                    raise AssertionError('gunicorn_not_ready')
                rotation = temp / 'rotation.conf'
                # Only path/user differ from shipped rules; hourly/daily/retention are real.
                template = (ROOT / 'scripts/logrotate/cronpilot.conf.example').read_text()
                rules = template.replace('/opt/cronpilot/CronPilot/datas/logs', str(logs))
                rules = rules.replace('www-data', 'root')
                # No systemd in this fixture: validate official actual master signal below.
                begin = rules.index('    postrotate')
                end = rules.index('    endscript', begin) + len('    endscript')
                rules = rules[:begin] + rules[end:]
                rotation.write_text(rules)
                rotation.chmod(0o600)
                state = temp / 'logrotate.state'
                def rotate(force):
                    cmd = ['logrotate', '--state', str(state)] + (['--force'] if force else []) + [str(rotation)]
                    run = subprocess.run(cmd, capture_output=True, text=True)
                    with (output / 'logrotate.txt').open('a') as stream:
                        stream.write(json.dumps(cmd) + '\n' + run.stdout + run.stderr)
                    require(run.returncode == 0, 'logrotate_failed')

                def batch(label, count=48):
                    tags = ['%s-%03d' % (label, i) for i in range(count)]
                    expected.extend(tags)
                    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
                        workers.update(pool.map(send, tags))

                batch('before')
                # Non-forced initial run establishes real state. Same-hour run must not rotate.
                rotate(False)
                inode = (logs / 'info.log').stat().st_ino
                rotate(False)
                require((logs / 'info.log').stat().st_ino == inode, 'same_hour_unexpected_rotation')
                for number in range(3):
                    # Concurrent requests during real rename/create, no USR1 yet.
                    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
                        future = pool.submit(batch, 'during-%s' % number)
                        rotate(True)
                        future.result()
                    batch('after-%s' % number)
                    require((logs / 'info.log').stat().st_ino != inode, 'inode_not_replaced')
                    inode = (logs / 'info.log').stat().st_ino
                os.kill(process.pid, signal.SIGUSR1)
                batch('after-usr1')
                require(len(workers) == 2, 'both_workers_not_observed')
                initial_workers = sorted(workers)
                os.kill(initial_workers[0], signal.SIGTERM)
                for attempt in range(20):
                    batch('worker-replacement-%s' % attempt, count=16)
                    if workers - set(initial_workers):
                        break
                    time.sleep(0.1)
                require(len(workers - set(initial_workers)) == 1, 'worker_replacement_not_observed')
                rotate(True)
                batch('after-replacement-rotation')
                process.send_signal(signal.SIGTERM)
                process.wait(timeout=20)
                require(process.returncode == 0, 'gunicorn_shutdown_failed')
                proof = reconcile(logs, expected)
                require(all(len(files) >= 2 for files in proof['files'].values()), 'archives_not_exercised')
                # Oracle calibration uses independent expected mutations, not implementation.
                for mutant in (expected + ['never-emitted'], expected + [expected[0]]):
                    try:
                        reconcile(logs, mutant)
                    except AssertionError as exc:
                        require(str(exc).startswith('record_multiset_mismatch:'), 'wrong_mutation_rejection')
                    else:
                        raise AssertionError('oracle_admitted_mutation')
                result.update(status='PASS', workers=initial_workers,
                              replacement_workers=sorted(workers - set(initial_workers)),
                              requests=len(expected), proof=proof,
                              versions=subprocess.check_output([sys.executable, '-c',
                                  'import gunicorn,gevent;print(gunicorn.__version__,gevent.__version__)'], text=True).strip(),
                              logrotate_version=subprocess.check_output(['logrotate', '--version'], stderr=subprocess.STDOUT, text=True),
                              boundary='actual Linux two gevent workers, production handlers/context, minimal Flask HTTP fixture; '
                                       'four forced rotations, same-hour state, USR1 and worker replacement; '
                                       'no production DB/systemd/cron daemon')
    finally:
        if process is not None and process.poll() is None:
            os.killpg(process.pid, signal.SIGTERM)
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid, signal.SIGKILL)
                process.wait(timeout=10)
        result['owned_master_stopped'] = process is None or process.poll() is not None
        shutil.copytree(logs, output / 'logs')
        result['source_sha256'] = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
                                   for path in [ROOT / 'app/logging_config.py', ROOT / 'app/gunicorn_logger.py',
                                                ROOT / 'gun.py', Path(__file__)]}
        (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
        print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
