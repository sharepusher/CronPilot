"""Calibrate the actual smoke and visual validators with specific bad inputs.

Browser objects below are transport substitutes, not browser E2E evidence.
"""
import contextlib
import importlib.util
import io
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts import capture_visual_baseline as capture
from scripts import compare_visual_regression as compare
from scripts import smoke_routes


class TestSmokeResultContract(unittest.TestCase):
    def test_required_marker_rejects_empty_or_wrong_body(self):
        for body in ('', None, 'an unrelated error page'):
            with self.subTest(body=body):
                self.assertFalse(smoke_routes._check_result(
                    200, (200,), body, 'business-marker', 'probe', False,
                )[0])

    def test_valid_content_and_status_are_both_required(self):
        for status in (302, 403, 500):
            with self.subTest(status=status):
                self.assertFalse(smoke_routes._check_result(
                    status, (200,), 'business-marker', 'business-marker', 'probe', False,
                )[0])
        self.assertTrue(smoke_routes._check_result(
            200, (200,), 'business-marker', 'business-marker', 'probe', False,
        )[0])
        self.assertTrue(smoke_routes._check_result(200, (200,), '', None, 'status-only', False)[0])


class Locator:
    def __init__(self, text='fixture-user', visible=True):
        self.text, self.visible = text, visible

    def wait_for(self, **_):
        if not self.visible:
            raise RuntimeError('fixture_missing_page_marker')

    def inner_text(self):
        return self.text


class Page:
    def __init__(self, broken=None):
        self.url = ''
        self.broken = broken
        self.captures = []

    def goto(self, url, **_):
        self.url = url
        if self.broken == 'partial' and not url.endswith('/'):
            raise RuntimeError('fixture_unavailable_page')
        if self.broken == 'redirect':
            self.url = 'https://elsewhere.invalid/rbac/login'
        return types.SimpleNamespace(status=403 if self.broken == 'forbidden' else 200)

    def locator(self, selector):
        headings = {'/': '任务中心', '/rbac/users': '用户管理'}
        text = headings.get(self.url[len('http://fixture.invalid'):], '任务中心')
        return Locator(text if 'h1' in selector else 'fixture-user', self.broken != 'marker')

    def screenshot(self, path, **_):
        self.captures.append(path)
        Path(path).write_bytes(b'fixture-image')


@contextlib.contextmanager
def browser_fixture(page):
    context = types.SimpleNamespace(add_cookies=lambda *a: None, new_page=lambda: page)
    browser = types.SimpleNamespace(new_context=lambda **kw: context, close=lambda: None)
    runtime = types.SimpleNamespace(chromium=types.SimpleNamespace(launch=lambda **kw: browser))
    runtime_manager = contextlib.nullcontext(runtime)
    api = types.SimpleNamespace(sync_playwright=lambda: runtime_manager)
    with patch.dict('sys.modules', {'playwright.sync_api': api}):
        yield


class TestVisualCaptureContract(unittest.TestCase):
    def run_capture(self, broken=None):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'baseline'
            target.mkdir()
            sentinel = target / 'dashboard.png'
            sentinel.write_bytes(b'reviewed-baseline')
            page = Page(broken)
            with browser_fixture(page), patch.object(capture, 'BASELINE_DIR', target), \
                    patch.object(capture, 'PAGES', [('dashboard', '/'), ('users', '/rbac/users')]), \
                    patch.object(capture, 'login'), contextlib.redirect_stdout(io.StringIO()):
                result = capture.capture_baseline('http://fixture.invalid')
            return result, sentinel.read_bytes(), page.captures

    def test_partial_capture_fails_without_overwriting_reviewed_baseline(self):
        result, image, _ = self.run_capture('partial')
        self.assertFalse(result)
        self.assertEqual(image, b'reviewed-baseline')

    def test_wrong_response_url_or_page_marker_is_not_a_screenshot_success(self):
        for broken in ('forbidden', 'redirect', 'marker'):
            with self.subTest(broken=broken):
                result, image, captures = self.run_capture(broken)
                self.assertFalse(result)
                self.assertEqual(image, b'reviewed-baseline')
                self.assertEqual(captures, [])

    def test_complete_valid_capture_publishes_all_images(self):
        result, image, captures = self.run_capture()
        self.assertTrue(result)
        self.assertEqual(image, b'fixture-image')
        self.assertEqual(len(captures), 2)

    def test_empty_matrix_is_not_a_success(self):
        with browser_fixture(Page()), patch.object(capture, 'PAGES', []), \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(capture.capture_baseline('http://fixture.invalid'))


