"""B4.2 tool admission, result-oracle calibration and TLS configuration."""
import copy
import json
import multiprocessing
import ssl
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from scripts import backend_test_resources as resources
from scripts.backend_test_resources import OwnedDockerService, OwnedSQLiteDirectory, ResourceError
from scripts.verify_backend_contracts import MYSQL_SCENES, ContractError, validate_complete, validate_mysql_scene


def check_spawned_mysql_lease(lease, url, info, evidence, bypass_target_check):
    from scripts import verify_w2_lock_calibration as locks

    owner = lease[0]
    registries = (resources._DOCKER_OWNERS, resources._SQLITE_OWNERS, resources._DOCKER_INTENTS)
    assert not any(registries)
    if bypass_target_check:
        owner._authorize_mysql_target = lambda candidate: candidate
    # Exercise the real child entry point but never open a database connection in this fixture.
    with patch.object(owner, '_docker', side_effect=lambda command, *_: (
        owner._daemon if command == 'info' else json.dumps([info])
    )) as docker, patch.object(locks, 'create_engine', side_effect=RuntimeError('engine_boundary')) as engine:
        try:
            locks.mysql_old_writer(url, 'fixture-lock', None, None, lease)
        except (ResourceError, RuntimeError) as error:
            result = str(error)
        Path(evidence).write_text(json.dumps({
            'result': result,
            'engine_calls': engine.call_count,
            'docker_calls': [call.args[0] for call in docker.call_args_list],
            'registries_empty': not any(registries),
        }))


class TestMigratedMysqlTools(unittest.TestCase):
    def test_disabled_admission_check_reaches_factory_without_opening_external_database(self):
        from scripts import verify_task_tag_delete_mysql as tool
        url = 'mysql+pymysql://localhost/cronpilot_fixture'
        with patch.object(tool, 'Flask') as factory:
            with self.assertRaisesRegex(ResourceError, '^mysql_owner_required$'):
                tool.verify(url)
            factory.assert_not_called()
        with patch.object(tool, 'require_owned_mysql', return_value='sqlite:///:memory:'), patch.object(
            tool, 'Flask', side_effect=RuntimeError('disabled_guard_reached_factory'),
        ):
            with self.assertRaisesRegex(RuntimeError, '^disabled_guard_reached_factory$'):
                tool.verify(url)

    def test_all_six_reject_unowned_target_before_factory_or_engine(self):
        from scripts import verify_cron_edit_noop_mysql as cron
        from scripts import verify_paused_jobstore_w0 as jobs
        from scripts import verify_task_tag_delete_mysql as tag
        from scripts import verify_user_edit_transaction_mysql as users
        from scripts import verify_w2_fresh_read as fresh
        from scripts import verify_w2_lock_calibration as locks
        url = 'mysql+pymysql://user:PRIVATE@127.0.0.1/cronpilot_user_edit_verify_012345abcdef'
        for module, function, factory in (
            (cron, cron.verify, 'Flask'), (tag, tag.verify, 'Flask'),
            (jobs, jobs.experiment, 'SQLAlchemyJobStore'), (fresh, fresh.verify, 'create_engine'),
            (locks, locks.verify_mysql, 'create_engine'), (users, users.verify, '_make_app'),
        ):
            with self.subTest(module=module.__name__), patch.object(module, factory) as initialize:
                with self.assertRaises((ResourceError, users.VerificationError)) as error:
                    function(url)
                initialize.assert_not_called()
                self.assertNotIn('PRIVATE', str(error.exception))

    def test_worker_without_explicit_parent_lease_never_opens_engine(self):
        from scripts import verify_w2_lock_calibration as locks
        with patch.object(locks, 'create_engine') as engine:
            with self.assertRaisesRegex(ResourceError, '^mysql_worker_lease_required$'):
                locks.mysql_old_writer('mysql+pymysql://localhost/x', 'lock', None, None)
            engine.assert_not_called()

    def test_worker_connection_initialization_failure_still_disposes_engine(self):
        from scripts import verify_w2_lock_calibration as locks
        engine = MagicMock()
        engine.connect.side_effect = RuntimeError('owned_worker_connect_failed')
        with patch.object(locks, 'require_delegated_mysql', return_value='unused'), patch.object(
            locks, 'create_engine', return_value=engine,
        ), patch.object(locks, 'CuBackgroundScheduler') as scheduler:
            with self.assertRaisesRegex(RuntimeError, '^owned_worker_connect_failed$'):
                locks.mysql_old_writer('unused', 'lock', None, None)
            engine.dispose.assert_called_once()
            scheduler.assert_not_called()


