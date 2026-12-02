#!/usr/bin/env python3
"""Shared local/CI test gates. Required results need a complete, actual PASS."""
import argparse
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.test_preflight import inspect_environment
from scripts.verify_test_governance_browser import expected_scenes

GATES = ('unit', 'js', 'http', 'browser', 'visual')
HTTP_CLASSES = {
    'test_cron_ops_integration': ('TestRunNowIntegration', 'TestUpdateStatusIntegration'),
    'test_csrf_integration': ('TestCsrfGroupsAdd', 'TestCsrfUsersAdd'),
}


def http_scenes():
    # AST discovery never imports these modules or probes a running developer service.
    import ast
    scenes = []
    for module, classes in HTTP_CLASSES.items():
        tree = ast.parse((ROOT / 'tests' / (module + '.py')).read_text())
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name in classes:
                scenes += ['tests.%s.%s.%s' % (module, node.name, method.name) for method in node.body
                           if isinstance(method, ast.FunctionDef) and method.name.startswith('test_')]
    return sorted(scenes)


def catalog():
    return {'unit': ['unittest_discovery'],
            'js': [str(path.relative_to(ROOT)) for path in sorted((ROOT / 'tests/js').glob('*.cjs'))],
            'http': http_scenes(), 'browser': expected_scenes(), 'visual': expected_scenes(True)}


def validate_result(result, expected):
    actual = result.get('completed_scenes', [])
    if not expected or len(set(expected)) != len(expected):
        raise ValueError('required_scene_set_empty_or_duplicate')
    if result.get('status') != 'PASS' or result.get('skipped', 0) != 0:
        raise ValueError('required_result_not_pass')
    if len(actual) != len(set(actual)) or sorted(actual) != sorted(expected):
        raise ValueError('required_scene_set_incomplete')
    if sorted(result.get('expected_scenes', [])) != sorted(expected):
        raise ValueError('declared_scene_set_mismatch')


def now():
    return datetime.now(timezone.utc).isoformat()


