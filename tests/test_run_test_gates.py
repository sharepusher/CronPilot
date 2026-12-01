"""Gate decision calibration, not browser E2E or reviewed-baseline acceptance."""
import contextlib
import hashlib
import importlib.util
import io
import json
import platform
import shutil
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import run_test_gates as gates
from scripts import verify_test_governance_browser as browser
from scripts import verify_visual_gate as visual
from scripts import visual_baseline_contract as baseline


class TestRequiredGateResults(unittest.TestCase):
    def test_only_complete_unique_pass_is_accepted(self):
        good = {'status': 'PASS', 'expected_scenes': ['a', 'b'], 'completed_scenes': ['b', 'a'], 'skipped': 0}
        gates.validate_result(good, ['a', 'b'])
        for change in ({'status': 'SKIP'}, {'status': 'NOT_RUN'}, {'status': 'ERROR'}, {'skipped': 1},
                       {'completed_scenes': ['a']}, {'completed_scenes': ['a', 'a']},
                       {'expected_scenes': ['a']}, {'completed_scenes': ['a', 'b', 'extra']}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                gates.validate_result(dict(good, **change), ['a', 'b'])
        with self.assertRaisesRegex(ValueError, 'empty_or_duplicate'):
            gates.validate_result(good, [])

    def test_current_catalog_discovers_every_js_file_and_all_http_methods_without_import(self):
        matrix = gates.catalog()
        self.assertEqual(matrix['js'], [str(p.relative_to(gates.ROOT)) for p in sorted((gates.ROOT / 'tests/js').glob('*.cjs'))])
        self.assertEqual(len(matrix['http']), 11)
        self.assertEqual(len(matrix['browser']), 14)

    def test_missing_tool_is_not_pass(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(gates.subprocess, 'run', side_effect=FileNotFoundError):
            result = gates.execute('js', Path(temp) / 'js', ['case.cjs'], Path(temp), None)
        self.assertEqual((result['status'], result['reason']), ('NOT_RUN', 'required_tool_or_result_missing'))

    def test_empty_js_set_is_error(self):
        with tempfile.TemporaryDirectory() as temp:
            result = gates.execute('js', Path(temp) / 'js', [], Path(temp), None)
        self.assertEqual((result['status'], result['reason']), ('ERROR', 'required_scene_set_empty_or_duplicate'))

    @unittest.skipUnless(shutil.which('node'), 'Node required for real production-JS mutation control')
    def test_real_production_js_mutation_makes_command_fail(self):
        # Original suite imports the actual production module; mutate only a private copy.
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ('tests/js/test_request_trace.cjs', 'app/static/js/request-trace.js'):
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(gates.ROOT / name, target)
            with patch.object(gates, 'ROOT', root):
                good = gates.execute('js', root / 'good', ['tests/js/test_request_trace.cjs'], root, None)
                self.assertEqual(good['status'], 'PASS')
                (root / 'app/static/js/request-trace.js').write_text('throw new Error("calibration-production-js-broken");')
                bad = gates.execute('js', root / 'bad', ['tests/js/test_request_trace.cjs'], root, None)
                self.assertEqual((bad['status'], bad['reason']), ('FAIL', 'command_nonzero'))
                self.assertIn('calibration-production-js-broken', (root / 'bad/command-0.log').read_text())

    def test_source_change_blocks_otherwise_passing_gates(self):
        before = {'source_sha256': {'a': 'before'}, 'head': 'head'}
        after = {'source_sha256': {'a': 'after'}, 'head': 'head'}
        with tempfile.TemporaryDirectory() as temp, patch.object(gates, 'inspect_environment', side_effect=[before, after]), \
                patch.object(gates, 'execute', return_value={'status': 'PASS'}), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(gates.main(['--gates', 'js', '--output-dir', temp]), 1)
            result = json.loads((Path(temp) / 'run-manifest.json').read_text())
            self.assertEqual((result['status'], result['reason']), ('ERROR', 'source_changed_during_run'))

    def test_missing_child_scene_blocks_zero_exit(self):
        with tempfile.TemporaryDirectory() as temp:
            def command(*args, **kwargs):
                child = Path(temp) / 'http/evidence'
                child.mkdir()
                (child / 'result.json').write_text(json.dumps({'status': 'PASS', 'expected_scenes': ['a', 'b'],
                                                              'completed_scenes': ['a']}))
                return types.SimpleNamespace(returncode=0)
            with patch.object(gates.subprocess, 'run', side_effect=command):
                result = gates.execute('http', Path(temp) / 'http', ['a', 'b'], Path(temp), None)
            self.assertEqual((result['status'], result['reason']), ('ERROR', 'required_scene_set_incomplete'))

    def test_missing_baseline_remains_not_run_and_nonzero(self):
        with tempfile.TemporaryDirectory() as temp:
            result = gates.execute('visual', Path(temp) / 'gate', ['dashboard'], Path(temp) / 'absent', None)
            self.assertEqual((result['status'], result['reason']), ('NOT_RUN', 'visual_baseline_review_missing'))
            self.assertNotEqual(result['exit_code'], 0)

    def test_candidate_evidence_does_not_turn_clean_source_dirty(self):
        matrix = gates.catalog()
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'app').mkdir()
            (root / 'app/__init__.py').write_text('raise RuntimeError("not imported")')
            (root / 'conf.ci.ini').write_text('[default]\n')
            for args in (['init', '-q'], ['add', '.'], ['-c', 'user.name=Test', '-c',
                         'user.email=test@example.invalid', 'commit', '-qm', 'owned-control']):
                subprocess.run(['git', *args], cwd=root, check=True, capture_output=True)
            def capture(output, *args, **kwargs):
                output.mkdir()
                (output / 'review.json').write_text('{}')
            with patch.object(gates, 'ROOT', root), patch.object(gates, 'catalog', return_value=matrix), \
                    patch.object(browser, 'run', side_effect=capture), contextlib.redirect_stdout(io.StringIO()):
                output = root / 'artifacts/candidate'
                self.assertEqual(gates.main(['--candidate', '--output-dir', str(output)]), 0)
            review = json.loads((output / 'candidate/review.json').read_text())
            self.assertIs(review['source_dirty'], False)
            self.assertTrue(review['source_sha256'])

    def test_existing_visual_evidence_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)
            original = output / 'result.json'
            original.write_text('preserved prior result')
            with patch.object(sys, 'argv', ['verify_visual_gate.py', '--output-dir', temp,
                                           '--baseline-dir', str(output / 'absent')]), \
                    self.assertRaisesRegex(ValueError, 'evidence_directory_not_empty'):
                visual.main()
            self.assertEqual(original.read_text(), 'preserved prior result')

    def test_raw_test_outputs_cannot_pollute_documentation_tree(self):
        output = gates.ROOT / 'doc/qa/evidence/forbidden-raw-control'
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()):
            gates.main(['--gates', 'js', '--output-dir', str(output)])
        self.assertFalse(output.exists())


