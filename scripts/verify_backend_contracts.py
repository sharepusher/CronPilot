#!/usr/bin/env python3
"""Local B4 contracts, with independently owned resources and honest results."""
import argparse
import contextlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.backend_test_resources import OwnedDockerService, OwnedSQLiteDirectory, ResourceError
from scripts.test_preflight import inspect_environment

SQLITE_SCENES = ('fresh_read', 'paused_jobstore', 'file_lock_calibration')
MYSQL_SCENES = ('user_edit_mysql', 'tag_delete_mysql', 'cron_edit_mysql',
                'fresh_read_mysql', 'paused_jobstore_mysql', 'lock_disconnect_mysql')


class ContractError(ResourceError):
    """An executed contract failed, distinct from an unavailable resource."""


def validate_mysql_scene(name, data):
    if name == 'user_edit_mysql':
        expected = {'calibration', 'profile-conflict', 'auth-conflict', 'already-applied',
                    'actor-denied', 'target-disabled', 'scope-drift', 'missing-reason',
                    'flush-failed', 'updated', 'profile-conflict-mutation',
                    'already-applied-mutation', 'missing-reason-mutation'}
        cases = data.get('cases', [])
        names = [row.get('case_id') for row in cases]
        valid = (data.get('status') == 'passed' and len(names) == len(expected)
                 and set(names) == expected)
        for row in cases:
            if row.get('case_id') == 'calibration':
                valid = valid and (row['held']['state'], row['released']['state']) == ('blocked', 'acquired')
                valid = valid and row['writer_connection_id'] != row['probe_connection_id']
            else:
                valid = valid and row.get('business_verified') is True and row.get('cleanup_verified') is True
                valid = valid and row.get('mutation_detected') is row['case_id'].endswith('-mutation')
    elif name == 'tag_delete_mysql':
        valid = (data.get('tasks') == 1000 and data.get('lock_timeout_rollback') is True
                 and data.get('all_revisions_incremented') is True and bool(data.get('plan')))
    elif name == 'cron_edit_mysql':
        rows = data.get('results', [])
        expected = {'direct', 'web', 'api', 'mysql_merge_and_conflict',
                    'same_context_lock_release_with_negative_calibration',
                    'actor_group_update_obeys_user_row_lock', 'tag_row_lock_and_forced_delete_revision'}
        valid = len(rows) == len(expected) and {row.get('case') for row in rows} == expected
        for row in rows:
            if row.get('case') in ('direct', 'web', 'api'):
                valid = valid and all(type(row.get(k)) is int and row[k] == 0
                                      for k in ('dml', 'commits', 'scheduler_writes'))
            else:
                valid = valid and row.get('passed') is True
    elif name == 'fresh_read_mysql':
        valid = all(data.get(k) is True for k in (
            'identity_map_stale', 'independent_read_current', 'caller_pending_work_untouched'))
    elif name == 'paused_jobstore_mysql':
        valid = (len(data) == len(set(data)) and set(data) == {
            'cron_replacement_paused', 'date_replacement_paused', 'wrapper_temporarily_unpaused',
            'base_modify_paused', 'missing_job_rejected', 'failed_ack_can_be_applied',
            'stale_pause_can_override_concurrent_resume', 'restart_preserves_pause',
            'explicit_resume_cron_and_date', 'zero_task_executions'})
    elif name == 'lock_disconnect_mysql':
        valid = all(data.get(k) is True for k in (
            'lock_excludes_contender', 'disconnect_releases_lock', 'old_process_still_overwrites_jobstore'))
    else:
        raise ContractError('mysql_unknown_scene')
    if not valid:
        raise ContractError('mysql_scene_contract_failed:' + name)


def mysql_tls_control(resource):
    """A successful owned-CA connection and cause-specific untrusted-CA rejection."""
    import ssl

    from sqlalchemy import create_engine, text
    resource.assert_identity()
    url = resource._mysql_url(None)
    good = create_engine(url, hide_parameters=True)
    try:
        with good.connect() as connection:
            if connection.scalar(text('SELECT 1')) != 1:
                raise ContractError('mysql_tls_positive_failed')
    finally:
        good.dispose()
    bad_context = ssl.create_default_context()
    bad_context.check_hostname = False  # Match positive transport; isolate the CA trust difference.
    if bad_context.verify_mode != ssl.CERT_REQUIRED:
        raise ContractError('mysql_ca_control_not_verifying')
    bad = create_engine(url, hide_parameters=True, connect_args={'ssl': bad_context})
    rejected = False
    try:
        with bad.connect():
            raise ContractError('mysql_untrusted_ca_accepted')
    except ContractError:
        raise
    except Exception as error:
        pending, visited = [error], set()
        while pending:
            item = pending.pop()
            if item is None or id(item) in visited:
                continue
            visited.add(id(item))
            rejected = rejected or isinstance(item, ssl.SSLCertVerificationError)
            pending += [getattr(item, key, None) for key in ('orig', '__cause__', '__context__')]
        if not rejected:
            raise ContractError('mysql_untrusted_ca_wrong_failure') from None
    finally:
        bad.dispose()
    return {'owned_ca_connection': 'PASS', 'untrusted_ca_rejected': rejected}


