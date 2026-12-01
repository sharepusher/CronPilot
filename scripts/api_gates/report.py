"""Atomic, hash-bound component reports; not a PR/release authorization mechanism."""
import json
import platform
import sys
import uuid
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

from scripts.api_gates.common import ROOT, digest, load, validate_manifest
from scripts.test_preflight import inspect_environment


def now():
    return datetime.now(timezone.utc).isoformat()


def source_identity():
    value = inspect_environment(ROOT)
    # Preflight's product manifest predates API JSON schemas; bind these explicitly too.
    files = (list((ROOT / 'contracts/api').rglob('*.json'))
             + list((ROOT / 'tests/fixtures/api_gates').glob('*'))
             + [ROOT / 'requirements-api-gates.txt'])
    for path in files:
        if path.is_symlink():
            raise ValueError('source_symlink')
        value['source_sha256'][str(path.relative_to(ROOT))] = digest(path.read_bytes())
    return value


def write_json(path, value):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    tmp.replace(path)


def execute(component, output, inputs, expected, action):
    from scripts.acceptance_resources import safe_output

    out = safe_output(output, ROOT)
    start = now()
    hashes = {str(Path(p).resolve()): digest(Path(p).read_bytes()) for p in inputs}
    source = source_identity()
    checks, artifacts = [], {}
    status = 'ERROR'
    try:
        checks, payloads = action()
        for name, value in payloads.items():
            if Path(name).name != name:
                raise ValueError('unsafe_artifact_name')
            write_json(out / name, value)
            artifacts[name] = digest((out / name).read_bytes())
        if source != source_identity() or hashes != {
                str(Path(p).resolve()): digest(Path(p).read_bytes()) for p in inputs}:
            raise ValueError('source_or_input_changed')
        if sorted(c['id'] for c in checks) != sorted(expected):
            raise ValueError('incomplete_check_set')
        if any(c['status'] not in ('PASS', 'FAIL', 'ERROR', 'NOT_RUN') for c in checks):
            raise ValueError('unknown_check_status')
        if any(c['status'] == 'PASS' and c['findings'] for c in checks):
            raise ValueError('inconsistent_check_status')
        status = 'FAIL' if any(c['status'] != 'PASS' for c in checks) else 'PASS'
    except Exception as exc:
        # No raw exception string: parser/validator messages may embed credentials.
        checks.append({'id': 'execution', 'status': 'ERROR', 'findings': [
            {'rule': 'RUNNER', 'path': '/', 'code': type(exc).__name__}]})
        status = 'ERROR'
    report = {'schema_version': 1, 'run_id': str(uuid.uuid4()), 'stage': ('batch2-component' if component in ('http', 'retirement') else 'batch1-component'),
              'component': component, 'started_at': start, 'ended_at': now(),
              'command': list(sys.argv), 'python': platform.python_version(),
              'dependencies': {p: version(p) for p in (
                  'openapi-spec-validator', 'openapi-schema-validator', 'jsonschema', 'apiflask')},
              'source': source, 'inputs': hashes, 'expected': expected,
              'completed': [c['id'] for c in checks if c['id'] in expected], 'checks': checks,
              'status': status, 'manual_required': ['DOC-03 semantic review', 'stage approval'],
              'stage_authorized': False, 'artifacts': artifacts, 'complete': True}
    if validate_manifest(report, 'report'):
        raise ValueError('invalid_generated_report')
    write_json(out / 'report.json', report)
    (out / 'COMPLETE').write_text(digest((out / 'report.json').read_bytes()) + '\n')
    print(component + ': ' + status + ' (component only; stage_authorized=false)')
    return {'PASS': 0, 'FAIL': 1, 'ERROR': 2}[status]


def verify_report(folder, expected_source):
    folder = Path(folder)
    report = load(folder / 'report.json')
    if validate_manifest(report, 'report'):
        raise ValueError('report_schema')
    if (folder / 'COMPLETE').read_text().strip() != digest((folder / 'report.json').read_bytes()):
        raise ValueError('report_incomplete_or_changed')
    if report['source'] != expected_source:
        raise ValueError('report_source_mismatch')
    if report['status'] != 'PASS' or sorted(report['expected']) != sorted(report['completed']):
        raise ValueError('report_not_pass')
    if sorted(c['id'] for c in report['checks']) != sorted(report['expected']):
        raise ValueError('report_checks_mismatch')
    if any(c['status'] != 'PASS' or c['findings'] for c in report['checks']):
        raise ValueError('report_false_pass')
    for name, sha in report['artifacts'].items():
        if Path(name).name != name or (folder / name).is_symlink():
            raise ValueError('report_unsafe_artifact')
        if digest((folder / name).read_bytes()) != sha:
            raise ValueError('report_artifact_mismatch')
    return report
