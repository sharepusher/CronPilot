#!/usr/bin/env python3
"""Check static retirement assets, runtime registrations and exact residual references."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.api_gates.common import ROOT, load  # noqa: E402
from scripts.api_gates.exporter import export_contract  # noqa: E402
from scripts.api_gates.report import execute  # noqa: E402
from scripts.api_gates.retirement import check_retirement  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--plan', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()

    def action():
        _contract, inventory = export_contract()
        issues, hits = check_retirement(load(args.plan), inventory, ROOT)
        return [{'id': 'retirement', 'status': 'FAIL' if issues else 'PASS', 'findings': issues}], {'residuals.json': hits}

    return execute('retirement', args.output_dir, [args.plan], ['retirement'], action)


if __name__ == '__main__':
    sys.exit(main())