def mysql_contracts(output):
    from scripts.verify_cron_edit_noop_mysql import verify as cron_edit
    from scripts.verify_paused_jobstore_w0 import experiment as paused
    from scripts.verify_task_tag_delete_mysql import verify as tag_delete
    from scripts.verify_user_edit_transaction_mysql import verify as user_edit
    from scripts.verify_w2_fresh_read import verify as fresh_read
    from scripts.verify_w2_lock_calibration import verify_mysql as lock_disconnect
    scenes = []
    try:
        with OwnedDockerService('mysql', output) as resource:
            transport = dict(resource.transport, control=mysql_tls_control(resource))
            (output / 'transport.json').write_text(json.dumps(transport, indent=2))
            specs = zip(MYSQL_SCENES, (user_edit, tag_delete, cron_edit, fresh_read, paused, lock_disconnect))
            for name, function in specs:
                database = ('cronpilot_user_edit_verify_' + resource.run_id[:12] if name == 'user_edit_mysql'
                            else 'cronpilot_' + name + '_' + resource.run_id)
                url = resource.create_database(database)
                try:
                    with (output / (name + '.log')).open('w') as stream, contextlib.redirect_stdout(stream), \
                            contextlib.redirect_stderr(stream):
                        data = function(url, resource)
                    validate_mysql_scene(name, data)
                    scenes.append({'scene': name, 'status': 'PASS', 'observations': data})
                except Exception as error:
                    scenes.append({'scene': name, 'status': 'FAIL' if isinstance(error, (AssertionError, ContractError))
                                   else 'ERROR', 'reason': resource._scrub(error)})
                    raise
                finally:
                    (output / 'scenes.json').write_text(json.dumps(scenes, indent=2, default=str))
            validate_complete(scenes, MYSQL_SCENES)
            return scenes
    except BaseException as error:
        (output / 'primary-error.json').write_text(json.dumps({
            'reason': str(error) if isinstance(error, ResourceError) else type(error).__name__,
        }))
        raise


def validate_complete(scenes, expected):
    names = [row['scene'] for row in scenes]
    if (not expected or len(names) != len(set(names)) or sorted(names) != sorted(expected)
            or any(row['status'] != 'PASS' for row in scenes)):
        raise ContractError('backend_required_matrix_incomplete')


