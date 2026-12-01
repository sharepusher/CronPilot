#!/usr/bin/env python3
"""Actual Linux logrotate policy/permissions/runner proof in an owned source copy."""
import argparse
import json
import os
import platform
import pwd
import signal
import stat
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.verify_logrotate_linux import require


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    args = parser.parse_args()
    require(platform.system() == 'Linux' and os.getuid() == 0, 'owned_linux_root_fixture_required')
    require((ROOT / '.logrotate-verification-owned').read_text().strip() == 'CURATED_NO_DEVELOPER_DATABASE',
            'owned_source_required')
    output = args.output_dir.resolve()
    require(not output.exists() or not any(output.iterdir()), 'output_not_empty')
    output.mkdir(parents=True, exist_ok=True)
    actor = pwd.getpwnam('www-data')
    result = {'status': 'ERROR', 'production': 'NOT_RUN', 'cron_daemon': 'NOT_RUN', 'checks': []}
    try:
        with tempfile.TemporaryDirectory(prefix='owned-logrotate-policy-') as directory:
            temp = Path(directory)
            temp.chmod(0o755)
            logs = temp / 'logs'
            logs.mkdir(mode=0o750)
            os.chown(logs, actor.pw_uid, actor.pw_gid)
            for name in ('info', 'error', 'access'):
                path = logs / (name + '.log')
                path.write_text('initial\n')
                os.chown(path, actor.pw_uid, actor.pw_gid)
                path.chmod(0o640)
            rules = (ROOT / 'scripts/logrotate/cronpilot.conf.example').read_text()
            rules = rules.replace('/opt/cronpilot/CronPilot/datas/logs', str(logs))
            begin = rules.index('    postrotate')
            end = rules.index('    endscript', begin) + len('    endscript')
            rules = rules[:begin] + rules[end:]
            config, state, lock = temp / 'rules', temp / 'state', temp / 'lock'
            config.write_text(rules)
            config.chmod(0o600)
            runner = temp / 'hourly'
            text = (ROOT / 'scripts/logrotate/cronpilot-logrotate').read_text()
            for old, new in [('/var/lock/cronpilot-logrotate.lock', lock),
                             ('/var/lib/logrotate/cronpilot.status', state),
                             ('/etc/cronpilot/logrotate.conf', config)]:
                text = text.replace(old, str(new))
            runner.write_text(text)
            runner.chmod(0o755)

            def run(force=False):
                command = (['flock', '-n', str(lock), 'logrotate', '--state', str(state), '--force', str(config)]
                           if force else ['/bin/sh', str(runner)])
                process = subprocess.run(command, capture_output=True, text=True)
                with (output / 'commands.jsonl').open('a') as stream:
                    stream.write(json.dumps({'argv': command, 'code': process.returncode,
                                             'stdout': process.stdout, 'stderr': process.stderr}) + '\n')
                return process

            require(run().returncode == 0, 'initial_state_failed')
            original = {name: (logs / (name + '.log')).stat().st_ino for name in ('info', 'error', 'access')}
            require(run().returncode == 0, 'same_hour_run_failed')
            require(all((logs / (n + '.log')).stat().st_ino == value for n, value in original.items()),
                    'same_hour_rotated')
            # Controlled due state, NOT a claim to have waited a wall-clock day/hour.
            lines = state.read_text().splitlines()
            state.write_text('\n'.join(line.split('" ')[0] + '" 2000-1-1-0:0:0'
                                       if line.startswith('"' + str(logs / 'info.log') + '" ') else line
                                       for line in lines) + '\n')
            require(run().returncode == 0, 'hourly_due_run_failed')
            require((logs / 'info.log').stat().st_ino != original['info'], 'hourly_not_rotated')
            require(all((logs / (n + '.log')).stat().st_ino == original[n] for n in ('error', 'access')),
                    'daily_rotated_on_hourly_tick')
            result['checks'].append('hourly_due_only_and_daily_same_day_preserved')

            for number in range(1, 19):
                for name in ('info', 'error', 'access'):
                    with (logs / (name + '.log')).open('a') as stream:
                        stream.write('policy-%s\n' % number)
                require(run(True).returncode == 0, 'retention_rotate_failed')
            for name, count in [('info', 7), ('error', 15), ('access', 7)]:
                active = logs / (name + '.log')
                with active.open('a') as stream:
                    stream.write('tail\n')
                files = sorted(logs.glob(name + '.log*'))
                require(len(files) == count + 1, 'retention_count:' + name)
                observed = Counter(line for path in files for line in path.read_text().splitlines())
                expected = Counter(['policy-%s' % n for n in range(19 - count, 19)] + ['tail'])
                require(observed == expected, 'retention_content:' + name)
                result.setdefault('retention', {})[name] = {
                    'archives': len(files) - 1, 'records': dict(observed),
                    'uid': active.stat().st_uid, 'gid': active.stat().st_gid,
                    'mode': format(stat.S_IMODE(active.stat().st_mode), '04o'),
                }
                for path in files:
                    info = path.stat()
                    require((info.st_uid, info.st_gid, stat.S_IMODE(info.st_mode)) ==
                            (actor.pw_uid, actor.pw_gid, 0o640), 'ownership_or_mode:' + name)
            result['checks'].append('retention_7_15_7_and_www_data_0640')

            holder = subprocess.Popen(['flock', str(lock), '/bin/sh', '-c', 'echo HELD; sleep 10'],
                                      stdout=subprocess.PIPE, text=True, start_new_session=True)
            try:
                require(holder.stdout.readline().strip() == 'HELD', 'lock_holder_not_ready')
                require(run().returncode != 0, 'overlapping_runner_not_rejected')
            finally:
                os.killpg(holder.pid, signal.SIGTERM)
                holder.wait(timeout=10)
                holder.stdout.close()
            require(run().returncode == 0, 'runner_not_recovered')
            result['checks'].append('actual_hourly_runner_lock_contention_and_recovery')

            # Real unprivileged open/rename/reopen failure, no PermissionError mock.
            permissions = temp / 'permissions'
            permissions.mkdir(mode=0o755)
            path = permissions / 'active.log'
            path.touch(mode=0o640)
            os.chown(path, actor.pw_uid, actor.pw_gid)
            child_code = (
                'import sys,logging;sys.path.insert(0,' + repr(str(ROOT)) + ');'
                'from sqlalchemy.engine import Engine;'
                'Engine.connect=lambda *a,**k:(_ for _ in ()).throw(RuntimeError("DB_FORBIDDEN"));'
                'from app.logging_config import _SafeWatchedFileHandler;'
                'h=_SafeWatchedFileHandler(sys.argv[1]);'
                'assert h.handle(logging.makeLogRecord({"msg":"before"}));'
                'print("READY",flush=True);input();'
                'assert h.handle(logging.makeLogRecord({"msg":"blocked"})) is False;'
                'print("DENIED",flush=True);input();'
                'assert h.handle(logging.makeLogRecord({"msg":"after"}));h.close()')

            def drop_privileges():
                os.setgroups([])
                os.setgid(actor.pw_gid)
                os.setuid(actor.pw_uid)

            child = subprocess.Popen([sys.executable, '-c', child_code, str(path)], cwd=ROOT,
                                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                     text=True, preexec_fn=drop_privileges)
            try:
                require(child.stdout.readline().strip() == 'READY', 'permission_child_not_ready')
                path.rename(permissions / 'old.log')
                path.touch(mode=0o600)  # root-owned replacement denies www-data.
                child.stdin.write('\n')
                child.stdin.flush()
                require(child.stdout.readline().strip() == 'DENIED', 'reopen_fault_not_isolated')
                os.chown(path, actor.pw_uid, actor.pw_gid)
                path.chmod(0o640)
                _, stderr = child.communicate('\n', timeout=20)
                require(child.returncode == 0, 'permission_child_failed')
                require(stderr.count('CronPilot logging failure; log output may be incomplete.') == 1,
                        'failure_hint_missing_or_unbounded')
                require(path.read_text() == 'after\n' and (permissions / 'old.log').read_text() == 'before\n',
                        'permission_recovery_records')
            finally:
                if child.poll() is None:
                    child.terminate()
                    child.communicate(timeout=10)
            result['checks'].append('real_unprivileged_reopen_denied_hint_and_recovery')
            result.update(status='PASS', actor={'user': 'www-data', 'uid': actor.pw_uid, 'gid': actor.pw_gid},
                          boundary='actual Linux logrotate and www-data; due-state simulation; '
                                   'no production wall-clock cron/systemd or business DB')
    finally:
        (output / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps(result))


if __name__ == '__main__':
    main()
