"""Real guard causality and CLI semantics; no app, database or scheduler imports."""
import copy
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import verify_request_id_evidence as guard

ROOT = Path(__file__).resolve().parents[1]


def fixture():
    return ([{'id': 'caller-a'}, {'id': 'caller-b'}],
            [{'id': value, 'batch': 'B3', 'context_owner': 'action', 'target': '/fixture',
              'review_status': 'reviewed'} for value in ('caller-a', 'caller-b')],
            {'app/example.py': 'a' * 64}, {'app/example.py': 'a' * 64})


class TestEvidenceGuards(unittest.TestCase):
    def test_valid_control_and_actual_three_negative_cases(self):
        data = fixture()
        before = copy.deepcopy(data)
        self.assertEqual(guard.run_guard_suite(data),
                         ['missing_caller', 'missing_batch', 'wrong_source_hash'])
        self.assertEqual(data, before)

    def test_missing_caller_reason_and_subject(self):
        data = fixture()
        data[1].pop()
        with self.assertRaises(guard.GuardFailure) as caught:
            guard.verify_guards(data)
        self.assertEqual((caught.exception.reason, caught.exception.subject), ('caller_set', 'caller-b'))

    def test_missing_batch_reason_and_subject(self):
        data = fixture()
        data[1][0]['batch'] = '  '
        with self.assertRaises(guard.GuardFailure) as caught:
            guard.verify_guards(data)
        self.assertEqual((caught.exception.reason, caught.exception.subject), ('batch_missing', 'caller-a'))

    def test_wrong_source_hash_reason_and_subject(self):
        data = fixture()
        data[2]['app/example.py'] = 'b' * 64
        with self.assertRaises(guard.GuardFailure) as caught:
            guard.verify_guards(data)
        self.assertEqual((caught.exception.reason, caught.exception.subject), ('source_hash', 'app/example.py'))

    def test_noop_cannot_be_rejected_negative(self):
        guard.verify_guards(fixture())
        with self.assertRaises(guard.GuardFailure) as caught:
            guard.expect_rejection(fixture(), lambda value: None, 'caller_set', 'caller-b')
        self.assertEqual(caught.exception.reason, 'mutation_not_applied')

    def test_wrong_reason_does_not_pass(self):
        with self.assertRaises(guard.GuardFailure) as caught:
            guard.expect_rejection(fixture(), lambda value: value[1][0].update(batch=''),
                                   'caller_set', 'caller-a')
        self.assertEqual(caught.exception.reason, 'negative_wrong_reason')

    def test_right_reason_wrong_target_does_not_pass(self):
        with self.assertRaises(guard.GuardFailure) as caught:
            guard.expect_rejection(fixture(), lambda value: value[1].pop(), 'caller_set', 'caller-a')
        self.assertEqual(caught.exception.reason, 'negative_wrong_reason')

    def test_unrelated_assertion_or_runtime_error_not_counted(self):
        for error in (AssertionError('unrelated'), RuntimeError('unrelated')):
            with self.subTest(error=type(error).__name__), self.assertRaises(type(error)):
                guard.expect_rejection(fixture(), lambda value: value[1].pop(),
                                       'caller_set', 'caller-b', validator=lambda value: self.raise_error(error))

    @staticmethod
    def raise_error(error):
        raise error

    def test_invalid_positive_control_stops_before_negatives(self):
        data = fixture()
        data[1][0]['batch'] = ''
        with patch.object(guard, 'expect_rejection') as negative:
            with self.assertRaises(guard.GuardFailure) as caught:
                guard.run_guard_suite(data)
        self.assertEqual(caught.exception.reason, 'batch_missing')
        negative.assert_not_called()

    def test_disabling_real_caller_guard_is_detected(self):
        with patch.object(guard, 'check_callers', return_value=None):
            with self.assertRaises(guard.GuardFailure) as caught:
                guard.run_guard_suite(fixture())
        self.assertEqual(caught.exception.reason, 'negative_not_rejected')

    def test_disabling_real_hash_guard_is_detected(self):
        with patch.object(guard, 'check_source_hashes', return_value=None):
            with self.assertRaises(guard.GuardFailure) as caught:
                guard.run_guard_suite(fixture())
        self.assertEqual(caught.exception.reason, 'negative_not_rejected')

    def test_duplicate_and_metadata_rejections(self):
        data = fixture()
        data[1].append(copy.deepcopy(data[1][0]))
        with self.assertRaises(guard.GuardFailure) as caught:
            guard.verify_guards(data)
        self.assertEqual(caught.exception.reason, 'caller_duplicate')
        data = fixture()
        data[1][0]['context_owner'] = ''
        with self.assertRaises(guard.GuardFailure) as caught:
            guard.verify_guards(data)
        self.assertEqual(caught.exception.reason, 'caller_metadata')


