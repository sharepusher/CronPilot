#!/usr/bin/env python3
"""Compare an owned current capture with independently approved, read-only images."""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.compare_visual_regression import pixel_diff_percent
from scripts.verify_test_governance_browser import run
from scripts.visual_baseline_contract import validate_baseline


def verify(output, baseline, executable=None):
    review = validate_baseline(baseline)
    if output.resolve() == baseline.resolve() or baseline.resolve() in output.resolve().parents:
        raise ValueError('visual_current_overlaps_baseline')
    run(output, executable, candidate=True)
    current = json.loads((output / 'result.json').read_text())
    # Candidate capture succeeded; remove its PASS as a comparison result until ALL checks pass.
    current.update(status='NOT_RUN', completed_scenes=[])
    (output / 'result.json').write_text(json.dumps(current, indent=2))
    validate_baseline(baseline, current['browser_version'])
    if review['playwright_version'] != current['playwright_version']:
        raise ValueError('visual_baseline_playwright_mismatch')
    rows = []
    for scene in current['expected_scenes']:
        diff = pixel_diff_percent(baseline / (scene + '.png'), output / (scene + '.png'))
        rows.append({'scene': scene, 'diff_percent': diff, 'status': 'PASS' if diff <= 0.5 else 'FAIL'})
    current.update(status='PASS' if all(row['status'] == 'PASS' for row in rows) else 'FAIL',
                   completed_scenes=[row['scene'] for row in rows if row['status'] == 'PASS'],
                   comparisons=rows, threshold=0.5,
                   baseline_review={'reviewer': review['reviewer'], 'reference': review['review_reference']})
    (output / 'result.json').write_text(json.dumps(current, ensure_ascii=False, indent=2))
    return current['status'] == 'PASS'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--baseline-dir', required=True, type=Path)
    parser.add_argument('--executable-path')
    args = parser.parse_args()
    output = args.output_dir.resolve()
    from scripts.verify_test_governance_b2 import prepare
    prepare(output)
    try:
        return 0 if verify(output, args.baseline_dir.resolve(), args.executable_path) else 1
    except Exception as exc:
        reason = str(exc) if isinstance(exc, ValueError) else type(exc).__name__
        status = 'NOT_RUN' if reason.startswith('visual_baseline_') or isinstance(exc, ImportError) else 'ERROR'
        from scripts.verify_test_governance_browser import expected_scenes
        # Preserve an earlier capture or partial evidence, never claim it is comparison PASS.
        output.mkdir(parents=True, exist_ok=True)
        (output / 'result.json').write_text(json.dumps({
            'status': status, 'reason': reason, 'skipped': 0,
            'expected_scenes': expected_scenes(True), 'completed_scenes': [],
            'boundary': 'approved-baseline comparison not completed',
        }, ensure_ascii=False, indent=2))
        print(json.dumps({'status': status, 'reason': reason}))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
