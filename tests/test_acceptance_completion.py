"""Installation/platform and actual-image-CMD contracts; discovery never builds/runs Docker."""
import configparser
import contextlib
import io
import json
import os
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import verify_acceptance as controller
from scripts import verify_acceptance_production as production
from scripts.acceptance_resources import OwnedContainer, OwnedImage, OwnedWorkspace, ResourceError


class TestPrivateInstallationEnvironment(unittest.TestCase):
    def test_macos_reports_real_version_without_inheriting_user_credentials(self):
        with patch.object(controller.sys, 'platform', 'darwin'), patch.dict(os.environ, {
            'SYSTEM_VERSION_COMPAT': '1', 'HTTP_PROXY': 'private-proxy', 'TEST_DATABASE_URL': 'private-db',
        }):
            env = controller.environment()
        self.assertEqual(env['SYSTEM_VERSION_COMPAT'], '0')
        self.assertNotIn('HTTP_PROXY', env)
        self.assertNotIn('TEST_DATABASE_URL', env)
        with patch.object(controller.sys, 'platform', 'linux'):
            self.assertNotIn('SYSTEM_VERSION_COMPAT', controller.environment())


class TestProductionAcceptance(unittest.TestCase):
    def setUp(self):
        self.owner = OwnedWorkspace()
        self.owner.work = self.owner.root / 'source'
        self.owner.work.mkdir()
        (self.owner.work / 'conf.local.sqlite.example').write_text('[default]\n')
        self.addCleanup(self.owner.close)

    def container(self):
        container = Mock(owner=self.owner, container_id='owned-exact-id')
        container.verify.return_value = {'State': {'Running': False}, 'Config': {
            'Cmd': ['bash', 'scripts/run_production.sh'], 'Entrypoint': None, 'User': 'cronpilot'}}
        def call(*args, **kwargs):
            if args[:2] == ('cp', 'owned-exact-id:/etc/passwd'):
                Path(args[2]).write_text('cronpilot:x:1001:1002::/home/cronpilot:/bin/bash\n')
        container._call.side_effect = call
        return container

    def test_internal_commands_refuse_host_before_config_or_database_reads(self):
        with patch.dict(os.environ, {'CP_ACCEPTANCE_PRODUCTION': 'a' * 32}), \
                patch.object(production.configparser, 'ConfigParser') as read:
            for mode in ('seed', 'state', 'pins', 'dependencies'):
                with self.assertRaisesRegex(ResourceError, '^production_fixture_identity_required$'):
                    production.internal(mode)
            read.assert_not_called()

    def test_configuration_is_private_tar_with_actual_image_user_and_nonce_database(self):
        container = self.container()
        production.upload_config(container, 'fixture-password', 'fixture-token')
        call = container._call.call_args
        self.assertEqual(call.args, ('cp', '-a', '-', 'owned-exact-id:/opt/cronpilot'))
        with tarfile.open(fileobj=io.BytesIO(call.kwargs['input_bytes'])) as archive:
            members = archive.getmembers()
            self.assertEqual(len(members), 3)
            for member in members:
                self.assertEqual((member.uid, member.gid, member.mode), (1001, 1002, 0o600))
                self.assertNotIn('..', member.name)
            config = configparser.ConfigParser()
            config.read_string(archive.extractfile('conf.ini').read().decode())
            self.assertEqual(config.get('default', 'acceptance_run_id'), self.owner.nonce)
            self.assertIn('acceptance-' + self.owner.nonce, config.get('default', 'cron_job_log_db_url'))
            self.assertEqual(config.get('default', 'login_pwd'), 'fixture-password')
            self.assertTrue(all(member.size == 0 for member in members if member.name.startswith('datas/')))

    def test_wrong_image_cmd_refused_before_any_upload(self):
        container = self.container()
        container.verify.return_value['Config']['Cmd'] = ['python', 'test-factory.py']
        with self.assertRaisesRegex(AssertionError, '^production_image_default_command$'):
            production.upload_config(container, 'fixture-password', 'fixture-token')
        container._call.assert_not_called()

    def test_production_probe_distinguishes_business_failure_and_resource_error(self):
        container = self.container()
        container._call.side_effect = None
        container._call.return_value = 'ACCEPTANCE_PRODUCTION_JSON={"framework_pins":"PASS"}\n'
        self.assertEqual(production.command(container, 'pins'), {'framework_pins': 'PASS'})
        for status, kind in (('FAIL', AssertionError), ('ERROR', ResourceError)):
            container._call.return_value = 'ACCEPTANCE_PRODUCTION_JSON=' + json.dumps({
                'status': status, 'reason': 'controlled_reason'})
            with self.assertRaisesRegex(kind, '^controlled_reason$'):
                production.command(container, 'pins')

    def test_production_creation_preserves_image_cmd_user_and_stays_stopped(self):
        for compose in (False, True):
            container = OwnedContainer.__new__(OwnedContainer)
            container.owner, container.image_id = self.owner, 'owned-image-id'
            container.name, container.container_id = 'owned-name', 'owned-id'
            container.daemon, container.compose, container.events = 'owned-daemon', compose, []
            container.check_daemon = container.reconcile = container.verify = Mock()
            container._call = Mock(return_value='')
            container.create({}, production=True)
            calls = [call.args for call in container._call.call_args_list]
            self.assertFalse(any(call[0] == 'start' for call in calls))
            if compose:
                model = json.loads((self.owner.root / 'compose.json').read_text())['services']['acceptance']
                self.assertNotIn('entrypoint', model)
                self.assertNotIn('user', model)
                self.assertTrue(any('create' in call and '--no-build' in call for call in calls))
            else:
                create = next(call for call in calls if call[0] == 'create')
                self.assertNotIn('--entrypoint', create)
                self.assertNotIn('--user', create)
                self.assertEqual(create[-1], 'owned-image-id')

    def test_private_configuration_excluded_from_build_and_ignore_restored(self):
        ignore = self.owner.work / '.dockerignore'
        ignore.write_text('.venv*\n')
        (self.owner.work / 'conf.ini').write_text('private-fixture-value')
        image = OwnedImage.__new__(OwnedImage)
        image.owner, image.tag, image.image_id, image.events = self.owner, 'owned-tag', None, []
        image.verify_daemon = Mock()
        image.client = Mock()
        def call(*args, **kwargs):
            if args[0] == 'build':
                self.assertIn('\nconf.ini\n', ignore.read_text())
                self.assertNotIn('--network=default', args)
            return ''
        image.client._call.side_effect = call
        image.reconcile = Mock(side_effect=lambda: setattr(image, 'image_id', 'owned-image'))
        self.assertEqual(image.build(), 'owned-image')
        self.assertEqual(ignore.read_text(), '.venv*\n')