class TestApprovedBaseline(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.patch = patch.object(baseline, 'PAGES', [('dashboard', '/')])
        self.patch.start()
        self.addCleanup(self.patch.stop)
        image = self.root / 'dashboard.png'
        image.write_bytes(b'explicit-synthetic-calibration-image')
        self.review = {'status': 'APPROVED', 'reviewer': 'synthetic-control-only', 'review_reference': 'control://fixture',
                       'source_head': '1' * 40, 'source_dirty': False, 'source_sha256': {'app/source.py': '0' * 64},
                       'browser_version': 'fixture-browser', 'playwright_version': 'fixture-pw',
                       'platform': platform.system().lower(), 'viewport': [1280, 900],
                       'observations': [{'scene': 'dashboard', 'http_status': 200, 'status': 'PASS',
                                         'sha256': hashlib.sha256(image.read_bytes()).hexdigest()}]}
        self.save()

    def save(self):
        self.review.setdefault('source_snapshot_sha256', baseline.snapshot_digest(self.review['source_sha256']))
        (self.root / 'review.json').write_text(json.dumps(self.review))

    def test_dirty_source_or_changed_snapshot_cannot_be_approved(self):
        self.review['source_dirty'] = True
        self.save()
        with self.assertRaisesRegex(ValueError, 'source_snapshot_invalid'):
            baseline.validate_baseline(self.root)
        self.review['source_dirty'] = False
        self.review['source_sha256']['app/source.py'] = '2' * 64
        self.save()
        with self.assertRaisesRegex(ValueError, 'source_snapshot_invalid'):
            baseline.validate_baseline(self.root)

    def test_mutable_or_missing_ref_cannot_select_baseline(self):
        self.assertEqual(baseline.require_baseline_ref('1' * 40), '1' * 40)
        for value in ('', None, 'main', 'refs/pull/1/head', '1' * 39, 'G' * 40):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, 'ref_missing_or_invalid'):
                baseline.require_baseline_ref(value)

    def test_reviewed_positive_control(self):
        self.assertEqual(baseline.validate_baseline(self.root, 'fixture-browser')['reviewer'], 'synthetic-control-only')

    def test_missing_review_or_candidate_never_approved(self):
        (self.root / 'review.json').unlink()
        with self.assertRaisesRegex(ValueError, 'review_missing'):
            baseline.validate_baseline(self.root)
        self.review['status'] = 'CANDIDATE'
        self.save()
        with self.assertRaisesRegex(ValueError, 'not_approved'):
            baseline.validate_baseline(self.root)

    def test_missing_or_changed_image_is_failure(self):
        image = self.root / 'dashboard.png'
        image.write_bytes(b'tampered')
        with self.assertRaisesRegex(ValueError, 'hash_mismatch'):
            baseline.validate_baseline(self.root)
        image.unlink()
        with self.assertRaisesRegex(ValueError, 'image_missing'):
            baseline.validate_baseline(self.root)

    def test_environment_browser_and_partial_matrix_fail_independently(self):
        with self.assertRaisesRegex(ValueError, 'browser_mismatch'):
            baseline.validate_baseline(self.root, 'other-browser')
        self.review['platform'] = 'other-platform'
        self.save()
        with self.assertRaisesRegex(ValueError, 'environment_mismatch'):
            baseline.validate_baseline(self.root)
        self.review['platform'] = platform.system().lower()
        self.review['observations'] = []
        self.save()
        with self.assertRaisesRegex(ValueError, 'scene_set_mismatch'):
            baseline.validate_baseline(self.root)

    def test_403_or_duplicate_baseline_is_not_valid(self):
        self.review['observations'][0]['http_status'] = 403
        self.save()
        with self.assertRaisesRegex(ValueError, 'image_missing_or_invalid'):
            baseline.validate_baseline(self.root)
        self.review['observations'][0]['http_status'] = 200
        self.review['observations'] *= 2
        self.save()
        with self.assertRaisesRegex(ValueError, 'scene_set_mismatch'):
            baseline.validate_baseline(self.root)


