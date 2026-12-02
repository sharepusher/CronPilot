#!/usr/bin/env python3
"""Unittest discovery with explicit method results; skips never counted as passes."""
import argparse
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


class RecordingResult(unittest.TextTestResult):
    def startTest(self, test):
        super().startTest(test)
        self.actual_ids.append(test.id())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True)
    os.environ['SKIP_INTEGRATION'] = '1'
    suite = unittest.defaultTestLoader.discover(str(ROOT / 'tests'), pattern='test_*.py')
    count = suite.countTestCases()
    RecordingResult.actual_ids = []
    result = unittest.TextTestRunner(verbosity=2, resultclass=RecordingResult).run(suite)
    success = count > 0 and result.testsRun == count and result.wasSuccessful() and result.testsRun > len(result.skipped)
    summary = {'status': 'PASS' if success else 'FAIL', 'skipped': 0,
               'expected_scenes': ['unittest_discovery'],
               'completed_scenes': ['unittest_discovery'] if success else [],
               'methods_discovered': count, 'methods_run': result.testsRun,
               'methods_skipped': [{'id': test.id(), 'reason': reason} for test, reason in result.skipped],
               'failures': [test.id() for test, _ in result.failures],
               'errors': [test.id() for test, _ in result.errors],
               'actual_method_ids': result.actual_ids,
               'boundary': 'Python discovery only; optional/live skips listed separately, never browser/HTTP acceptance'}
    (args.output_dir / 'result.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if success else 1


if __name__ == '__main__':
    raise SystemExit(main())