def oracle_fixture(name):
    if name == 'user_edit_mysql':
        cases = [{'case_id': 'calibration', 'held': {'state': 'blocked'}, 'released': {'state': 'acquired'},
                  'writer_connection_id': 1, 'probe_connection_id': 2}]
        for case in ('profile-conflict', 'auth-conflict', 'already-applied', 'actor-denied',
                     'target-disabled', 'scope-drift', 'missing-reason', 'flush-failed', 'updated',
                     'profile-conflict-mutation', 'already-applied-mutation', 'missing-reason-mutation'):
            cases.append({'case_id': case, 'business_verified': True, 'cleanup_verified': True,
                          'mutation_detected': case.endswith('-mutation')})
        return {'status': 'passed', 'cases': cases}
    if name == 'tag_delete_mysql':
        return {'tasks': 1000, 'lock_timeout_rollback': True, 'all_revisions_incremented': True,
                'plan': [{'owned': True}]}
    if name == 'cron_edit_mysql':
        return {'results': [dict(case=n, dml=0, commits=0, scheduler_writes=0)
                            for n in ('direct', 'web', 'api')] + [dict(case=n, passed=True) for n in (
                                'mysql_merge_and_conflict', 'same_context_lock_release_with_negative_calibration',
                                'actor_group_update_obeys_user_row_lock', 'tag_row_lock_and_forced_delete_revision')]}
    if name == 'fresh_read_mysql':
        return dict(identity_map_stale=True, independent_read_current=True, caller_pending_work_untouched=True)
    if name == 'paused_jobstore_mysql':
        return ['cron_replacement_paused', 'date_replacement_paused', 'wrapper_temporarily_unpaused',
                'base_modify_paused', 'missing_job_rejected', 'failed_ack_can_be_applied',
                'stale_pause_can_override_concurrent_resume', 'restart_preserves_pause',
                'explicit_resume_cron_and_date', 'zero_task_executions']
    return dict(lock_excludes_contender=True, disconnect_releases_lock=True,
                old_process_still_overwrites_jobstore=True)


class TestMysqlOracle(unittest.TestCase):
    def test_disabled_scene_check_does_not_disable_matrix_check(self):
        from scripts import verify_backend_contracts as gate
        data = oracle_fixture('fresh_read_mysql')
        data['independent_read_current'] = False
        with self.assertRaisesRegex(ContractError, '^mysql_scene_contract_failed:fresh_read_mysql$'):
            gate.validate_mysql_scene('fresh_read_mysql', data)
        with patch.object(gate, 'validate_mysql_scene', return_value=None):
            gate.validate_mysql_scene('fresh_read_mysql', data)
            with self.assertRaisesRegex(ContractError, '^backend_required_matrix_incomplete$'):
                gate.validate_complete([], MYSQL_SCENES)

    def test_realistic_positive_and_specific_negative_for_each_scene(self):
        for name in MYSQL_SCENES:
            good = oracle_fixture(name)
            validate_mysql_scene(name, good)
            bad = copy.deepcopy(good)
            if name == 'user_edit_mysql':
                bad['cases'].pop()
            elif name == 'tag_delete_mysql':
                bad['lock_timeout_rollback'] = False
            elif name == 'cron_edit_mysql':
                bad['results'][0]['commits'] = 1
            elif name == 'fresh_read_mysql':
                bad['independent_read_current'] = False
            elif name == 'paused_jobstore_mysql':
                bad.pop()
            else:
                bad['old_process_still_overwrites_jobstore'] = False
            with self.subTest(name=name), self.assertRaisesRegex(
                ContractError, '^mysql_scene_contract_failed:' + name + '$',
            ):
                validate_mysql_scene(name, bad)

    def test_one_tool_pass_never_satisfies_required_matrix(self):
        with self.assertRaisesRegex(ContractError, '^backend_required_matrix_incomplete$'):
            validate_complete([{'scene': MYSQL_SCENES[0], 'status': 'PASS'}], MYSQL_SCENES)
        validate_complete([{'scene': name, 'status': 'PASS'} for name in MYSQL_SCENES], MYSQL_SCENES)

    def test_unrelated_exception_cannot_be_counted_as_contract_rejection(self):
        with self.assertRaises(AttributeError):
            validate_mysql_scene('fresh_read_mysql', None)


