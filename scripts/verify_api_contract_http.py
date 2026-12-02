#!/usr/bin/env python3
"""Verify the complete declared API HTTP matrix against an owned memory service."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.api_gates.common import ROOT, load  # noqa: E402
from scripts.api_gates.http_contract import run_http  # noqa: E402
from scripts.api_gates.report import execute  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scenarios', type=Path, default=ROOT / 'contracts/api/http-scenarios.json')
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()

    def action():
        value = load(args.scenarios)
        issues, results = run_http(value['scenarios'])
        return [{'id': 'http', 'status': 'FAIL' if issues else 'PASS', 'findings': issues}], {'http.json': results}

    return execute('http', args.output_dir, [args.scenarios], ['http'], action)


if __name__ == '__main__':
    sys.exit(main())