class TestAggregatePhaseIsolation(unittest.TestCase):
    def test_selected_profiles_allocate_distinct_workspaces(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            source = root / 'source'
            source.mkdir()
            (source / 'config.py').write_text('# isolated source')
            (source / 'conf.local.sqlite.example').write_text('[default]\n')
            owners = []
            def local(owner, result, profile, output):
                controller.configure(owner)
                owners.append(owner)
                result['scenes'].append({'id': 'local-positive', 'required': True, 'status': 'PASS'})
            def image(owner):
                owners.append(owner)
                value = Mock(events=[])
                value.build.return_value = 'owned-image'
                return value
            def container(owner, *args, **kwargs):
                value = Mock(owner=owner, events=[], container_id='owned-container', image_id='owned-image',
                             daemon='owned-daemon')
                value.name = 'owned-name'
                return value
            with patch.object(controller, 'ROOT', source), patch.object(controller, 'local', local), \
                    patch.object(controller, 'installation'), patch.object(controller, 'unit_gate'), \
                    patch.object(controller, 'OwnedImage', image), patch.object(controller, 'OwnedContainer', container), \
                    patch.object(controller, 'container_scenes'), patch.object(production, 'verify', return_value=(
                        [{'id': 'production-positive', 'required': True, 'status': 'PASS'}], 'http://127.0.0.1:12345')), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(controller.main(['--output-dir', str(root / 'result')]), 0)
            self.assertEqual(len(owners), 2)
            self.assertNotEqual(owners[0].root, owners[1].root)
            self.assertTrue(all(owner.closed and not owner.root.exists() for owner in owners))
