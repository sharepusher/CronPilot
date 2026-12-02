"""Real process signals with owned temporary resources and fake Docker."""
import json
import signal
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

from scripts.verification_cancellation import VerificationCancellation, VerificationCancelled

ROOT = Path(__file__).resolve().parents[1]
CHILD = r'''
import json, os, signal, sys
from pathlib import Path
from unittest.mock import patch
from scripts.backend_test_resources import OwnedDockerService
from scripts.verification_cancellation import VerificationCancellation
from scripts.verify_backend_create_recovery import verify
from tests.test_backend_test_resources import RecoveryDaemon
root = Path(sys.argv[1]); phase = sys.argv[2]; sig = int(sys.argv[3])
daemons = {}; fired = [False]
def transport(owner, *args, **kwargs):
    daemon = daemons.setdefault(id(owner), RecoveryDaemon(owner))
    owner.cancellation.checkpoint(args[0])
    answer = daemon(*args, **kwargs)
    if not fired[0] and args[0] == phase:
        fired[0] = True
        os.kill(os.getpid(), sig)
        os.kill(os.getpid(), signal.SIGTERM)
    owner.cancellation.checkpoint(args[0], dispatched=True)
    return answer
with VerificationCancellation() as cancel:
    with patch.object(OwnedDockerService, '_docker', transport), patch('subprocess.run', side_effect=AssertionError('real Docker forbidden')):
        result = verify(root, ['redis'], {'redis':'owned-image'}, cancel)
    cancel.apply(result)
    (root/'observed.json').write_text(json.dumps({'result':result,'fired':fired[0],
        'alive':sum(d.created for d in daemons.values()),
        'private_remaining':[str(d.owner._private.root) for d in daemons.values() if d.owner._private and d.owner._private.root.exists()]}))
sys.exit(128+cancel.signum if cancel.signum else 0)
'''


