#!/usr/bin/env python3
"""Read-only visual comparison CLI; use run_test_gates for a source-bound manifest.

run_comparison is retained for deterministic validator calibration. The CLI uses
an owned fixture and approved baseline contract; no in-place update is allowed.
"""
import argparse
import math
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE_DIR))
from scripts.visual_verification import PAGES, login, verify_page  # noqa: E402

BASELINE_DIR = BASE_DIR / "tests" / "visual_regression" / "baseline"
CURRENT_DIR  = BASE_DIR / "tests" / "visual_regression" / "current"



def pixel_diff_percent(img_a_path: Path, img_b_path: Path) -> float:
    """Returns percentage of pixels that differ between two images."""
    from PIL import Image, ImageChops
    with Image.open(img_a_path) as source_a, Image.open(img_b_path) as source_b:
        a = source_a.convert("RGB")
        b = source_b.convert("RGB")
    if a.size != b.size:
        raise ValueError('image_dimensions_mismatch: %s != %s' % (a.size, b.size))
    w, h = a.size

    diff = ImageChops.difference(a, b)
    total_pixels = w * h
    # Count pixels with any channel difference > 5 (tolerance for anti-aliasing).
    # Use tobytes() to avoid Pillow 14 getdata() deprecation.
    raw = diff.tobytes()
    step = 3  # RGB channels
    diff_count = sum(
        1
        for i in range(0, len(raw), step)
        if max(raw[i], raw[i+1], raw[i+2]) > 5
    )
    return (diff_count / total_pixels) * 100.0






def run_comparison(
    base_url: str,
    baseline_dir: Path,
    threshold: float,
    update_baseline: bool,
    width: int = 1280,
    height: int = 900,
) -> bool:
    if update_baseline:
        print('ERROR: comparison_cannot_update_baseline; use reviewed candidate workflow')
        return False
    if not PAGES or len({slug for slug, _ in PAGES}) != len(PAGES):
        print('ERROR: visual_page_set_empty_or_duplicate')
        return False
    if not math.isfinite(threshold) or not 0 <= threshold <= 100:
        print('ERROR: visual_threshold_invalid')
        return False
    from urllib.parse import urlsplit

    from playwright.sync_api import sync_playwright

    if not baseline_dir.exists():
        print(f"ERROR: baseline directory not found: {baseline_dir}")
        print("  Run: python scripts/capture_visual_baseline.py --base-url <url>")
        return False

    CURRENT_DIR.mkdir(parents=True, exist_ok=True)

    results = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": width, "height": height})
        context.add_cookies([
            {"name": "cp_theme",      "value": "dark",  "domain": urlsplit(base_url).hostname, "path": "/"},
        ])
        page = context.new_page()

        try:
            login(page, base_url)
        except Exception as exc:
            print("ERROR: visual_login_failed: %s" % type(exc).__name__)
            browser.close()
            return False

        for slug, path in PAGES:
            current_path = CURRENT_DIR / f"{slug}.png"
            baseline_path = baseline_dir / f"{slug}.png"

            if not baseline_path.exists():
                results.append((slug, None, "NO_BASELINE"))
                continue

            try:
                verify_page(page, base_url, slug, path)
                page.screenshot(path=str(current_path), full_page=True)
                diff_pct = pixel_diff_percent(baseline_path, current_path)
                status = "PASS" if diff_pct <= threshold else "FAIL"
                results.append((slug, diff_pct, status))
            except Exception as exc:
                results.append((slug, None, f"ERROR: {exc}"))

        browser.close()

    # Print report
    max_slug = max(len(r[0]) for r in results)
    passed = 0
    failed = 0
    print(f"\n{'Page':{max_slug}}  {'Diff %':>8}  Status")
    print("-" * (max_slug + 20))
    for slug, diff_pct, status in results:
        if diff_pct is None:
            print(f"  {slug:{max_slug}}  {'N/A':>8}  {status}")
            failed += 1
        else:
            marker = "✓" if status == "PASS" else "✗"
            print(f"  {marker} {slug:{max_slug}}  {diff_pct:>7.3f}%  {status}")
            if status == "PASS":
                passed += 1
            else:
                failed += 1
    print("-" * (max_slug + 20))
    print(f"  {passed} passed, {failed} failed  (threshold: {threshold}%)")

    all_pass = (failed == 0)
    return all_pass


def main():
    parser = argparse.ArgumentParser(description='Owned visual comparison; baseline is read-only.')
    parser.add_argument('--baseline-dir', type=Path, default=BASELINE_DIR)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--executable-path')
    parser.add_argument('--update-baseline', action='store_true', help='rejected: compare cannot approve')
    args = parser.parse_args()
    if args.update_baseline:
        parser.error('comparison_cannot_update_baseline')
    from scripts.run_test_gates import main as run_gates
    arguments = ['--gates', 'visual', '--output-dir', str(args.output_dir.resolve()),
                 '--baseline-dir', str(args.baseline_dir.resolve())]
    if args.executable_path:
        arguments += ['--executable-path', args.executable_path]
    return run_gates(arguments)


if __name__ == "__main__":
    sys.exit(main())
