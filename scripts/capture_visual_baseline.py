#!/usr/bin/env python3
"""Candidate-only capture CLI. No automatic baseline approval or write-back.

capture_baseline is retained for transport calibration of staged complete capture.
The public CLI uses an owned fixture and separate candidate directory.
"""
import argparse
import sys
import tempfile
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))
from scripts.visual_verification import PAGES, login, verify_page  # noqa: E402

BASELINE_DIR = BASE_DIR / "tests" / "visual_regression" / "baseline"







def capture_baseline(base_url: str, width: int = 1280, height: int = 900):
    from urllib.parse import urlsplit

    from playwright.sync_api import sync_playwright

    if not PAGES or len({slug for slug, _ in PAGES}) != len(PAGES):
        print('ERROR: visual_page_set_empty_or_duplicate')
        return False
    BASELINE_DIR.parent.mkdir(parents=True, exist_ok=True)
    captured, failed = [], []
    # Validation failures must leave the reviewed baseline untouched.
    with tempfile.TemporaryDirectory(prefix='visual-stage-', dir=str(BASELINE_DIR.parent)) as temporary:
        staged = Path(temporary)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            try:
                context = browser.new_context(viewport={'width': width, 'height': height})
                context.add_cookies([
                    {'name': 'cp_theme', 'value': 'dark', 'domain': urlsplit(base_url).hostname, 'path': '/'},
                ])
                page = context.new_page()
                try:
                    login(page, base_url)
                except Exception as exc:
                    print('ERROR: visual_login_failed: %s' % type(exc).__name__)
                    return False
                for slug, path in PAGES:
                    try:
                        verify_page(page, base_url, slug, path)
                        page.screenshot(path=str(staged / (slug + '.png')), full_page=True)
                        if not (staged / (slug + '.png')).stat().st_size:
                            raise ValueError('visual_empty_screenshot')
                        captured.append(slug)
                    except Exception as exc:
                        print('FAIL %s: %s' % (slug, exc))
                        failed.append(slug)
            finally:
                browser.close()
        if failed or len(captured) != len(PAGES):
            print('FAIL: incomplete visual matrix; reviewed baseline preserved')
            return False
        BASELINE_DIR.mkdir(parents=True, exist_ok=True)
        for slug in captured:
            (staged / (slug + '.png')).replace(BASELINE_DIR / (slug + '.png'))
    print('[capture_baseline] Complete: %s pages' % len(captured))
    return True


def main():
    parser = argparse.ArgumentParser(description='Capture an unapproved candidate on an owned fixture.')
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--executable-path')
    args = parser.parse_args()
    if args.output_dir.resolve() == BASELINE_DIR.resolve():
        parser.error('candidate_cannot_overwrite_baseline')
    from scripts.run_test_gates import main as run_gates
    arguments = ['--candidate', '--output-dir', str(args.output_dir.resolve())]
    if args.executable_path:
        arguments += ['--executable-path', args.executable_path]
    return run_gates(arguments)


if __name__ == "__main__":
    sys.exit(main())
