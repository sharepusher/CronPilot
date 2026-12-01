#!/usr/bin/env python3
"""Real browser identity matrix on an owned memory-only factory, never port 5001."""
import argparse
import hashlib
import importlib.metadata
import json
import platform
import sys
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.verify_test_governance_b2 import PASSWORD, owned_service
from scripts.visual_verification import PAGES, login, verify_page


def expected_scenes(candidate=False):
    return [slug for slug, _ in PAGES] + ([] if candidate else ['viewer_users_403', 'viewer_task_form_403'])


def run(output, executable=None, candidate=False):
    from playwright.sync_api import sync_playwright

    expected = expected_scenes(candidate)
    if not PAGES or len(set(expected)) != len(expected):
        raise ValueError('browser_scene_set_invalid')
    with owned_service(output) as ready, sync_playwright() as runtime:
        browser = runtime.chromium.launch(headless=True, **({'executable_path': executable} if executable else {}))
        try:
            context = browser.new_context(viewport={'width': 1280, 'height': 900}, locale='zh-CN', timezone_id='UTC')
            context.add_cookies([{'name': 'cp_theme', 'value': 'dark',
                                 'domain': urlsplit(ready['base_url']).hostname, 'path': '/'}])
            page = context.new_page()
            login(page, ready['base_url'], 'gov-admin', PASSWORD)
            rows = []
            for slug, path in PAGES:
                verify_page(page, ready['base_url'], slug, path)
                target = output / (slug + '.png')
                page.screenshot(path=str(target), full_page=True, animations='disabled')
                rows.append({'scene': slug, 'status': 'PASS', 'http_status': 200,
                             'url': page.url, 'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
            if not candidate:
                context.close()
                viewer = browser.new_context(viewport={'width': 1280, 'height': 900})
                page = viewer.new_page()
                login(page, ready['base_url'], 'gov-viewer', PASSWORD)
                for slug, path in [('viewer_users_403', '/rbac/users'), ('viewer_task_form_403', '/cron_add')]:
                    response = page.goto(ready['base_url'] + path)
                    if response.status != 403 or urlsplit(page.url).path != path:
                        raise ValueError('viewer_permission_denial_mismatch:' + slug)
                    if '权限' not in page.locator('body').inner_text():
                        raise ValueError('viewer_denial_reason_missing:' + slug)
                    page.screenshot(path=str(output / (slug + '.png')), full_page=True)
                    rows.append({'scene': slug, 'status': 'PASS', 'http_status': 403, 'url': page.url})
            result = {'status': 'PASS', 'skipped': 0, 'expected_scenes': expected,
                      'completed_scenes': [row['scene'] for row in rows], 'observations': rows,
                      'platform': platform.system().lower(), 'browser_version': browser.version,
                      'playwright_version': importlib.metadata.version('playwright'),
                      'viewport': [1280, 900], 'fixture': ready,
                      'boundary': 'real Chromium/HTTP/auth/page; memory DB; scheduler/trigger substitutes'}
            (output / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
            if candidate:
                review = dict(result, status='CANDIDATE', reviewer=None, review_reference=None,
                              source_head=__import__('subprocess').check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT).decode().strip())
                (output / 'review.json').write_text(json.dumps(review, ensure_ascii=False, indent=2))
            print(json.dumps({'status': 'PASS', 'scenes': len(rows), 'candidate_only': candidate}))
        finally:
            browser.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--executable-path')
    parser.add_argument('--candidate', action='store_true')
    args = parser.parse_args()
    run(args.output_dir.resolve(), args.executable_path, args.candidate)


if __name__ == '__main__':
    main()