class TestVerifierCancellation(unittest.TestCase):
    def test_actual_signals_after_create_and_during_cleanup(self):
        for phase in ('info', 'image', 'create', 'inspect', 'rm', 'volume'):
            for sig in (signal.SIGTERM, signal.SIGINT):
                with self.subTest(phase=phase, signal=sig), tempfile.TemporaryDirectory() as directory:
                    p = subprocess.run([sys.executable, '-c', CHILD, directory, phase, str(int(sig))],
                                       cwd=ROOT, capture_output=True, text=True, timeout=20)
                    self.assertEqual(p.returncode, 128 + sig, p.stderr)
                    value = json.loads((Path(directory) / 'observed.json').read_text())
                    self.assertTrue(value['fired'])
                    self.assertEqual(value['alive'], 0)
                    self.assertEqual(value['private_remaining'], [])
                    self.assertEqual(value['result']['status'], 'ERROR')
                    self.assertEqual(value['result']['reason'], 'cancelled')
                    self.assertEqual(value['result']['cleanup'], 'PASS')
                    self.assertEqual(value['result']['cancellation']['signal'], sig)

    def test_main_entrypoint_real_signals_and_result_file(self):
        child = CHILD.replace('from scripts.verify_backend_create_recovery import verify',
                              'from scripts.verify_backend_create_recovery import verify, main')
        child = child.replace("result = verify(root, ['redis'], {'redis':'owned-image'}, cancel)",
                              "sys.argv = ['verify', '--output-dir', str(root), '--backends', 'redis', '--redis-image', 'owned-image']; code = main(); result = json.loads((root/'result.json').read_text())")
        child = child.replace('sys.exit(128+cancel.signum if cancel.signum else 0)', 'sys.exit(code)')
        for phase in ('info', 'create', 'rm', 'volume'):
            with self.subTest(phase=phase), tempfile.TemporaryDirectory() as directory:
                process = subprocess.run([sys.executable, '-c', child, str(Path(directory).resolve()), phase, str(int(signal.SIGTERM))],
                                         cwd=ROOT, capture_output=True, text=True, timeout=20)
                self.assertEqual(process.returncode, 143, process.stderr)
                observed = json.loads((Path(directory) / 'observed.json').read_text())
                self.assertEqual(observed['result']['reason'], 'cancelled')
                self.assertEqual(observed['result']['cleanup'], 'PASS')
                self.assertEqual(observed['alive'], 0)
                self.assertEqual(observed['private_remaining'], [])

    def test_cancel_during_private_cleanup_and_result_write(self):
        for point in ('private', 'result'):
            child = CHILD.replace('from scripts.backend_test_resources import OwnedDockerService',
                                  'from scripts.backend_test_resources import OwnedDockerService, OwnedSQLiteDirectory')
            injected = """
original_close = OwnedSQLiteDirectory.close
original_write = Path.write_text
def delayed_close(owner):
    if phase == 'private' and not fired[0]:
        fired[0] = True
        os.kill(os.getpid(), sig)
    return original_close(owner)
def delayed_write(path, *args, **kwargs):
    answer = original_write(path, *args, **kwargs)
    if phase == 'result' and path.name == 'result.json' and not fired[0]:
        fired[0] = True
        os.kill(os.getpid(), sig)
    return answer
OwnedSQLiteDirectory.close = delayed_close
Path.write_text = delayed_write
"""
            child = child.replace('with VerificationCancellation() as cancel:', injected + '\nwith VerificationCancellation() as cancel:')
            # verify writes its result once; main must finalize late cancellation.
            child = child.replace('from scripts.verify_backend_create_recovery import verify',
                                  'from scripts.verify_backend_create_recovery import verify, main')
            child = child.replace("result = verify(root, ['redis'], {'redis':'owned-image'}, cancel)",
                                  "sys.argv=['verify','--output-dir',str(root),'--backends','redis','--redis-image','owned-image']; code=main(); result=json.loads((root/'result.json').read_text())")
            child = child.replace('sys.exit(128+cancel.signum if cancel.signum else 0)', 'sys.exit(code)')
            with self.subTest(point=point), tempfile.TemporaryDirectory() as directory:
                process = subprocess.run([sys.executable, '-c', child, str(Path(directory).resolve()), point, str(int(signal.SIGTERM))],
                                         cwd=ROOT, capture_output=True, text=True, timeout=20)
                self.assertEqual(process.returncode, 143, process.stderr)
                observed = json.loads((Path(directory)/'observed.json').read_text())
                self.assertEqual(observed['result']['reason'], 'cancelled')
                self.assertEqual(observed['result']['cleanup'], 'PASS')
                self.assertEqual(observed['private_remaining'], [])
                self.assertEqual(observed['alive'], 0)

    def test_handler_restoration_and_deferred_checkpoints(self):
        previous = {s: signal.getsignal(s) for s in (signal.SIGTERM, signal.SIGINT)}
        with VerificationCancellation() as cancel:
            with cancel.defer():
                signal.raise_signal(signal.SIGTERM)
                cancel.checkpoint('rm')
            with self.assertRaises(VerificationCancelled) as error:
                cancel.checkpoint('create', dispatched=False)
            self.assertEqual(error.exception.operation, 'create')
            self.assertFalse(error.exception.dispatched)
        self.assertEqual({s: signal.getsignal(s) for s in previous}, previous)

    def test_real_command_boundary_before_and_after_dispatch(self):
        from types import SimpleNamespace
        from unittest.mock import patch

        from scripts.backend_test_resources import OwnedDockerService
        with tempfile.TemporaryDirectory() as directory:
            cancel = VerificationCancellation()
            owner = OwnedDockerService('redis', Path(directory), cancel)
            cancel.receive(signal.SIGTERM, None)
            with patch('subprocess.run') as run:
                with self.assertRaises(VerificationCancelled) as error:
                    owner._docker('create')
                run.assert_not_called()
                self.assertFalse(error.exception.dispatched)
            cancel = VerificationCancellation()
            owner.cancellation = cancel
            def dispatch(*args, **kwargs):
                cancel.receive(signal.SIGTERM, None)
                return SimpleNamespace(returncode=0, stdout='owned-id', stderr='')
            with patch('subprocess.run', side_effect=dispatch):
                with self.assertRaises(VerificationCancelled) as error:
                    owner._docker('create')
                self.assertTrue(error.exception.dispatched)

    def test_cleanup_failure_remains_error_and_other_owners_are_attempted(self):
        from unittest.mock import patch

        from scripts.backend_test_resources import OwnedDockerService, ResourceError
        from scripts.verify_backend_create_recovery import verify
        from tests.test_backend_test_resources import RecoveryDaemon
        with tempfile.TemporaryDirectory() as directory:
            daemons = {}
            cancel = VerificationCancellation()
            def transport(owner, *args, **kwargs):
                daemon = daemons.setdefault(id(owner), RecoveryDaemon(owner))
                owner.cancellation.checkpoint(args[0])
                answer = daemon(*args, **kwargs)
                if args[0] == 'create':
                    cancel.receive(signal.SIGTERM, None)
                    daemon.volume_left = True
                owner.cancellation.checkpoint(args[0], dispatched=True)
                return answer
            with patch.object(OwnedDockerService, '_docker', transport):
                result = verify(Path(directory), ['redis'], {'redis':'owned-image'}, cancel)
                self.assertEqual(result['cleanup'], 'ERROR')
                self.assertEqual(result['reason'], 'cancelled')
                self.assertTrue(result['cleanup_errors'])
                for daemon in daemons.values():
                    if daemon.owner._private:
                        self.assertTrue(daemon.owner._private.root.exists())
                        daemon.volume_left = False
                        daemon.owner.close()

    def test_disabled_signal_handler_mutant_is_not_cleanup_success(self):
        mutant = CHILD.replace('with VerificationCancellation() as cancel:',
                               'with VerificationCancellation() as cancel:\n    signal.signal(signal.SIGTERM, signal.SIG_DFL)')
        with tempfile.TemporaryDirectory() as directory:
            process = subprocess.run([sys.executable, '-c', mutant, directory, 'info', str(int(signal.SIGTERM))],
                                     cwd=ROOT, capture_output=True, text=True, timeout=20)
            self.assertEqual(process.returncode, -signal.SIGTERM)
            self.assertFalse((Path(directory) / 'observed.json').exists())

    def test_command_timeout_keeps_original_error_and_pending_cancel(self):
        from unittest.mock import patch

        from scripts.backend_test_resources import OwnedDockerService
        with tempfile.TemporaryDirectory() as directory:
            cancel = VerificationCancellation()
            owner = OwnedDockerService('redis', Path(directory), cancel)
            def timeout(*args, **kwargs):
                cancel.receive(signal.SIGTERM, None)
                raise subprocess.TimeoutExpired('owned-cli', .01)
            with patch('subprocess.run', side_effect=timeout):
                with self.assertRaises(subprocess.TimeoutExpired):
                    owner._docker('info', timeout=.01)
            self.assertEqual(cancel.signum, signal.SIGTERM)

    def test_non_main_thread_installation_refused(self):
        errors = []
        def worker():
            try:
                with VerificationCancellation():
                    errors.append('unexpected')
            except RuntimeError as error:
                errors.append(str(error))
        thread = threading.Thread(target=worker)
        thread.start()
        thread.join(5)
        self.assertFalse(thread.is_alive())
        self.assertEqual(errors, ['verification_signal_main_thread_required'])