def sqlite_contracts(output):
    from scripts.verify_paused_jobstore_w0 import experiment
    from scripts.verify_w2_fresh_read import verify
    scenes = []
    owner = OwnedSQLiteDirectory()
    ownership = {'run_id': owner.run_id, 'root': str(owner.root)}
    try:
        data = verify(owner.url('fresh.sqlite'), owner)
        scenes.append({'scene': 'fresh_read', 'status': 'PASS', 'observations': data})
        data = experiment(owner.url('jobs.sqlite'), owner)
        scenes.append({'scene': 'paused_jobstore', 'status': 'PASS', 'observations': data})
        argv = [sys.executable, 'scripts/verify_user_edit_sqlite_boundary.py',
                '--calibration-only', '--output-dir', str(output / 'file-lock')]
        with (output / 'file-lock.log').open('w') as stream:
            child = subprocess.run(argv, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, timeout=120)
        if child.returncode:
            raise ResourceError('sqlite_file_lock_calibration_failed')
        data = json.loads((output / 'file-lock/results.json').read_text())
        controls = data.get('calibration', [])
        if (data.get('status') != 'calibration_passed' or len(controls) != 2
                or {row['mode'] for row in controls} != {'DELETE', 'WAL'}
                or any(row.get('passed') is not True for row in controls)):
            raise ResourceError('sqlite_file_lock_controls_incomplete')
        scenes.append({'scene': 'file_lock_calibration', 'status': 'PASS', 'observations': data})
        validate_complete(scenes, SQLITE_SCENES)
        return scenes
    except BaseException as error:
        (output / 'primary-error.json').write_text(json.dumps({
            'reason': str(error) if isinstance(error, ResourceError) else type(error).__name__,
        }))
        raise
    finally:
        # Save partial observations before cleanup, including failed initialization.
        (output / 'scenes.json').write_text(json.dumps(scenes, indent=2))
        try:
            owner.close()
            ownership['cleanup'] = 'PASS'
        except Exception:
            ownership['cleanup'] = 'ERROR'
            raise
        finally:
            ownership['events'] = owner.events
            (output / 'ownership.json').write_text(json.dumps(ownership, indent=2))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backend', choices=['sqlite', 'mysql', 'redis', 'lifecycle'], required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--runtime-image', help='Existing runtime for lifecycle calibration only; no root Dockerfile claim')
    args = parser.parse_args(argv)
    if args.runtime_image and args.backend != 'lifecycle':
        parser.error('runtime_image_scope_required')
    if args.backend == 'lifecycle':
        from scripts.verify_acceptance import main as acceptance_main
        options = ['--profile', 'lifecycle', '--output-dir', str(args.output_dir)]
        if args.runtime_image:
            options.extend(['--runtime-image', args.runtime_image])
        return acceptance_main(options)
    output = args.output_dir.resolve()
    if output == ROOT / 'doc' or ROOT / 'doc' in output.parents:
        parser.error('raw_evidence_under_doc_forbidden')
    if output == ROOT / 'datas' or ROOT / 'datas' in output.parents:
        parser.error('raw_evidence_under_developer_data_forbidden')
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        parser.error('evidence_directory_not_empty')
    output.mkdir(parents=True, exist_ok=True)
    result = {'backend': args.backend, 'status': 'NOT_RUN', 'scenes': [],
              'github_contacted': False, 'boundary': 'B4 owned backend only; no product behavior changes'}
    code = 2
    try:
        before = inspect_environment(ROOT)
        result['source_before'] = before
        if args.backend == 'sqlite':
            result['scenes'] = sqlite_contracts(output)
            result.update(status='PASS', reason='complete_required_matrix')
            code = 0
        elif args.backend == 'mysql':
            result['expected_scenes'] = list(MYSQL_SCENES)
            result['scenes'] = mysql_contracts(output)
            result.update(status='PASS', reason='complete_required_matrix')
            code = 0
        elif args.backend == 'redis':
            from scripts.verify_redis_backend import REDIS_SCENES
            from scripts.verify_redis_backend import verify as verify_redis
            result['expected_scenes'] = list(REDIS_SCENES)
            with OwnedDockerService('redis', output) as resource:
                result['scenes'] = verify_redis(resource, output)
                validate_complete(result['scenes'], REDIS_SCENES)
            result.update(status='PASS', reason='complete_required_matrix')
            code = 0
        else:
            result['reason'] = 'batch_not_implemented'
        after = inspect_environment(ROOT)
        result['source_after'] = after
        if (before['source_sha256'] != after['source_sha256']
                or before['source_modes'] != after['source_modes']):
            raise ResourceError('source_changed_during_verification')
    except Exception as error:
        result.update(status='FAIL' if isinstance(error, (AssertionError, ContractError)) else 'ERROR',
                      reason=str(error) if isinstance(error, ResourceError)
                      else 'backend_error:' + type(error).__name__)
        code = 2
        if (output / 'primary-error.json').exists():
            result['primary_error'] = json.loads((output / 'primary-error.json').read_text())
        if (output / 'service-primary-error.json').exists():
            result['service_primary_error'] = json.loads((output / 'service-primary-error.json').read_text())
        if (output / 'ownership.json').exists():
            result['resource_cleanup'] = json.loads((output / 'ownership.json').read_text())['cleanup']
        if (output / 'service-ownership.json').exists():
            result['resource_cleanup'] = json.loads((output / 'service-ownership.json').read_text()).get('cleanup')
        if (output / 'scenes.json').exists():
            result['scenes'] = json.loads((output / 'scenes.json').read_text())
    result['exit_code'] = code
    (output / 'result.json').write_text(json.dumps(result, indent=2))
    print(json.dumps({key: result[key] for key in ('backend', 'status', 'reason', 'exit_code')}))
    return code


if __name__ == '__main__':
    raise SystemExit(main())
