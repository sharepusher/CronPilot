"""B4.1 allocation capability, before-connect rejection and failed class setup."""
import copy
import io
import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.backend_test_resources import (
    OwnedDockerService,
    OwnedSQLiteDirectory,
    ResourceError,
    require_owned_mysql,
    require_owned_sqlite,
)
from scripts.verify_backend_contracts import validate_complete
from scripts.verify_paused_jobstore_w0 import experiment
from scripts.verify_w2_fresh_read import verify
from tests.integration_base import PersistentDBTestCase


class TestSQLiteOwnership(unittest.TestCase):
    def test_body_error_is_preserved_while_owned_directory_is_cleaned(self):
        owner = OwnedSQLiteDirectory()
        with self.assertRaisesRegex(RuntimeError, '^owned_body_failure$'):
            with owner:
                raise RuntimeError('owned_body_failure')
        self.assertFalse(owner.root.exists())

    def test_real_allocated_directory_accepts_and_cleans_only_its_files(self):
        with tempfile.TemporaryDirectory() as outside:
            sentinel = Path(outside) / 'sentinel'
            sentinel.write_text('keep')
            with OwnedSQLiteDirectory() as owner:
                root = owner.root
                url = owner.url('business.sqlite')
                self.assertEqual(require_owned_sqlite(url, owner), url)
                self.assertEqual(owner.events[0], 'cleanup_registered')
                self.assertEqual(verify(url, owner)['caller_pending_work_untouched'], True)
            self.assertFalse(root.exists())
            self.assertEqual(sentinel.read_text(), 'keep')
            owner.close()  # Cleanup is idempotent, never another allocation.

    def test_missing_owner_rejects_before_engine_or_jobstore(self):
        for target in ('sqlite:///:memory:', 'sqlite:///datas/job_log.sqlite',
                       'mysql+pymysql://localhost/test'):
            with self.subTest(target=target), patch('scripts.verify_w2_fresh_read.create_engine') as engine:
                with self.assertRaisesRegex(ResourceError, '^sqlite_owner_required$'):
                    verify(target)
                engine.assert_not_called()
            with patch('scripts.verify_paused_jobstore_w0.SQLAlchemyJobStore') as store:
                with self.assertRaisesRegex(ResourceError, '^sqlite_owner_required$'):
                    experiment(target)
                store.assert_not_called()

    def test_plausible_sentinel_without_allocation_capability_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            fake = object.__new__(OwnedSQLiteDirectory)
            fake.root, fake.closed = Path(directory), False
            (fake.root / '.owner.json').write_text('{}')
            with self.assertRaisesRegex(ResourceError, '^sqlite_owner_unregistered$'):
                require_owned_sqlite('sqlite:///' + str(fake.root / 'probe.sqlite'), fake)

    def test_owner_marker_tamper_rejects_connection_and_cleanup(self):
        with OwnedSQLiteDirectory() as owner:
            marker = owner.root / '.owner.json'
            original = marker.read_bytes()
            marker.write_text(json.dumps({'run_id': 'wrong'}))
            try:
                with patch('scripts.verify_w2_fresh_read.create_engine') as engine:
                    with self.assertRaisesRegex(ResourceError, '^sqlite_owner_marker_invalid$'):
                        verify('sqlite:///' + str(owner.root / 'probe.sqlite'), owner)
                    engine.assert_not_called()
                with self.assertRaises(ResourceError):
                    owner.close()
                self.assertTrue(owner.root.exists())
            finally:
                marker.write_bytes(original)

    def test_other_directory_uri_traversal_and_symlink_rejected_before_connection(self):
        with OwnedSQLiteDirectory() as owner, tempfile.TemporaryDirectory() as external:
            target = Path(external) / 'external.sqlite'
            target.write_text('untouched')
            (owner.root / 'link.sqlite').symlink_to(target)
            urls = ['sqlite:///' + str(target), owner.url('ok.sqlite') + '?uri=true',
                    'sqlite:///' + str(owner.root / 'link.sqlite'),
                    'sqlite:///' + str(owner.root / '..' / 'other.sqlite')]
            for url in urls:
                with self.subTest(url=url), patch('scripts.verify_w2_fresh_read.create_engine') as engine:
                    with self.assertRaises(ResourceError):
                        verify(url, owner)
                    engine.assert_not_called()
            self.assertEqual(target.read_text(), 'untouched')

    def test_jobstore_reopens_real_file_and_executes_zero_jobs(self):
        with OwnedSQLiteDirectory() as owner:
            observed = experiment(owner.url('jobs.sqlite'), owner)
            self.assertIn('restart_preserves_pause', observed)
            self.assertIn('failed_ack_can_be_applied', observed)
            self.assertIn('zero_task_executions', observed)

    def test_required_matrix_cannot_be_empty_partial_duplicate_or_failed(self):
        validate_complete([{'scene': 'one', 'status': 'PASS'}], ['one'])
        for scenes in ([], [{'scene': 'one', 'status': 'NOT_RUN'}],
                       [{'scene': 'one', 'status': 'PASS'}] * 2):
            with self.assertRaisesRegex(ResourceError, '^backend_required_matrix_incomplete$'):
                validate_complete(scenes, ['one'])

    def test_hardlink_to_external_file_is_rejected(self):
        with OwnedSQLiteDirectory() as owner, tempfile.TemporaryDirectory() as external:
            source = Path(external) / 'source.sqlite'
            source.write_text('not ours')
            os.link(source, owner.root / 'alias.sqlite')
            with patch('scripts.verify_w2_fresh_read.create_engine') as engine:
                with self.assertRaisesRegex(ResourceError, '^sqlite_file_identity_invalid$'):
                    verify('sqlite:///' + str(owner.root / 'alias.sqlite'), owner)
                engine.assert_not_called()
            self.assertEqual(source.read_text(), 'not ours')

    def test_initial_marker_write_failure_removes_only_new_directory(self):
        created = []
        from scripts import backend_test_resources as resources
        original = resources.tempfile.mkdtemp

        def allocate(**kwargs):
            root = original(**kwargs)
            created.append(Path(root))
            return root

        with patch.object(resources.tempfile, 'mkdtemp', side_effect=allocate), patch.object(
            resources.json, 'dump', side_effect=RuntimeError('marker_failed'),
        ):
            with self.assertRaisesRegex(RuntimeError, '^marker_failed$'):
                OwnedSQLiteDirectory()
        self.assertEqual(len(created), 1)
        self.assertFalse(created[0].exists())