class TestVisualComparisonContract(unittest.TestCase):
    def test_invalid_threshold_and_empty_matrix_fail_before_browser_launch(self):
        for threshold in (float('nan'), float('inf'), -1, 101):
            with self.subTest(threshold=threshold), contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(compare.run_comparison('http://fixture.invalid', Path('/unused'), threshold, False))
        with patch.object(compare, 'PAGES', []), contextlib.redirect_stdout(io.StringIO()):
            self.assertFalse(compare.run_comparison('http://fixture.invalid', Path('/unused'), 1, False))

    def test_missing_baseline_does_not_refresh_it_even_when_update_requested(self):
        with tempfile.TemporaryDirectory() as directory:
            baseline, current = Path(directory) / 'baseline', Path(directory) / 'current'
            baseline.mkdir()
            with browser_fixture(Page()), patch.object(compare, 'PAGES', [('dashboard', '/')]), \
                    patch.object(compare, 'CURRENT_DIR', current), patch.object(compare, 'login'), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertFalse(compare.run_comparison('http://fixture.invalid', baseline, 1, True))
            self.assertEqual(list(baseline.iterdir()), [])


class TestHttpAssertions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import os
        path = Path(__file__).resolve().parent / 'test_cron_ops_integration.py'
        spec = importlib.util.spec_from_file_location('http_contract_under_test', path)
        cls.ops = importlib.util.module_from_spec(spec)
        # Collect the assertion functions without probing or writing to an existing service.
        with patch.dict(os.environ, {'SKIP_INTEGRATION': '1'}):
            spec.loader.exec_module(cls.ops)

    def test_positive_cases_reject_403_and_business_errors(self):
        for cls, method in (
            (self.ops.TestRunNowIntegration, 'test_run_now_with_csrf_header_passes_csrf_check'),
            (self.ops.TestUpdateStatusIntegration, 'test_update_status_with_csrf_header_passes_csrf_check'),
        ):
            for status, code in ((403, 1), (200, 1), (200, '0'), (200, False)):
                with self.subTest(method=method, status=status, code=code):
                    response = types.SimpleNamespace(status_code=status, json=lambda: {'errcode': code})
                    case = cls(method)
                    case.session, case.task_id = object(), '1'
                    case.run_path, case.update_path = '/cron_run_now', '/update_status'
                    with patch.object(self.ops, '_csrf_post', return_value=response), \
                            self.assertRaises(AssertionError):
                        getattr(case, method)()

    def test_valid_success_is_accepted_and_wrong_denial_reason_is_rejected(self):
        response = types.SimpleNamespace(status_code=200, json=lambda: {'errcode': 0})
        self.ops._assert_success(self, response)
        response.json = lambda: {'errcode': 1, 'errmsg': '权限不足'}
        with self.assertRaises(AssertionError):
            self.ops._assert_csrf_rejection(self, response)


@unittest.skipUnless(importlib.util.find_spec('PIL'), 'Pillow required for real image-diff calibration')
class TestVisualImageContract(unittest.TestCase):
    def test_added_bottom_area_must_not_be_cropped_away(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as directory:
            a, b = Path(directory) / 'a.png', Path(directory) / 'b.png'
            Image.new('RGB', (10, 10), 'white').save(a)
            larger = Image.new('RGB', (10, 20), 'black')
            larger.paste(Image.new('RGB', (10, 10), 'white'), (0, 0))
            larger.save(b)
            with self.assertRaisesRegex(ValueError, 'image_dimensions_mismatch'):
                compare.pixel_diff_percent(a, b)

    def test_equal_and_different_pixels_remain_observable(self):
        from PIL import Image
        with tempfile.TemporaryDirectory() as directory:
            a, b = Path(directory) / 'a.png', Path(directory) / 'b.png'
            Image.new('RGB', (10, 10), 'white').save(a)
            Image.new('RGB', (10, 10), 'black').save(b)
            self.assertEqual(compare.pixel_diff_percent(a, a), 0)
            self.assertEqual(compare.pixel_diff_percent(a, b), 100)
