"""Cause-specific controls for owned resource admission; never touch developer services."""
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.acceptance_resources import OwnedWorkspace, ResourceError, safe_output

ROOT = Path(__file__).resolve().parents[1]


class TestAcceptanceOwnership(unittest.TestCase):
    def setUp(self):
        self.owner = OwnedWorkspace()
        self.addCleanup(self.cleanup)

    def cleanup(self):
        if not self.owner.closed:
            self.owner.close()

    def test_positive_allocation_and_exact_child_cleanup_preserves_external_process(self):
        self.owner.work = self.owner.root
        sentinel = subprocess.Popen([sys.executable, '-c', 'import time;time.sleep(60)'])
        self.addCleanup(sentinel.wait)
        self.addCleanup(sentinel.terminate)
        child = self.owner.spawn([sys.executable, '-c', 'import time;time.sleep(60)'])
        self.owner.close()
        self.assertIsNotNone(child.poll())
        self.assertIsNone(sentinel.poll())
        self.assertFalse(self.owner.root.exists())
        self.assertEqual(self.owner.events[0], 'cleanup_registered')

    def test_marker_missing_forged_symlink_and_hardlink_refused_before_spawn(self):
        original = self.owner.marker.read_text()
        for mutation in ('missing', 'forged', 'symlink', 'hardlink'):
            with self.subTest(mutation=mutation), tempfile.TemporaryDirectory() as temp:
                target = Path(temp) / 'external'
                target.write_text(original)
                self.owner.marker.unlink()
                if mutation == 'forged':
                    self.owner.marker.write_text('different')
                elif mutation == 'symlink':
                    self.owner.marker.symlink_to(target)
                elif mutation == 'hardlink':
                    os.link(target, self.owner.marker)
                with patch('scripts.acceptance_resources.subprocess.Popen') as create:
                    with self.assertRaisesRegex(ResourceError, 'marker'):
                        self.owner.spawn(['must-not-run'])
                    create.assert_not_called()
                self.assertEqual(target.read_text(), original)
                if self.owner.marker.exists() or self.owner.marker.is_symlink():
                    self.owner.marker.unlink()
                self.owner.marker.write_text(original)

    def test_unknown_child_never_signalled(self):
        with patch('subprocess.Popen') as fake:
            with self.assertRaisesRegex(ResourceError, 'child_not_owned'):
                self.owner.stop(fake)
            fake.terminate.assert_not_called()

    def test_recursive_links_block_removal_without_touching_target(self):
        with tempfile.TemporaryDirectory() as folder:
            external = Path(folder) / 'precious'
            external.write_text('keep')
            link = self.owner.root / 'link'
            link.symlink_to(external)
            with self.assertRaisesRegex(ResourceError, 'identity_error'):
                self.owner.close()
            self.assertEqual(external.read_text(), 'keep')
            link.unlink()

    def test_inode_replacement_refused(self):
        old = self.owner.root.with_name(self.owner.root.name + '-original')
        self.owner.root.rename(old)
        self.owner.root.mkdir()
        try:
            with self.assertRaisesRegex(ResourceError, 'identity_changed'):
                self.owner.verify()
        finally:
            self.owner.root.rmdir()
            old.rename(self.owner.root)

    def test_output_admission_before_creation(self):
        for path in (ROOT, ROOT / 'datas/new-result', ROOT / 'doc/new-result', ROOT / 'app/new-result'):
            with self.assertRaisesRegex(ResourceError, 'protected'):
                safe_output(path, ROOT)
        with tempfile.TemporaryDirectory() as folder:
            parent = Path(folder).resolve()
            (parent / 'linked').symlink_to(ROOT, target_is_directory=True)
            with self.assertRaisesRegex(ResourceError, 'symlink'):
                safe_output(parent / 'linked/new', ROOT)
            (parent / 'nonempty').mkdir()
            (parent / 'nonempty/keep').write_text('keep')
            with self.assertRaisesRegex(ResourceError, 'not_empty'):
                safe_output(parent / 'nonempty', ROOT)

    def test_private_snapshot_excludes_runtime_and_detects_source_drift(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)
            (source / 'app').mkdir()
            (source / 'app/__init__.py').write_text('original')
            (source / 'datas').mkdir()
            (source / 'datas/job_log.sqlite').write_text('private')
            (source / 'conf.ini').write_text('secret')
            (source / '.venv-py311').mkdir()
            work = self.owner.snapshot(source)
            self.assertFalse((work / 'conf.ini').exists())
            self.assertFalse((work / 'datas/job_log.sqlite').exists())
            self.assertFalse((work / '.venv-py311').exists())
            (source / 'app/__init__.py').write_text('changed')
            with self.assertRaisesRegex(ResourceError, 'source_changed'):
                self.owner.verify_source()
            self.assertEqual((work / 'app/__init__.py').read_text(), 'original')

    def test_source_symlink_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder)
            (source / 'app').mkdir()
            (source / 'app/linked').symlink_to(ROOT, target_is_directory=True)
            with self.assertRaisesRegex(ResourceError, 'source_symlink'):
                self.owner.snapshot(source)


