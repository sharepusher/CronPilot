"""Cause-specific preflight checks: metadata only, no application fixture or network."""
import contextlib
import importlib.metadata
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import test_preflight as preflight


class TestTestPreflight(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name) / 'repository'
        (self.root / 'app').mkdir(parents=True)
        (self.root / 'app/__init__.py').write_text("raise RuntimeError('must_not_import_app')\n")
        (self.root / 'conf.ci.ini').write_text('[default]\n')
        for arguments in (
            ['init', '-q'], ['add', 'app/__init__.py', 'conf.ci.ini'],
            ['-c', 'user.name=Test', '-c', 'user.email=test@example.invalid', 'commit', '-qm', 'fixture'],
        ):
            subprocess.run(['git', *arguments], cwd=self.root, check=True, capture_output=True)

    def invoke(self, **kwargs):
        output = Path(self.directory.name) / 'output'
        with contextlib.redirect_stdout(io.StringIO()):
            status = preflight.main(['--root', str(self.root), '--output-dir', str(output)])
        return status, json.loads((output / 'run-manifest.json').read_text())

    def test_positive_metadata_does_not_import_application_or_claim_tests_ran(self):
        status, manifest = self.invoke()
        self.assertEqual(status, 0)
        self.assertEqual(manifest['status'], 'PASS')
        self.assertEqual(manifest['tests'], {'executed': 0, 'status': 'NOT_RUN'})
        self.assertFalse(manifest['resource_targets_verified'])
        self.assertIn('app/__init__.py', manifest['environment']['source_sha256'])
        self.assertIn('conf.ci.ini', manifest['environment']['source_sha256'])

    def test_missing_dependency_is_nonzero_not_run_with_matching_reason(self):
        with patch.object(preflight.importlib.metadata, 'version',
                          side_effect=importlib.metadata.PackageNotFoundError('Flask')):
            status, manifest = self.invoke()
        self.assertEqual((status, manifest['status'], manifest['reason']),
                         (2, 'NOT_RUN', 'installed_dependency_missing:Flask'))

    def test_missing_git_object_never_becomes_pass(self):
        with patch.object(preflight, '_git', side_effect=preflight.PreflightError('git_metadata_unavailable')):
            status, manifest = self.invoke()
        self.assertEqual((status, manifest['status'], manifest['reason']),
                         (2, 'NOT_RUN', 'git_metadata_unavailable'))

    def test_unrelated_exception_is_error_and_does_not_disclose_secret(self):
        with patch.object(preflight, 'inspect_environment', side_effect=RuntimeError('SENSITIVE_TEST_SECRET')):
            status, manifest = self.invoke()
        self.assertEqual((status, manifest['status']), (2, 'ERROR'))
        self.assertNotIn('SENSITIVE_TEST_SECRET', json.dumps(manifest))

    def test_nonempty_evidence_directory_is_never_overwritten(self):
        output = Path(self.directory.name) / 'output'
        output.mkdir()
        sentinel = output / 'run-manifest.json'
        sentinel.write_text('original')
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(preflight.main(['--root', str(self.root), '--output-dir', str(output)]), 2)
        self.assertEqual(sentinel.read_text(), 'original')

    def test_changed_source_changes_fingerprint_without_loading_it(self):
        first = preflight.inspect_environment(self.root)
        (self.root / 'app/__init__.py').write_text("raise RuntimeError('new_fixture_source')\n")
        second = preflight.inspect_environment(self.root)
        self.assertNotEqual(first['source_sha256'], second['source_sha256'])
        self.assertTrue(second['dirty'])

    def test_shell_bytes_and_execution_modes_are_recorded(self):
        scripts = self.root / 'scripts'
        scripts.mkdir()
        shell = scripts / 'owned.sh'
        shell.write_text('#!/bin/sh\nexit 0\n')
        shell.chmod(0o644)
        first = preflight.inspect_environment(self.root)
        shell.chmod(0o755)
        second = preflight.inspect_environment(self.root)
        self.assertIn('scripts/owned.sh', first['source_sha256'])
        self.assertEqual(first['source_sha256'], second['source_sha256'])
        self.assertEqual(first['source_modes']['scripts/owned.sh'], 0o644)
        self.assertEqual(second['source_modes']['scripts/owned.sh'], 0o755)

    def test_css_and_svg_inputs_are_fingerprinted(self):
        static = self.root / 'app/static'
        static.mkdir()
        css, svg = static / 'owned.css', static / 'owned.svg'
        css.write_text('body { color: CanvasText; }')
        svg.write_text('<svg/>')
        first = preflight.inspect_environment(self.root)
        css.write_text('body { color: Canvas; }')
        second = preflight.inspect_environment(self.root)
        self.assertNotEqual(first['source_sha256']['app/static/owned.css'],
                            second['source_sha256']['app/static/owned.css'])
        self.assertIn('app/static/owned.svg', second['source_sha256'])

    def test_git_reads_preserve_index_and_cannot_open_transport_even_if_config_allows_it(self):
        index = self.root / '.git/index'
        before = index.read_bytes()
        preflight.inspect_environment(self.root)
        self.assertEqual(index.read_bytes(), before)
        with self.assertRaisesRegex(preflight.PreflightError, '^git_metadata_unavailable$'):
            preflight._git(self.root, '-c', 'protocol.file.allow=always',
                           'ls-remote', str(self.root))