class TestMysqlTransportAndDiagnostics(unittest.TestCase):
    def test_final_cleanup_record_retains_nonsecret_instance_identity(self):
        with tempfile.TemporaryDirectory() as directory:
            owner = OwnedDockerService('mysql', Path(directory))
            owner.image_id, owner.port = 'fixture-image-digest', 12345
            owner.server_identity, owner._daemon = 'fixture-server-uuid', 'fixture-daemon'
            owner._record(cleanup='PASS')
            record = (Path(directory) / 'service-ownership.json').read_text()
            saved = json.loads(record)
            self.assertEqual(saved['image_id'], owner.image_id)
            self.assertEqual(saved['server_identity'], owner.server_identity)
            self.assertEqual(saved['port'], owner.port)
            self.assertEqual(saved['daemon'], owner._daemon)
            self.assertNotIn(owner._password, record)
            self.assertNotIn(owner._worker_password, record)

    def test_readiness_plugin_query_binds_percent_host_before_driver_formatting(self):
        import pymysql
        from sqlalchemy.dialects.mysql.pymysql import MySQLDialect_pymysql
        with tempfile.TemporaryDirectory() as directory:
            owner = OwnedDockerService('mysql', Path(directory))
            owner._private = OwnedSQLiteDirectory()
            owner.container_id, owner.port = 'fixture-owned', 12345
            connection = MagicMock()
            connection.exec_driver_sql.return_value.one.return_value = ('Ssl_cipher', 'fixture-cipher')
            engine = MagicMock()
            engine.begin.return_value.__enter__.return_value = connection
            try:
                with patch.object(owner, 'assert_identity'), patch.object(
                    owner, '_docker', return_value='-----BEGIN CERTIFICATE-----\nfixture',
                ), patch('sqlalchemy.create_engine', return_value=engine):
                    owner._ready()
                statement, parameters = connection.execute.call_args.args
                compiled = statement.compile(dialect=MySQLDialect_pymysql())
                self.assertEqual(parameters, {'host': '%'})
                client = pymysql.Connection(defer_connect=True)
                client.server_status = 0
                with client.cursor() as cursor:
                    rendered = cursor.mogrify(str(compiled), tuple(parameters[k] for k in compiled.positiontup))
                    self.assertIn("host='%'", rendered)
                    with self.assertRaises(ValueError):
                        cursor.mogrify("SELECT plugin FROM mysql.user WHERE host='%'", {})
                engine.dispose.assert_called_once()
            finally:
                owner._private.close()

    def _transport_engines(self):
        good, bad = MagicMock(), MagicMock()
        good.connect.return_value.__enter__.return_value.scalar.return_value = 1
        return good, bad

    def test_tls_control_requires_the_certificate_specific_failure(self):
        from scripts.verify_backend_contracts import mysql_tls_control
        good, bad = self._transport_engines()
        bad.connect.side_effect = ssl.SSLCertVerificationError(1, 'fixture certificate verify failed')
        with patch('sqlalchemy.create_engine', side_effect=[good, bad]):
            result = mysql_tls_control(MagicMock(spec=OwnedDockerService))
        self.assertTrue(result['untrusted_ca_rejected'])
        good.dispose.assert_called_once()
        bad.dispose.assert_called_once()

    def test_tls_control_rejects_unrelated_failure_or_untrusted_success(self):
        from scripts.verify_backend_contracts import mysql_tls_control
        for failure, reason in ((TimeoutError('unrelated'), 'mysql_untrusted_ca_wrong_failure'),
                                (None, 'mysql_untrusted_ca_accepted')):
            good, bad = self._transport_engines()
            bad.connect.side_effect = failure
            with patch('sqlalchemy.create_engine', side_effect=[good, bad]), self.assertRaisesRegex(
                ContractError, '^' + reason + '$',
            ):
                mysql_tls_control(MagicMock(spec=OwnedDockerService))
            bad.dispose.assert_called_once()

    def test_per_instance_ca_keeps_certificate_verification_required(self):
        import pymysql.connections
        from sqlalchemy.dialects.mysql.pymysql import MySQLDialect_pymysql
        with tempfile.TemporaryDirectory() as directory:
            owner = OwnedDockerService('mysql', Path(directory))
            owner.port = 12345
            owner._ca_path = Path(directory) / 'owned-ca.pem'
            url = owner._mysql_url('owned')
            _, kwargs = MySQLDialect_pymysql().create_connect_args(url)
            self.assertEqual(kwargs['ssl']['ca'], str(owner._ca_path))
            context = MagicMock(spec=ssl.SSLContext)
            context.verify_flags = 0
            context.options = 0
            with patch('ssl.create_default_context', return_value=context) as factory:
                connection = pymysql.connections.Connection(defer_connect=True, **kwargs)
            factory.assert_called_once_with(cafile=str(owner._ca_path), capath=None)
            self.assertEqual(context.verify_mode, ssl.CERT_REQUIRED)
            self.assertIs(connection.ctx, context)

    def test_failed_docker_command_retains_redacted_diagnostics(self):
        with tempfile.TemporaryDirectory() as directory:
            owner = OwnedDockerService('mysql', Path(directory))
            raw = 'error ' + owner._password + ' ' + owner._worker_password
            with patch.object(resources.subprocess, 'run', return_value=subprocess.CompletedProcess(
                ['docker'], 1, '', raw,
            )):
                with self.assertRaisesRegex(ResourceError, '^docker_command_failed$'):
                    owner._docker('info')
            text = (Path(directory) / 'service-diagnostics.jsonl').read_text()
            self.assertNotIn(owner._password, text)
            self.assertNotIn(owner._worker_password, text)
            self.assertEqual(json.loads(text)['exit_code'], 1)

    def test_spawn_receipt_binds_database_and_live_container(self):
        with OwnedSQLiteDirectory() as private, tempfile.TemporaryDirectory() as directory:
            owner = OwnedDockerService('mysql', Path(directory))
            owner._private = private
            owner._ca_path = private.root / 'owned-ca.pem'
            owner.port = 12345
            owner.container_id, owner.image_id, owner._daemon = 'fixture-cid', 'fixture-image', 'fixture-daemon'
            owner.databases.add('cronpilot_fixture')
            info = {'Id': owner.container_id, 'Image': owner.image_id,
                    'Config': {'Labels': {'cronpilot.b4.run': owner.run_id}}, 'Name': '/' + owner.name,
                    'HostConfig': {'PortBindings': {'3306/tcp': [{'HostIp': '127.0.0.1', 'HostPort': ''}]}},
                    'Mounts': [{'Type': 'volume', 'Destination': '/var/lib/mysql', 'Name': 'fixture-volume'}],
                    'NetworkSettings': {'Ports': {'3306/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '12345'}]}}}
            owner.databases.add('cronpilot_other')
            with patch.dict(resources._DOCKER_OWNERS, {owner.container_id: owner}), patch.object(
                owner, '_docker', side_effect=lambda *a: 'fixture-daemon' if a[0] == 'info' else json.dumps([info]),
            ):
                url = owner._mysql_url('cronpilot_fixture')
                lease = owner.worker_lease(url)
            ctx = multiprocessing.get_context('spawn')
            receipt = Path(lease[1])
            marker = private.root / '.owner.json'
            cases = (
                ('valid', url, info, None, 'engine_boundary', True, True, False),
                ('receipt', url, info, receipt, 'mysql_worker_receipt_invalid', False, False, False),
                ('marker', url, info, marker, 'sqlite_owner_marker_invalid', False, False, False),
                ('database', url.set(database='cronpilot_other'), info, None,
                 'mysql_worker_receipt_invalid', False, False, False),
                ('endpoint', url.set(port=12346), info, None, 'mysql_target_not_owned', True, False, False),
                ('container', url, dict(info, Id='another-container'), None,
                 'backend_container_identity_changed', True, False, False),
                ('disabled-target-check', url.set(port=12346), info, None, 'engine_boundary', True, True, True),
            )
            for case, target, live, tampered, expected, checks_docker, reaches_engine, bypass in cases:
                with self.subTest(case=case):
                    evidence = Path(directory) / (case + '.json')
                    original = tampered.read_bytes() if tampered else None
                    if tampered:
                        tampered.write_text('{')
                    worker = ctx.Process(target=check_spawned_mysql_lease,
                                         args=(lease, target, live, str(evidence), bypass))
                    worker.start()
                    try:
                        worker.join(timeout=15)
                        self.assertEqual(worker.exitcode, 0)
                        self.assertEqual(json.loads(evidence.read_text()), {
                            'result': expected, 'engine_calls': int(reaches_engine),
                            'docker_calls': ['info', 'inspect'] if checks_docker else [],
                            'registries_empty': True,
                        })
                    finally:
                        if worker.is_alive():
                            worker.terminate()
                            worker.join(timeout=5)
                        if tampered:
                            tampered.write_bytes(original)
                    private.assert_identity()