class TestEvidenceCli(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='cronpilot-guard-cli-')
        self.addCleanup(self.temporary.cleanup)
        self.directory = Path(self.temporary.name)
        patch_text = b'fixture patch'
        (self.directory / 'tracked-working-tree.patch').write_bytes(patch_text)
        # A real tracked Git object, not a mocked source-hash implementation.
        name = 'app/__init__.py'
        head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
        blob = subprocess.check_output(['git', 'show', head + ':' + name], cwd=ROOT)
        self.write('worktree-baseline.json', {'head': head, 'source_sha256': {name: hashlib.sha256(blob).hexdigest()},
                                             'tracked_patch_sha256': hashlib.sha256(patch_text).hexdigest()})
        data = fixture()
        self.write('browser-candidates.json', {'rows': data[0]})
        self.write('caller-contracts.json', {'rows': data[1]})

    def write(self, name, data):
        (self.directory / name).write_text(json.dumps(data))

    def invoke(self, optimized=False, extra=()):
        env = dict(os.environ)
        env.pop('PYTHONOPTIMIZE', None)
        command = [sys.executable, '-B'] + (['-O'] if optimized else []) + [
            str(ROOT / 'scripts/verify_request_id_evidence.py'), '--evidence-dir', str(self.directory),
        ] + list(extra)
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, env=env)
        self.assertEqual(result.stderr, '')
        return result.returncode, json.loads(result.stdout)

    def test_real_cli_positive_under_normal_and_optimized_python(self):
        for optimized in (False, True):
            with self.subTest(optimized=optimized):
                status, row = self.invoke(optimized)
                self.assertEqual((status, row['status'], row['positive_control']), (0, 'PASS', 'PASS'))
                self.assertEqual(len(row['negative_cases']), 3)

    def test_real_cli_bad_input_rejected_in_both_modes(self):
        data = fixture()
        data[1][0]['batch'] = ''
        self.write('caller-contracts.json', {'rows': data[1]})
        for optimized in (False, True):
            with self.subTest(optimized=optimized):
                status, row = self.invoke(optimized)
                self.assertEqual((status, row['status'], row['reason']), (1, 'FAIL', 'batch_missing'))
                self.assertNotIn('negative_cases', row)

    def test_environment_mismatch_is_nonzero_not_run_in_both_modes(self):
        for optimized in (False, True):
            with self.subTest(optimized=optimized):
                status, row = self.invoke(optimized, ('--source-tree', str(ROOT)))
                self.assertEqual((status, row['status'], row['reason']), (2, 'NOT_RUN', 'environment_mismatch'))
                self.assertEqual(row['negative_suite'], 'not_run')
                self.assertNotIn('negative_cases', row)

    def test_missing_or_broken_input_is_error(self):
        (self.directory / 'caller-contracts.json').write_text('{invalid')
        status, row = self.invoke()
        self.assertEqual((status, row['status'], row['reason']), (2, 'ERROR', 'checker_error'))
        self.assertNotIn('negative_cases', row)

    def test_matching_strict_source_then_missing_config_is_not_run(self):
        tree = self.directory / 'source-tree'
        tree.mkdir()
        work = json.loads((self.directory / 'worktree-baseline.json').read_text())
        for name in ('app/__init__.py', 'config.py', 'configs.py'):
            blob = subprocess.check_output(['git', 'show', work['head'] + ':' + name], cwd=ROOT)
            target = tree / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(blob)
            work['source_sha256'][name] = hashlib.sha256(blob).hexdigest()
        self.write('worktree-baseline.json', work)
        for optimized in (False, True):
            status, row = self.invoke(optimized, ('--source-tree', str(tree)))
            self.assertEqual((status, row['status']), (0, 'PASS'))
            self.assertTrue(row['strict_source_tree_checked'])
        (tree / 'config.py').rename(tree / 'config.py.missing-fixture')
        for optimized in (False, True):
            status, row = self.invoke(optimized, ('--source-tree', str(tree)))
            self.assertEqual((status, row['status'], row['negative_suite']), (2, 'NOT_RUN', 'not_run'))

    def test_patch_integrity_failure_is_not_negative_success(self):
        (self.directory / 'tracked-working-tree.patch').write_bytes(b'changed')
        status, row = self.invoke()
        self.assertEqual((status, row['status'], row['reason']), (1, 'FAIL', 'patch_checksum'))
