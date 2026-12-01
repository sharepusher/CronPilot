"""B4.4 controls only; explicit lifecycle CLI supplies real service/container evidence."""
import contextlib
import io
import json
import signal
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import verify_acceptance as controller
from scripts.acceptance_resources import OwnedContainer, OwnedWorkspace, ResourceError
from scripts.verify_lifecycle_contracts import CONTAINER_REQUIRED, LOCAL_REQUIRED, validate_matrix


class TestLifecycleMatrix(unittest.TestCase):
    def test_cancellation_cannot_be_translated_by_http_oserror_handlers(self):
        from scripts.acceptance_http import request
        cancellation = controller.AcceptanceCancelled(signal.SIGTERM)
        session = Mock()
        session.request.side_effect = cancellation
        with self.assertRaises(controller.AcceptanceCancelled) as error:
            request(session, 'http://127.0.0.1:12345', '/cron_list')
        self.assertIs(error.exception, cancellation)
        self.assertNotIsInstance(cancellation, (OSError, Exception))

    def test_dedicated_cancellation_keeps_exit_code_and_exact_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            source = root / 'source'
            source.mkdir()
            (source / 'config.py').write_text('# owned fixture')
            with patch.object(controller, 'ROOT', source), patch.object(
                controller, 'local', side_effect=controller.AcceptanceCancelled(signal.SIGTERM),
            ), contextlib.redirect_stdout(io.StringIO()):
                code = controller.main(['--profile', 'golden', '--output-dir', str(root / 'result')])
            result = json.loads((root / 'result/result.json').read_text())
            self.assertEqual(code, 143)
            self.assertEqual(result['primary_error'], 'cancelled')
            self.assertEqual(result['cleanup'], 'PASS')
            self.assertFalse(Path(result['ownership']['workspace']).exists())

    def test_direct_create_explicitly_disables_implicit_image_pull(self):
        owner = OwnedWorkspace()
        self.addCleanup(owner.close)
        container = OwnedContainer.__new__(OwnedContainer)
        container.owner, container.name = owner, 'owned-fixture-name'
        container.image_id, container.container_id = 'sha-owned-image', 'owned-id'
        container.daemon = 'owned-daemon'
        container.compose, container.events = False, []
        container.check_daemon, container.reconcile, container.verify = Mock(), Mock(), Mock()
        container._call = Mock(return_value='')
        container.create({})
        creation = next(call.args for call in container._call.call_args_list if call.args[0] == 'create')
        self.assertIn('--pull=never', creation)
        self.assertIn(container.image_id, creation)

    def test_docker_transport_does_not_mask_cancellation_as_os_error(self):
        container = OwnedContainer.__new__(OwnedContainer)
        container.env = {}
        with patch('scripts.acceptance_resources.subprocess.run', side_effect=InterruptedError(signal.SIGTERM)):
            with self.assertRaises(InterruptedError) as error:
                container._call('info')
        self.assertEqual(error.exception.args, (signal.SIGTERM,))

    def test_complete_positive_missing_duplicate_and_not_run_controls(self):
        expected = LOCAL_REQUIRED + CONTAINER_REQUIRED
        rows = [{'id': name, 'status': 'PASS'} for name in expected]
        validate_matrix(rows, expected)
        for bad in (rows[:-1], rows + rows[:1], [dict(row, status='NOT_RUN') for row in rows]):
            with self.assertRaisesRegex(AssertionError, '^lifecycle_required_matrix_incomplete$'):
                validate_matrix(bad, expected)

    def test_known_id_cannot_be_replaced_by_label_reconciliation(self):
        container = OwnedContainer.__new__(OwnedContainer)
        container.creation_intent, container.compose = True, False
        container.container_id = 'original-created-id'
        container.daemon, container.image_id, container.name = 'daemon', 'image', 'name'
        container.owner = Mock(nonce='controlled-nonce')
        container.check_daemon = Mock()
        container._call = Mock(return_value='replacement-id')
        container._json = Mock(return_value=[{'Id': 'replacement-id'}])
        container.verify = Mock()
        with self.assertRaisesRegex(ResourceError, '^container_reconciliation_identity_changed$'):
            container.reconcile()
        self.assertEqual(container.container_id, 'original-created-id')
        container.verify.assert_not_called()
        # Missing receipt is a separate authorized creation-response-loss path.
        container.container_id = None
        container.reconcile()
        self.assertEqual(container.container_id, 'replacement-id')
        container.verify.assert_called_once()

    def test_log_drain_failure_blocks_cleanup_pass_and_retains_owned_directory(self):
        owner = OwnedWorkspace()
        self.addCleanup(owner.close)
        owner.work = owner.root
        child = owner.spawn([sys.executable, '-c', 'print("controlled-child-output")'])
        child.wait(timeout=10)
        owner.stop(child)
        owner.children[0]['reader_errors'].append('controlled_write_failure')
        try:
            with self.assertRaisesRegex(ResourceError, 'child_cleanup_error'):
                owner.close()
            self.assertTrue(owner.root.exists())
            self.assertFalse(owner.closed)
        finally:
            owner.children[0]['reader_errors'].clear()

    def test_container_log_error_does_not_skip_exact_cleanup(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            source = root / 'source'
            source.mkdir()
            (source / 'config.py').write_text('# owned test source')
            container = Mock(container_id='owned-id', image_id='owned-image', daemon='owned-daemon',
                             name='owned-name', events=[])
            container.export_logs.side_effect = ResourceError('controlled_log_failure')
            container.name = 'owned-name'
            with patch.object(controller, 'ROOT', source), patch.object(controller, 'OwnedContainer', return_value=container), \
                    patch.object(controller, 'configure', return_value=('fixture-password', 'fixture-token')), \
                    patch.object(controller, 'container_scenes'), contextlib.redirect_stdout(io.StringIO()):
                code = controller.main(['--profile', 'image', '--runtime-image', 'fixture-runtime',
                                        '--output-dir', str(root / 'result')])
            result = json.loads((root / 'result/result.json').read_text())
            self.assertEqual(code, 2)
            self.assertEqual(result['status'], 'ERROR')
            self.assertEqual(result['container_log_error'], 'ResourceError')
            container.close.assert_called_once_with(retain=False)
            self.assertEqual(result['cleanup'], 'PASS')