def execute(gate, directory, expected, baseline, executable):
    directory.mkdir()
    result = {'gate': gate, 'required': True, 'started_at': now(), 'cwd': str(ROOT),
              'expected_scenes': expected, 'completed_scenes': [], 'status': 'NOT_RUN', 'commands': []}
    environment = dict(os.environ, SKIP_INTEGRATION='1')
    python = sys.executable
    if gate == 'unit':
        commands = [[python, 'scripts/run_unittest_gate.py', '--output-dir', str(directory / 'evidence')]]
    elif gate == 'js':
        commands = [['node', scene] for scene in expected]
    else:
        script = {'http': 'verify_test_governance_b2.py', 'browser': 'verify_test_governance_browser.py',
                  'visual': 'verify_visual_gate.py'}[gate]
        commands = [[python, 'scripts/' + script, '--output-dir', str(directory / 'evidence')]]
        if gate == 'http':
            commands[0].append('--complete')
        if gate == 'visual':
            commands[0] += ['--baseline-dir', str(baseline)]
        if gate != 'http' and executable:
            commands[0] += ['--executable-path', executable]
    try:
        if not expected:
            raise ValueError('required_scene_set_empty_or_duplicate')
        for index, command in enumerate(commands):
            log = directory / ('command-%s.log' % index)
            record = {'argv': command, 'started_at': now(), 'log': str(log.relative_to(directory))}
            result['commands'].append(record)
            with log.open('w') as stream:
                process = subprocess.run(command, cwd=ROOT, env=environment, stdout=stream,
                                         stderr=subprocess.STDOUT, timeout=1200)
            record.update(exit_code=process.returncode, finished_at=now())
            if process.returncode:
                result.update(status='FAIL', reason='command_nonzero', exit_code=process.returncode)
                child_path = directory / 'evidence/result.json'
                if child_path.is_file():
                    child = json.loads(child_path.read_text())
                    status = child.get('status')
                    if status not in ('FAIL', 'NOT_RUN', 'ERROR'):
                        raise ValueError('nonzero_command_result_status_mismatch')
                    result.update(status=status, reason=child.get('reason', 'command_nonzero'))
                break
            if gate == 'js':
                result['completed_scenes'].append(expected[index])
        else:
            if gate != 'js':
                child = json.loads((directory / 'evidence/result.json').read_text())
                validate_result(child, expected)
                result['completed_scenes'] = child['completed_scenes']
                result['boundary'] = child.get('boundary', '')
                if gate == 'unit':
                    result['methods'] = {key: child[key] for key in (
                        'methods_discovered', 'methods_run', 'methods_skipped', 'failures', 'errors')}
            result.update(status='PASS', reason='complete_required_matrix', exit_code=0)
    except FileNotFoundError:
        result.update(status='NOT_RUN', reason='required_tool_or_result_missing', exit_code=2)
    except subprocess.TimeoutExpired:
        result.update(status='ERROR', reason='command_timeout', exit_code=2)
    except ValueError as exc:
        result.update(status='ERROR', reason=str(exc), exit_code=2)
    except Exception as exc:
        result.update(status='ERROR', reason='gate_internal_error:' + type(exc).__name__, exit_code=2)
    result['finished_at'] = now()
    (directory / 'result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gates', nargs='+', choices=GATES, default=['js', 'http', 'browser'])
    parser.add_argument('--list', action='store_true')
    parser.add_argument('--candidate', action='store_true', help='capture only; never approves a baseline')
    parser.add_argument('--output-dir', type=Path)
    parser.add_argument('--baseline-dir', type=Path, default=ROOT / 'tests/visual_regression/baseline')
    parser.add_argument('--executable-path')
    args = parser.parse_args(argv)
    matrix = catalog()
    if args.list:
        print(json.dumps({gate: matrix[gate] for gate in args.gates}, ensure_ascii=False, indent=2))
        return 0
    if not args.output_dir:
        parser.error('--output-dir is required to execute gates')
    output = args.output_dir.resolve()
    if output == ROOT / 'doc' or ROOT / 'doc' in output.parents:
        parser.error('raw_test_evidence_requires_external_output_directory; archive reviewed results into doc')
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        parser.error('evidence_directory_not_empty')
    output.mkdir(parents=True, exist_ok=True)
    manifest = {'schema_version': 1, 'run_id': str(uuid.uuid4()), 'started_at': now(),
                'command': [sys.executable, 'scripts/run_test_gates.py'] + (argv if argv is not None else sys.argv[1:]),
                'cwd': str(ROOT), 'gates': [], 'status': 'NOT_RUN',
                'counting': 'Gate/scenario IDs only. unittest discovery includes separately reported skips; never add layers.'}
    manifest['required_gates'] = [] if args.candidate else [
        {'gate': gate, 'expected_scenes': matrix[gate]} for gate in dict.fromkeys(args.gates)]
    manifest_path = output / 'run-manifest.json'
    try:
        before = inspect_environment(ROOT)
        manifest['environment'] = before
        # Inspect before creating untracked evidence files: they are not source dirt.
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
        import importlib.metadata
        import shutil
        manifest['tools'] = {}
        for name in ('playwright', 'Pillow'):
            try:
                manifest['tools'][name] = importlib.metadata.version(name)
            except importlib.metadata.PackageNotFoundError:
                manifest['tools'][name] = 'NOT_INSTALLED'
        if shutil.which('node'):
            manifest['tools']['node'] = subprocess.check_output(['node', '--version'], text=True).strip()
        if args.candidate:
            from scripts.verify_test_governance_browser import run
            from scripts.visual_baseline_contract import snapshot_digest
            run(output / 'candidate', args.executable_path, candidate=True)
            review_path = output / 'candidate/review.json'
            review = json.loads(review_path.read_text())
            review.update(source_dirty=before['dirty'], source_sha256=before['source_sha256'],
                          source_snapshot_sha256=snapshot_digest(before['source_sha256']))
            review_path.write_text(json.dumps(review, ensure_ascii=False, indent=2))
            manifest.update(status='CANDIDATE', acceptance='NOT_RUN', reason='independent_review_required')
        for gate in ([] if args.candidate else dict.fromkeys(args.gates)):
            result = execute(gate, output / gate, matrix[gate], args.baseline_dir, args.executable_path)
            manifest['gates'].append(result)
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
        after = inspect_environment(ROOT)
        if (before['source_sha256'] != after['source_sha256'] or before['head'] != after['head'] or
                before.get('source_modes') != after.get('source_modes')):
            manifest['source_changed_files'] = sorted(name for name in
                set(before['source_sha256']) | set(after['source_sha256'])
                if before['source_sha256'].get(name) != after['source_sha256'].get(name) or
                before.get('source_modes', {}).get(name) != after.get('source_modes', {}).get(name))
            raise ValueError('source_changed_during_run')
        if not args.candidate:
            manifest['status'] = 'PASS' if all(row['status'] == 'PASS' for row in manifest['gates']) else 'FAIL'
    except Exception as exc:
        manifest.update(status='ERROR', reason=str(exc) if isinstance(exc, ValueError) else type(exc).__name__)
    manifest.update(finished_at=now(), exit_code=0 if manifest['status'] in ('PASS', 'CANDIDATE') else 1)
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    print(json.dumps({key: manifest[key] for key in ('run_id', 'status', 'exit_code')}))
    return manifest['exit_code']


if __name__ == '__main__':
    raise SystemExit(main())