class TestPersistentSetupCleanup(unittest.TestCase):
    def test_seed_failure_cleans_owned_directory_via_real_unittest_lifecycle(self):
        class SeedFailure(PersistentDBTestCase):
            @classmethod
            def _seed_data(cls):
                raise RuntimeError('owned_seed_failure')

            def test_probe(self):
                self.fail('must not run')

        result = unittest.TextTestRunner(stream=io.StringIO()).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(SeedFailure))
        self.assertEqual(len(result.errors), 1)
        self.assertIn('owned_seed_failure', result.errors[0][1])
        self.assertTrue(SeedFailure._db_owner.closed)
        self.assertFalse(SeedFailure._db_owner.root.exists())

    def test_database_init_failure_also_cleans_directory(self):
        class InitFailure(PersistentDBTestCase):
            def test_probe(self):
                self.fail('must not run')

        with patch('tests.integration_base.db.init_app', side_effect=RuntimeError('owned_init_failure')):
            result = unittest.TextTestRunner(stream=io.StringIO()).run(
                unittest.defaultTestLoader.loadTestsFromTestCase(InitFailure))
        self.assertEqual(len(result.errors), 1)
        self.assertIn('owned_init_failure', result.errors[0][1])
        self.assertTrue(InitFailure._db_owner.closed)
        self.assertFalse(InitFailure._db_owner.root.exists())