@unittest.skipUnless(importlib.util.find_spec('PIL'), 'Pillow required for real image-difference controls')
class TestVisualGateComparison(unittest.TestCase):
    # Exercise actual image differences; browser transport is a substitute.
    setUp = TestApprovedBaseline.setUp
    save = TestApprovedBaseline.save
    def test_positive_then_pixel_regression_fails_without_mutating_baseline(self):
        from PIL import Image
        source = self.root / 'dashboard.png'
        Image.new('RGB', (10, 10), 'white').save(source)
        self.review['observations'][0]['sha256'] = hashlib.sha256(source.read_bytes()).hexdigest()
        self.save()
        preserved = source.read_bytes()
        def capture(output, executable, candidate):
            output.mkdir()
            Image.new('RGB', (10, 10), color[0]).save(output / 'dashboard.png')
            result = {'status': 'PASS', 'expected_scenes': ['dashboard'], 'completed_scenes': ['dashboard'],
                      'browser_version': 'fixture-browser', 'playwright_version': 'fixture-pw'}
            (output / 'result.json').write_text(json.dumps(result))
        color = ['white']
        with tempfile.TemporaryDirectory() as current, patch.object(visual, 'run', side_effect=capture):
            self.assertTrue(visual.verify(Path(current) / 'positive', self.root))
            color[0] = 'black'
            self.assertFalse(visual.verify(Path(current) / 'negative', self.root))
        self.assertEqual(source.read_bytes(), preserved)


class TestCsrfDenialCalibration(unittest.TestCase):
    def test_wrong_denial_and_403_cannot_satisfy_csrf(self):
        import os
        with patch.dict(os.environ, {'SKIP_INTEGRATION': '1'}):
            from tests import test_csrf_integration as csrf
        for status, body in ((403, {'errcode': 1, 'errmsg': '权限不足'}),
                             (200, {'errcode': 1, 'errmsg': '岗位类型为必填项'}),
                             (200, {'errcode': False, 'errmsg': 'CSRF 校验失败，请刷新页面重试'})):
            with self.subTest(status=status, body=body), self.assertRaises(AssertionError):
                csrf._assert_csrf_rejected(self, types.SimpleNamespace(status_code=status, json=lambda: body))
        csrf._assert_csrf_rejected(self, types.SimpleNamespace(status_code=200, json=lambda: {
            'errcode': 1, 'errmsg': 'CSRF 校验失败，请刷新页面重试'}))