class TestOwnedChildLogs(unittest.TestCase):
    def test_creation_receipt_precedes_effect_and_exports_without_secrets(self):
        owner = OwnedWorkspace()
        self.addCleanup(owner.close)
        owner.work = owner.root
        token = 'fixture-secret-not-in-journal'
        owner.secrets.append(token)
        original = subprocess.Popen
        def create(*args, **kwargs):
            events = [json.loads(line)['event'] for line in (owner.root / 'ownership-journal.jsonl').read_text().splitlines()]
            self.assertEqual(events[-1], 'child_planned')
            return original(*args, **kwargs)
        with patch('scripts.acceptance_resources.subprocess.Popen', side_effect=create):
            child = owner.spawn([sys.executable, '-c', 'print("%s")' % token])
        child.wait(timeout=5)
        with tempfile.TemporaryDirectory() as output:
            owner.close(evidence=output)
            value = (Path(output) / 'ownership-journal.jsonl').read_text()
            self.assertNotIn(token, value)
            rows = [json.loads(line) for line in value.splitlines()]
            self.assertEqual(rows[-1]['event'], 'workspace_cleanup_intent')
            self.assertTrue(any(row['event'] == 'child_created' and row['pid'] == child.pid for row in rows))

    def test_journal_error_still_stops_only_registered_child(self):
        owner = OwnedWorkspace()
        self.addCleanup(owner.close)
        owner.work = owner.root
        child = owner.spawn([sys.executable, '-c', 'import time;time.sleep(30)'])
        with patch.object(owner, 'record', side_effect=OSError('controlled_journal_error')):
            with self.assertRaisesRegex(ResourceError, '^child_journal_failed$'):
                owner.stop(child)
        self.assertIsNotNone(child.poll())

    def test_registered_child_receives_int_and_term_without_pid_change(self):
        for number in (signal.SIGINT, signal.SIGTERM):
            with self.subTest(signal=number):
                owner = OwnedWorkspace()
                try:
                    owner.work = owner.root
                    code = ('import os,signal,sys,time;'
                            'signal.signal(signal.SIGINT,lambda n,f:sys.exit(128+n));'
                            'signal.signal(signal.SIGTERM,lambda n,f:sys.exit(128+n));'
                            'print(os.getpid(),flush=True);time.sleep(30)')
                    child = owner.spawn([sys.executable, '-u', '-c', code])
                    path = owner.children[0]['logs'][0]
                    deadline = time.monotonic() + 5
                    while not path.read_text().strip():
                        self.assertLess(time.monotonic(), deadline)
                        time.sleep(.01)
                    self.assertEqual(int(path.read_text()), child.pid)
                    child.send_signal(number)
                    self.assertEqual(child.wait(timeout=5), 128 + number)
                finally:
                    owner.close()

    def test_redacted_before_persistence_and_exported_before_cleanup(self):
        owner = OwnedWorkspace()
        self.addCleanup(owner.close)
        owner.work = owner.root
        secret, env_secret = 'registered-fixture-private-value', 'environment-fixture-private-value'
        owner.secrets.append(secret)
        code = ('import os,sys,time;sys.stdout.write("registered-fixture-");sys.stdout.flush();'
                'time.sleep(.02);print("private-value",flush=True);'
                'print(os.environ["SECRET_KEY"],file=sys.stderr,flush=True);time.sleep(30)')
        child = owner.spawn([sys.executable, '-u', '-c', code], {'SECRET_KEY': env_secret})
        deadline = time.monotonic() + 5
        logs = owner.children[0]['logs']
        while not all(p.read_text() for p in logs):
            self.assertLess(time.monotonic(), deadline)
            time.sleep(.01)
        self.assertIsNone(child.poll())
        for path in logs:
            self.assertNotIn(secret, path.read_text())
            self.assertNotIn(env_secret, path.read_text())
            self.assertIn('<redacted>', path.read_text())
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        with tempfile.TemporaryDirectory() as output:
            owner.close(evidence=output)
            self.assertFalse(owner.root.exists())
            self.assertEqual(len(list((Path(output) / 'child-logs').glob('*.log'))), 2)
        self.assertIsNotNone(child.poll())

    def test_failed_popen_closes_log_handles_and_preserves_original_error(self):
        owner = OwnedWorkspace()
        self.addCleanup(owner.close)
        owner.work = owner.root
        streams = []
        original = os.fdopen
        def track(*args, **kwargs):
            stream = original(*args, **kwargs)
            streams.append(stream)
            return stream
        with patch('scripts.acceptance_resources.os.fdopen', side_effect=track), patch(
            'scripts.acceptance_resources.subprocess.Popen', side_effect=OSError('controlled_spawn_error'),
        ):
            with self.assertRaisesRegex(OSError, 'controlled_spawn_error'):
                owner.spawn(['never-created'])
        self.assertTrue(all(stream.closed for stream in streams))
        self.assertIsNone(owner.children[0]['child'])


if __name__ == '__main__':
    unittest.main()