class TestMysqlAllocationGuard(unittest.TestCase):
    def test_plausible_database_without_owner_never_initializes_app(self):
        from scripts import verify_user_edit_transaction_mysql as probe
        url = 'mysql+pymysql://user:PRIVATE@localhost/cronpilot_user_edit_verify_012345abcdef'
        with patch.object(probe, '_make_app') as factory:
            with self.assertRaisesRegex(probe.VerificationError, '^mysql_owner_required$'):
                probe.verify(url)
            factory.assert_not_called()

    def test_unregistered_container_capability_never_calls_docker_or_driver(self):
        fake = object.__new__(OwnedDockerService)
        fake.closed, fake.container_id = False, 'not-allocated'
        with patch.object(fake, '_docker') as docker:
            with self.assertRaisesRegex(ResourceError, '^backend_owner_unregistered$'):
                require_owned_mysql('mysql+pymysql://localhost/test', fake)
            docker.assert_not_called()

    def test_create_failure_does_not_remove_any_existing_container(self):
        with tempfile.TemporaryDirectory() as directory:
            resource = OwnedDockerService('mysql', Path(directory))

            def docker(*argv, **kwargs):
                if argv[0] == 'info':
                    return 'owned-test-daemon'
                if argv[0] == 'image':
                    if argv[-1] == '{{json .Config.Volumes}}':
                        return '{"/var/lib/mysql":{}}'
                    return 'owned-test-image'
                if argv[0] == 'ps':
                    return ''
                raise FileNotFoundError('injected_create_failure')

            with patch.object(resource, '_docker', side_effect=docker) as operations:
                with self.assertRaisesRegex(FileNotFoundError, '^injected_create_failure$'):
                    with resource:
                        self.fail('unreachable')
                self.assertFalse(any(call.args[0] in ('rm', 'start') for call in operations.call_args_list))
            self.assertTrue(resource.closed)
            self.assertTrue(resource._private.closed)
            saved = json.loads((Path(directory) / 'service-primary-error.json').read_text())
            self.assertEqual(saved['reason'], 'FileNotFoundError')

    def test_owned_container_with_changed_mapping_is_rejected(self):
        from scripts import backend_test_resources as resources
        with tempfile.TemporaryDirectory() as directory:
            owner = OwnedDockerService('mysql', Path(directory))
            owner.container_id, owner.image_id = 'owned-id', 'owned-image'
            owner._daemon, owner.port = 'owned-daemon', 12345
            info = {'Id': owner.container_id, 'Image': owner.image_id,
                    'Config': {'Labels': {'cronpilot.b4.run': owner.run_id}},
                    'Name': '/' + owner.name, 'NetworkSettings': {'Ports': {
                        '3306/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '12345'}]}}}
            with patch.dict(resources._DOCKER_OWNERS, {owner.container_id: owner}), patch.object(
                owner, '_docker', side_effect=lambda *a: 'owned-daemon' if a[0] == 'info'
                else json.dumps([info]),
            ):
                self.assertEqual(owner.assert_identity()['Id'], owner.container_id)
                info = copy.deepcopy(info)
                info['NetworkSettings']['Ports']['3306/tcp'][0]['HostPort'] = '54321'
                with self.assertRaisesRegex(ResourceError, '^backend_endpoint_identity_changed$'):
                    owner.assert_identity()


class RecoveryDaemon:
    """Stateful transport substitute: resources may exist despite CLI failures."""
    def __init__(self, owner):
        self.owner = owner
        self.created = False
        self.fail_create = False
        self.create_error = subprocess.TimeoutExpired('docker create', 30)
        self.hidden = 0
        self.ambiguous = False
        self.daemon = 'owned-daemon'
        self.changed = None
        self.rm_error = None
        self.removed = False
        self.query_error_after_rm = None
        self.volume_left = False
        self.calls = []
        self.ident = owner.run_id * 2

    def __call__(self, *args, **kwargs):
        self.calls.append(args)
        owner = self.owner
        if self.removed and self.query_error_after_rm and args[0] == self.query_error_after_rm[0]:
            operation, error = self.query_error_after_rm
            self.query_error_after_rm = None
            raise error
        if args[0] == 'info':
            return self.daemon
        if args[0] == 'image':
            if args[-1] == '{{json .Config.Volumes}}':
                return json.dumps({'/var/lib/mysql' if owner.backend == 'mysql' else '/data': {}})
            return 'sha256:owned-image'
        if args[0] == 'create':
            self.created = True
            if self.fail_create:
                raise self.create_error
            return self.ident
        if args[0] == 'ps':
            query = args[-1]
            if query.startswith('name='):
                return ''
            if query.startswith('label=') and self.hidden:
                self.hidden -= 1
                return ''
            if self.ambiguous:
                return self.ident + '\n' + 'b' * 64
            return self.ident if self.created else ''
        if args[0] == 'inspect':
            if not self.created:
                raise ResourceError('docker_command_failed')
            key = '3306/tcp' if owner.backend == 'mysql' else '6379/tcp'
            mounts = ([{'Type': 'volume', 'Destination': '/var/lib/mysql', 'Name': 'owned-volume'}]
                      if owner.backend == 'mysql' else [{'Type': 'bind', 'Source': owner._expected_bind,
                       'Destination': '/usr/local/etc/redis/redis.conf', 'RW': False},
                       {'Type': 'volume', 'Destination': '/data', 'Name': 'owned-volume'}])
            info = {'Id': self.ident, 'Image': owner.image_id,
                    'Name': '/' + owner.name, 'Config': {'Labels': {'cronpilot.b4.run': owner.run_id}},
                    'HostConfig': {'PortBindings': {key: [{'HostIp': '127.0.0.1', 'HostPort': ''}]}},
                    'Mounts': mounts, 'NetworkSettings': {'Ports': {
                        key: [{'HostIp': '127.0.0.1', 'HostPort': '43210'}]}}}
            if owner.backend == 'redis':
                info['HostConfig']['Mounts'] = [{'Type': 'bind', 'Source': owner._expected_bind,
                    'Target': '/usr/local/etc/redis/redis.conf', 'ReadOnly': True}]
            if self.changed:
                self.changed(info)
            return json.dumps([info])
        if args[0] == 'rm':
            if self.rm_error == 'before':
                raise subprocess.TimeoutExpired('docker rm', 30)
            self.created = False
            self.removed = True
            if self.rm_error == 'after':
                raise subprocess.TimeoutExpired('docker rm', 30)
            return self.ident
        if args[:2] == ('volume', 'ls'):
            return 'owned-volume' if self.volume_left else ''
        if args[0] == 'start':
            return self.ident
        raise AssertionError('unexpected_transport_call:' + args[0])


class TestBackendCreateRecovery(unittest.TestCase):
    def fixture(self, backend='redis'):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        owner = OwnedDockerService(backend, Path(temp.name))
        daemon = RecoveryDaemon(owner)
        transport = patch.object(owner, '_docker', side_effect=daemon)
        transport.start()
        self.addCleanup(transport.stop)

        def cleanup():
            # Only fake transport state is repaired for cleanup of test-owned files.
            daemon.changed, daemon.ambiguous, daemon.rm_error = None, False, None
            daemon.daemon, daemon.volume_left = 'owned-daemon', False
            daemon.hidden = 0
            if owner.container_id is None:
                daemon.created = False
                owner.creation_state = 'not_created'
            if not owner.closed:
                owner.close()
        self.addCleanup(cleanup)
        return owner, daemon


    def test_deleted_container_query_failure_can_retry_without_inspect_or_second_rm(self):
        for backend in ('mysql', 'redis'):
            for operation in ('info', 'ps'):
                for error in (subprocess.TimeoutExpired('owned-query', 30), ResourceError('owned-query-error')):
                    with self.subTest(backend=backend, operation=operation, error=type(error).__name__):
                        owner, daemon = self.fixture(backend)
                        owner._create_container()
                        daemon.query_error_after_rm = (operation, error)
                        with self.assertRaises(type(error)):
                            owner.close()
                        self.assertFalse(daemon.created)
                        self.assertFalse(owner.closed)
                        self.assertTrue(owner._private.root.exists())
                        self.assertEqual(json.loads((owner.output / 'service-ownership.json').read_text())['cleanup'], 'ERROR')
                        start = len(daemon.calls)
                        owner.close()
                        self.assertTrue(owner.closed)
                        self.assertFalse(owner._private.root.exists())
                        self.assertFalse(any(c[0] in ('inspect', 'rm') for c in daemon.calls[start:]))
                        self.assertEqual(sum(c[0] == 'rm' for c in daemon.calls), 1)
                        total = len(daemon.calls)
                        owner.close()
                        self.assertEqual(len(daemon.calls), total)

    def test_retry_after_final_receipt_failure_does_not_require_deleted_private_directory(self):
        owner, daemon = self.fixture()
        owner._create_container()
        record = owner._record
        def fail_final(**kwargs):
            if kwargs.get('cleanup') == 'PASS':
                raise OSError('owned-receipt-failure')
            return record(**kwargs)
        with patch.object(owner, '_record', side_effect=fail_final):
            with self.assertRaisesRegex(OSError, '^owned-receipt-failure$'):
                owner.close()
        self.assertFalse(owner.closed)
        self.assertFalse(owner._private.root.exists())
        owner.close()
        self.assertTrue(owner.closed)

    def test_retry_absence_still_requires_same_live_capability_and_daemon(self):
        for mode in ('daemon', 'run', 'volume', 'directory', 'intent'):
            with self.subTest(mode=mode):
                owner, daemon = self.fixture()
                owner._create_container()
                daemon.query_error_after_rm = ('ps', subprocess.TimeoutExpired('owned-query', 30))
                with self.assertRaises(subprocess.TimeoutExpired):
                    owner.close()
                old = (owner.run_id, owner._volume_name, owner._private._identity)
                from scripts import backend_test_resources as resources
                if mode == 'daemon': daemon.daemon = 'different'
                if mode == 'run': owner.run_id = 'changed'
                if mode == 'volume': owner._volume_name = 'changed'
                if mode == 'directory': owner._private._identity = (-1, -1)
                if mode == 'intent': resources._DOCKER_INTENTS.pop(id(owner))
                try:
                    with self.assertRaises(ResourceError): owner.close()
                    self.assertTrue(owner._private.root.exists())
                    self.assertFalse(owner.closed)
                    self.assertEqual(sum(c[0] == 'rm' for c in daemon.calls), 1)
                finally:
                    daemon.daemon = 'owned-daemon'
                    owner.run_id, owner._volume_name, owner._private._identity = old
                    resources._DOCKER_INTENTS[id(owner)] = owner
                owner.close()

    def test_repeated_query_error_and_later_volume_directory_recovery(self):
        owner, daemon = self.fixture()
        owner._create_container()
        for _ in range(2):
            daemon.query_error_after_rm = ('ps', subprocess.TimeoutExpired('owned-query', 30))
            with self.assertRaises(subprocess.TimeoutExpired): owner.close()
            self.assertTrue(owner._private.root.exists())
        daemon.volume_left = True
        with self.assertRaisesRegex(ResourceError, '^backend_volume_removal_unconfirmed$'): owner.close()
        daemon.volume_left = False
        with patch.object(owner._private, 'close', side_effect=OSError('owned-directory-failure')):
            with self.assertRaisesRegex(OSError, '^owned-directory-failure$'): owner.close()
        owner.close()
        self.assertTrue(owner.closed)
        self.assertEqual(sum(c[0] == 'rm' for c in daemon.calls), 1)

    def test_real_class_normal_create_remove_and_idempotence_for_both_backends(self):
        for backend in ('mysql', 'redis'):
            with self.subTest(backend=backend):
                owner, daemon = self.fixture(backend)
                owner._create_container()
                owner.close()
                owner.close()
                self.assertFalse(daemon.created)
                self.assertFalse(owner._private.root.exists())
                self.assertEqual(sum(c[0] == 'rm' for c in daemon.calls), 1)
                self.assertEqual(json.loads((owner.output / 'service-ownership.json').read_text())['cleanup'], 'PASS')

    def test_daemon_created_but_client_timed_out_reconciles_and_preserves_primary(self):
        for backend in ('mysql', 'redis'):
            with self.subTest(backend=backend):
                owner, daemon = self.fixture(backend)
                daemon.fail_create, daemon.hidden = True, 1
                with self.assertRaises(subprocess.TimeoutExpired):
                    with owner:
                        self.fail('unreachable')
                self.assertFalse(daemon.created)
                self.assertTrue(owner.closed)
                record = json.loads((owner.output / 'service-ownership.json').read_text())
                self.assertEqual(record['cleanup'], 'PASS')
                self.assertEqual(record['container_id'], daemon.ident)
                self.assertEqual(json.loads((owner.output / 'service-primary-error.json').read_text())['error_type'],
                                 'TimeoutExpired')

    def test_zero_candidates_after_unknown_create_is_error_and_retains_configuration(self):
        owner, daemon = self.fixture()
        daemon.fail_create, daemon.hidden = True, 100
        with self.assertRaises(subprocess.TimeoutExpired) as error:
            with owner:
                self.fail('unreachable')
        self.assertIsInstance(error.exception.__cause__, ResourceError)
        self.assertEqual(str(error.exception.__cause__), 'backend_creation_unresolved')
        self.assertFalse(owner.closed)
        self.assertTrue(owner._private.root.exists())
        self.assertTrue(daemon.created)
        self.assertEqual(json.loads((owner.output / 'service-ownership.json').read_text())['cleanup'], 'ERROR')
        self.assertFalse(any(c[0] == 'rm' for c in daemon.calls))

    def test_ambiguous_or_identity_changed_never_removes_candidate(self):
        mutations = [('ambiguous', None), ('daemon', None),
                     ('identity', lambda d: d.update(Image='external-image')),
                     ('mount', lambda d: d['Mounts'][0].update(Source='/external')),
                     ('binding', lambda d: d['HostConfig']['PortBindings']['6379/tcp'][0].update(HostIp='0.0.0.0'))]
        for kind, mutation in mutations:
            with self.subTest(kind=kind):
                owner, daemon = self.fixture()
                owner._create_container()
                daemon.ambiguous = kind == 'ambiguous'
                daemon.daemon = 'other-daemon' if kind == 'daemon' else 'owned-daemon'
                daemon.changed = mutation
                if kind == 'ambiguous':
                    # Lose the receipt while retaining this process's creation capability.
                    owner.container_id = None
                with self.assertRaises(ResourceError):
                    owner.close()
                self.assertTrue(owner._private.root.exists())
                self.assertFalse(any(c[0] == 'rm' for c in daemon.calls))

    def test_known_id_cannot_be_replaced_and_no_intent_cannot_reconcile(self):
        owner, daemon = self.fixture()
        with self.assertRaisesRegex(ResourceError, '^backend_creation_intent_required$'):
            owner.reconcile()
        owner._create_container()
        daemon.ident = 'b' * 64
        with self.assertRaisesRegex(ResourceError, '^backend_reconciliation_id_changed$'):
            owner.reconcile()
        daemon.ident = owner.container_id

    def test_rm_response_loss_requires_confirmed_absence_and_preserves_files_otherwise(self):
        for mode in ('before', 'after'):
            with self.subTest(mode=mode):
                owner, daemon = self.fixture()
                owner._create_container()
                daemon.rm_error = mode
                if mode == 'before':
                    with self.assertRaises(subprocess.TimeoutExpired):
                        owner.close()
                    self.assertTrue(owner._private.root.exists())
                    self.assertFalse(owner.closed)
                else:
                    owner.close()
                    self.assertTrue(owner.closed)
                    self.assertFalse(owner._private.root.exists())

    def test_intent_write_failure_prevents_create_and_config_cleanup_failure_is_error(self):
        owner, daemon = self.fixture()
        record = owner._record

        def intent_failure(**kwargs):
            if owner.creation_state == 'intent':
                raise OSError('receipt-failure')
            return record(**kwargs)
        with patch.object(owner, '_record', side_effect=intent_failure):
            with self.assertRaisesRegex(OSError, '^receipt-failure$'):
                with owner:
                    self.fail('unreachable')
        self.assertFalse(any(c[0] == 'create' for c in daemon.calls))
        owner, daemon = self.fixture()
        owner._create_container()
        with patch.object(owner._private, 'close', side_effect=OSError('directory-failure')):
            with self.assertRaisesRegex(OSError, '^directory-failure$'):
                owner.close()
        self.assertFalse(owner.closed)
        self.assertEqual(owner.cleanup_error, 'OSError')

    def test_external_volume_reference_prevents_cleanup_success(self):
        owner, daemon = self.fixture('mysql')
        owner._create_container()
        daemon.volume_left = True
        with self.assertRaisesRegex(ResourceError, '^backend_volume_removal_unconfirmed$'):
            owner.close()
        self.assertTrue(owner._private.root.exists())
        self.assertFalse(owner.closed)

    def test_target_identity_guard_mutation_does_not_hide_unrelated_daemon_failure(self):
        owner, daemon = self.fixture()
        owner._create_container()
        daemon.changed = lambda info: info.update(Image='foreign')
        with self.assertRaisesRegex(ResourceError, '^backend_container_identity_changed$'):
            owner.assert_identity()
        with patch.object(owner, '_verify_info', side_effect=lambda info, ident: info):
            self.assertEqual(owner.assert_identity()['Image'], 'foreign')
            daemon.daemon = 'different'
            with self.assertRaisesRegex(ResourceError, '^backend_daemon_changed$'):
                owner.assert_identity()

    def test_cancellation_keeps_primary_and_failed_cleanup_distinct(self):
        owner, daemon = self.fixture()
        daemon.fail_create, daemon.hidden = True, 100
        daemon.create_error = KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt) as error:
            with owner:
                self.fail('unreachable')
        self.assertEqual(str(error.exception.__cause__), 'backend_creation_unresolved')
        self.assertTrue(owner._private.root.exists())

    def test_declared_image_volumes_checked_before_create_and_explicit_external_volume_rejected(self):
        owner, daemon = self.fixture()
        def changed_image(*args, **kwargs):
            if args[0] == 'image' and args[-1] == '{{json .Config.Volumes}}':
                return '{"/foreign":{}}'
            return daemon(*args, **kwargs)
        with patch.object(owner, '_docker', side_effect=changed_image):
            with self.assertRaisesRegex(ResourceError, '^backend_image_volume_contract_changed$'):
                owner._create_container()
        self.assertFalse(any(call[0] == 'create' for call in daemon.calls))
        owner._create_container()
        daemon.changed = lambda info: info['HostConfig']['Mounts'].append(
            {'Type': 'volume', 'Source': 'external-volume', 'Target': '/data'})
        with self.assertRaisesRegex(ResourceError, '^backend_mount_changed$'):
            owner.assert_identity()
