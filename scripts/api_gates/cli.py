"""Batch-one CLI dispatch. Full stage orchestration belongs to later batches."""
import argparse
from pathlib import Path

from scripts.api_gates.common import load, validate_manifest, validate_openapi
from scripts.api_gates.diff import compare_contracts
from scripts.api_gates.documentation import check_documentation
from scripts.api_gates.exporter import coverage, export_contract
from scripts.api_gates.report import execute


def main(component):
    parser = argparse.ArgumentParser(description=component + ' (batch-one component, not stage approval)')
    parser.add_argument('--output-dir', required=True, type=Path)
    if component == 'documentation':
        parser.add_argument('--contract', required=True, type=Path)
        parser.add_argument('--metadata', required=True, type=Path)
    elif component == 'diff':
        parser.add_argument('--base', required=True, type=Path)
        parser.add_argument('--head', required=True, type=Path)
        parser.add_argument('--release-notes', required=True, type=Path)
    elif component == 'manifest':
        parser.add_argument('--kind', choices=['metadata', 'change', 'retirement'], required=True)
        parser.add_argument('--input', required=True, type=Path)
    args = parser.parse_args()
    inputs = [v for k, v in vars(args).items() if isinstance(v, Path) and k != 'output_dir']

    def action():
        payloads = {}
        if component == 'export':
            spec, inventory = export_contract()
            payloads = {'contract.json': spec, 'routes.json': inventory}
            issues = validate_openapi(spec) + coverage(spec, inventory)
        elif component == 'documentation':
            issues = check_documentation(load(args.contract), load(args.metadata))
        elif component == 'diff':
            issues = compare_contracts(load(args.base), load(args.head), args.release_notes.read_text())
        else:
            issues = validate_manifest(load(args.input), args.kind)
        return [{'id': component, 'status': 'FAIL' if issues else 'PASS', 'findings': issues}], payloads

    try:
        return execute(component, args.output_dir, inputs, [component], action)
    except Exception as exc:
        print('ERROR: ' + type(exc).__name__ + ' (no complete report; not authorized)')
        return 2
