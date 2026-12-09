#!/usr/bin/env python3
"""B8 source contracts + independently executed evidence, never a browser coverage percentage."""
import argparse
import ast
import hashlib
import json
import re
import subprocess
import sys
import tarfile
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.test_preflight import inspect_environment

CONTRACT = ROOT / 'tests/fixtures/request_id_coverage_contract.json'
CONTRACT_SHA256 = 'c4857521df30b296878a1f6a462ebda260e990b58ff7ecab1883c9474b933dbb'
# Reviewed immutable Linux proof. Updating this pin requires review of a new run.
LOGROTATE_ARCHIVE_SHA256 = '4529949810913032b0408d91c2913176bbe6ad9c75626301b008cf41f316708b'
PATTERNS = {
    'fetch': r'\bfetch\s*\(',
    'jquery_request': r'\$\.(?:ajax|get|post|getJSON)\s*\(',
    'xhr_create': r'new\s+XMLHttpRequest\s*\(',
    'native_submit': r'(?:\$form(?:\[0\])?|form|f)\.submit\s*\(',
    'navigation': r'(?:(?:window|document)\.)?(?:location|loc)\.(?:href\s*=|reload\s*\(|assign\s*\(|replace\s*\()',
    'form_declaration': r'<form\b[\s\S]*?>',
    'anchor_declaration': r'<a\b[\s\S]*?>',
}


class Rejection(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Rejection(reason)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_contract(path=CONTRACT, *, verify_sha=True):
    if verify_sha:
        require(digest(path) == CONTRACT_SHA256, 'review_contract_hash_mismatch')
    return json.loads(path.read_text())


def inventory(root=ROOT):
    rows = []
    paths = sorted(list((root / 'app/templates').rglob('*.html'))
                   + list((root / 'app/static/js').rglob('*.js')))
    for path in paths:
        if path.name == 'jquery.js':
            continue
        text = path.read_text()
        for kind, pattern in PATTERNS.items():
            for ordinal, match in enumerate(re.finditer(pattern, text), 1):
                line = text.count('\n', 0, match.start()) + 1
                expression = match.group() if kind.endswith('_declaration') else text.splitlines()[line - 1].strip()
                source = str(path.relative_to(root))
                rows.append({'id': '%s::%s::%s' % (source, kind, ordinal), 'source': source,
                             'kind': kind, 'ordinal': ordinal, 'line': line, 'expression': expression,
                             'expression_sha256': hashlib.sha256(expression.encode()).hexdigest()})
    return rows


def routes():
    # Frozen reader is guarded against DB access/scheduler start; never run the B0 writer.
    process = subprocess.run([sys.executable, str(ROOT / 'doc/qa/evidence/request-id-coverage-2026-11-05'
                                                 '/generate_inventory.py')], cwd=ROOT,
                             capture_output=True, text=True, check=True, timeout=30)
    data = json.loads(process.stdout)
    require(data['db_connection_attempts'] == data['scheduler_start_calls'] == 0, 'route_reader_resource_access')
    return sorted([(row['endpoint'], row['url'], method) for row in data['rules'] for method in row['methods']
                   if method not in ('HEAD', 'OPTIONS')])


def logging_inventory():
    rows = []
    for path in sorted((ROOT / 'app').rglob('*.py')):
        source = path.read_text()
        for node in ast.walk(ast.parse(source)):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute):
                continue
            if node.func.attr not in {'debug', 'info', 'warning', 'error', 'exception', 'critical', 'log'}:
                continue
            receiver = ast.get_source_segment(source, node.func.value)
            if (receiver in {'logger', '_logger', '_LOGGER', '_log', 'log', 'logging', 'self._logger'}
                    or receiver.endswith('.logger') or receiver.startswith('logging.getLogger(')):
                rows.append({'source': str(path.relative_to(ROOT)), 'line': node.lineno,
                             'receiver': receiver, 'level': node.func.attr})
    return rows


def validate_contract(actual, actual_routes, contract, *, check_callers=True):
    expected = contract['callers']
    actual_by_id = {row['id']: row for row in actual}
    require(len(actual_by_id) == len(actual), 'candidate_duplicate')
    expected_by_id = {row['id']: row for row in expected}
    require(len(expected_by_id) == len(expected), 'contract_duplicate')
    if check_callers:
        require(set(actual_by_id) == set(expected_by_id), 'caller_set_mismatch')
    require(sorted(map(tuple, contract['routes'])) == sorted(map(tuple, actual_routes)), 'route_method_set_mismatch')
    for row in expected:
        current = actual_by_id.get(row['id'])
        if current is None and not check_callers:
            continue
        require(current is not None and current['expression_sha256'] == row['expression_sha256'],
                'caller_expression_changed')
        for field in ('method', 'target', 'owner', 'completion', 'auth', 'classification', 'evidence_group', 'layer'):
            require(isinstance(row.get(field), str) and bool(row[field].strip()), 'caller_metadata_missing:' + field)
        require(row['evidence_group'] in contract['evidence_groups'], 'unknown_evidence_group')
    for name, expected_sha in contract['reviewed_source_sha256'].items():
        require((ROOT / name).is_file() and digest(ROOT / name) == expected_sha, 'reviewed_source_changed:' + name)


def validate_runtime(contract, gates_dir, execution_dir, browser_path, controlled_path):
    gate = json.loads((gates_dir / 'run-manifest.json').read_text())
    require(gate['status'] == 'PASS', 'unified_gate_not_pass')
    require(gate['environment']['source_sha256'] == inspect_environment(ROOT)['source_sha256'], 'gate_source_stale')
    observed = {row['gate']: row for row in gate['gates']}
    from scripts.run_test_gates import catalog
    expected_gates = catalog()
    for name in ('unit', 'js', 'http'):
        require(name in observed and observed[name]['status'] == 'PASS', 'gate_missing_or_failed:' + name)
        require(observed[name]['expected_scenes'] == expected_gates[name]
                and observed[name]['expected_scenes'] == observed[name]['completed_scenes'],
                'gate_matrix_incomplete:' + name)
    unit = json.loads((gates_dir / 'unit/evidence/result.json').read_text())
    require(not unit['failures'] and not unit['errors'], 'unit_failures')
    passed = set(unit['actual_method_ids']) - {row['id'] for row in unit['methods_skipped']}
    groups = {}
    for group, spec in contract['evidence_groups'].items():
        require(bool(spec['tests']) and set(spec['tests']) <= passed, 'group_methods_missing:' + group)
        groups[group] = {'status': 'PASS', 'boundary': spec['boundary']}
    execution = json.loads((execution_dir / 'result.json').read_text())
    require(execution['status'] == 'PASS', 'execution_not_pass')
    require(execution['source_sha256'] == gate['environment']['source_sha256'], 'execution_source_stale')
    require(len(execution['cases']) == 4 and len(execution['auth_negatives']) == 3, 'execution_matrix_incomplete')
    require({row['role']: (row['status'], row['zero_write']) for row in execution['auth_negatives']}
            == {'unauthenticated': (401, True), 'viewer': (403, True), 'outside': (200, True)},
            'execution_auth_negative_mismatch')
    from scripts.verify_request_id_execution_http import validate_chain
    for case in execution['cases'][:2]:
        validate_chain(case)
    require(execution['header_mutants_detected'] == 2, 'execution_negative_controls_missing')
    require(all(execution['cleanup'].values()), 'execution_cleanup_failed')
    browser = json.loads(browser_path.read_text())
    require(browser['driver'] == 'CUA' and browser['status'] == 'PASS', 'browser_not_pass')
    require(browser['source_sha256'] == gate['environment']['source_sha256'], 'browser_source_stale')
    from urllib.parse import urlsplit

    from scripts.verify_test_governance_browser import expected_scenes
    from scripts.visual_verification import PAGE_IDENTITIES, PAGES
    require(set(browser['completed_scenes']) == set(expected_scenes()), 'browser_matrix_incomplete')
    require(len(browser['observations']) == len(set(browser['completed_scenes'])), 'browser_observations_mismatch')
    require({row['scene'] for row in browser['observations']} == set(expected_scenes()), 'browser_scene_mismatch')
    for row in browser['observations']:
        denied = row['scene'].startswith('viewer_')
        require(row['status'] == (403 if denied else 200), 'browser_identity_or_status')
        require(urlsplit(row['url']).netloc == urlsplit(browser['base_url']).netloc, 'browser_origin_mismatch')
        if not denied:
            require(row['role'] == 'admin', 'browser_actor_mismatch')
            path = dict(PAGES)[row['scene']]
            require(urlsplit(row['url']).path in ({'/', '/cron_list'} if path == '/' else {path}),
                    'browser_page_mismatch')
            css, heading = PAGE_IDENTITIES[row['scene']]
            require(css in row['main_class'].split() and heading in row['body_text'], 'browser_identity_or_status')
        else:
            require('权限' in row['body_text'] and row['role'] == 'viewer', 'browser_denial_reason')
    controlled = json.loads(controlled_path.read_text())
    require(controlled['status'] == 'PASS' and controlled['source_sha256'] == gate['environment']['source_sha256'],
            'controlled_proof_not_pass_or_stale')
    require(controlled['protocol_rollback'] == 'PASS' and controlled['cache_comparison'] == 'PASS',
            'controlled_contract_incomplete')
    require(controlled['shared_rotation_risk'] == 'REPRODUCED'
            and controlled['shared_rollover']['missing'] and not controlled['isolated_control']['missing'],
            'rollover_experiment_incomplete')
    return groups, {'unit_run': unit['methods_run'], 'unit_skipped': len(unit['methods_skipped']),
                    'js_files': len(observed['js']['completed_scenes']),
                    'owned_http_scenes': len(observed['http']['completed_scenes']),
                    'cua_scenes': len(browser['completed_scenes'])}


def validate_logrotate_members(members, root=ROOT):
    """Validate frozen producer bytes and current feature sources, not overall B8 runtime."""
    def read(name):
        require(name in members, 'logrotate_member_missing:' + name)
        return members[name]

    def record(name):
        return json.loads(read(name))

    manifest = record('member-sha256.json')
    require(set(members) == set(manifest) | {'member-sha256.json'}, 'logrotate_member_set_mismatch')
    for name, expected in manifest.items():
        require(hashlib.sha256(read(name)).hexdigest() == expected, 'logrotate_member_hash_mismatch:' + name)

    sources = ('app/logging_config.py', 'app/gunicorn_logger.py', 'gun.py',
               'scripts/verify_logrotate_linux.py', 'scripts/verify_logrotate_policy.py',
               'scripts/logrotate/cronpilot.conf.example', 'scripts/logrotate/cronpilot-logrotate',
               'requirements.txt')
    for name in sources + ('app/request_tracking.py',):
        archived = ('reviewed-source/' if name in sources else 'run/source/') + name
        require((root / name).is_file() and (root / name).read_bytes() == read(archived),
                'logrotate_source_stale:' + name)
    initial = record('run/source-sha256.json')
    source = record('run/source-sha256-final.json')
    # Initial snapshot predates the runner's documented calibration fixes.
    # Product bytes must remain invariant; final producer bytes are checked per case.
    require(all(initial.get(name) == source.get(name) for name in
                ('app/logging_config.py', 'app/gunicorn_logger.py', 'gun.py', 'app/request_tracking.py')),
            'logrotate_product_changed_during_run')
    for name in sources[:-1] + ('app/request_tracking.py',):
        require(source.get(name) == hashlib.sha256(read('run/source/' + name)).hexdigest(),
                'logrotate_producer_source_mismatch:' + name)
    environment = record('run/environment.json')
    require(environment['platform'].startswith('Linux-'), 'logrotate_linux_missing')
    pins = dict(re.findall(r'^([\w.-]+)==([^\s;]+)', read('reviewed-source/requirements.txt').decode(), re.M))
    require(bool(pins) and all(environment['versions'].get(name) == version for name, version in pins.items()),
            'logrotate_dependency_mismatch')
    acceptance = record('run/acceptance.json')
    require(acceptance['status'] == 'PASS_CONTROLLED_LINUX' and acceptance['production'] == 'NOT_RUN',
            'logrotate_scope_or_status_mismatch')
    counts = {}
    for name, preload in (('default', False), ('preload', True)):
        case = record('run/final/' + name + '/result.json')
        require(case['status'] == 'PASS' and case['preload'] is preload and case['mutant'] is None
                and case['production'] == 'NOT_RUN' and case['owned_master_stopped'] is True,
                'logrotate_positive_incomplete:' + name)
        require(len(set(case['workers'])) == 2 and len(set(case['replacement_workers'])) == 1
                and not set(case['workers']) & set(case['replacement_workers']), 'logrotate_workers_incomplete:' + name)
        for path, expected in case['source_sha256'].items():
            require(path in sources and source.get(path) == expected, 'logrotate_case_source_mismatch:' + name)
        require(set(case['source_sha256']) == {'app/logging_config.py', 'app/gunicorn_logger.py',
                                              'gun.py', 'scripts/verify_logrotate_linux.py'},
                'logrotate_case_source_missing:' + name)
        proof = case['proof']
        require(case['requests'] > 0 and proof['records'] == dict.fromkeys(('info', 'error', 'access'), case['requests'])
                and all(proof[key] == 0 for key in ('missing', 'duplicate', 'invalid_json'))
                and all(len(proof['files'][kind]) >= 2 for kind in ('info', 'error', 'access')),
                'logrotate_record_proof_incomplete:' + name)
        require(all('run/final/' + name + '/logs/' + filename in members
                    for files in proof['files'].values() for filename in files), 'logrotate_raw_logs_missing:' + name)
        counts[name] = case['requests']
    for name, reason in (('no-watch', 'inode_not_replaced'), ('no-access', 'record_multiset_mismatch:access')):
        case = record('run/final/' + name + '/result.json')
        console = read('run/final/' + name + '.console').decode()
        require(case['status'] == 'ERROR' and case['mutant'] == name and case['owned_master_stopped'] is True
                and console.rstrip().splitlines()[-1] == 'AssertionError: ' + reason,
                'logrotate_negative_reason_mismatch:' + name)
        require(acceptance['cases'][name] == {'status': 'EXPECTED_REJECTION', 'reason': reason},
                'logrotate_negative_summary_mismatch:' + name)
    policy = record('run/final/policy-observed/result.json')
    require(policy['status'] == 'PASS' and policy['production'] == policy['cron_daemon'] == 'NOT_RUN'
            and set(policy['checks']) == {'hourly_due_only_and_daily_same_day_preserved',
                                         'retention_7_15_7_and_www_data_0640',
                                         'actual_hourly_runner_lock_contention_and_recovery',
                                         'real_unprivileged_reopen_denied_hint_and_recovery'}, 'logrotate_policy_incomplete')
    require(bool(read('run/final/policy-observed/commands.jsonl')), 'logrotate_policy_commands_missing')
    for name, count in (('info', 7), ('error', 15), ('access', 7)):
        row = policy['retention'][name]
        require((row['archives'], row['uid'], row['gid'], row['mode']) == (count, 33, 33, '0640'),
                'logrotate_policy_retention_or_permissions:' + name)
    cleanup = record('run/cleanup.json')
    require(cleanup['status'] == 'PASS' and cleanup['remaining_owned_containers'] == []
            and cleanup['remaining_gunicorn_pids_before_cleanup'] == [], 'logrotate_cleanup_incomplete')
    require(acceptance['policy'] == policy and acceptance['cleanup'] == cleanup
            and acceptance['total_requests'] == sum(counts.values())
            and acceptance['total_correlated_records'] == sum(counts.values()) * 3,
            'logrotate_summary_mismatch')
    return {'status': 'PASS_CONTROLLED_LINUX', 'production': 'NOT_RUN', 'requests': counts,
            'source_scope': list(sources) + ['app/request_tracking.py'],
            'boundary': 'Reviewed Linux proof replay and current feature-source comparison; not a new Linux run or full B8 runtime'}


def validate_logrotate_archive(path):
    require(path.is_file(), 'logrotate_archive_missing')
    require(digest(path) == LOGROTATE_ARCHIVE_SHA256, 'logrotate_archive_hash_mismatch')
    # Read only: never extract paths or execute archived code.
    with tarfile.open(path, 'r:gz') as archive:
        entries = archive.getmembers()
        names = [entry.name for entry in entries]
        require(len(names) == len(set(names)) and all(entry.isfile() and not Path(entry.name).is_absolute()
                and '..' not in Path(entry.name).parts for entry in entries), 'logrotate_archive_unsafe_members')
        members = {entry.name: archive.extractfile(entry).read() for entry in entries}
    result = validate_logrotate_members(members)
    result.update(archive_sha256=digest(path), members_verified=len(members) - 1)
    return result


def acceptance_state(logrotate, *, runtime):
    """A local repair closes neither production deployment nor full binary rollback."""
    blockers = ['actual_partner_and_gateway_evidence', 'paired_binary_deployment_rollback',
                'production_logrotate_deployment']
    if logrotate['status'] == 'NOT_RUN':
        blockers.insert(0, 'current_logrotate_evidence_missing')
    return {'status': 'PASS_LOCAL_CONTRACTS' if runtime else 'PASS_LOGROTATE_CONTRACTS',
            'overall': 'PARTIAL_ACCEPTANCE', 'production': 'NOT_RUN',
            'runtime': 'PASS_CURRENT_SOURCE' if runtime else 'NOT_RECERTIFIED',
            'logrotate': logrotate, 'production_blockers': blockers}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--gates-dir', type=Path)
    parser.add_argument('--execution-dir', type=Path)
    parser.add_argument('--browser-evidence', type=Path)
    parser.add_argument('--controlled-evidence', type=Path)
    parser.add_argument('--inventory-only', action='store_true')
    parser.add_argument('--logrotate-archive', type=Path, help='reviewed immutable Linux proof archive')
    parser.add_argument('--logrotate-only', action='store_true',
                        help='source contracts + logrotate proof only; full B8 runtime NOT_RECERTIFIED')
    args = parser.parse_args()
    output = args.output_dir.resolve()
    require(not output.exists() or not any(output.iterdir()), 'output_not_empty')
    output.mkdir(parents=True, exist_ok=True)
    before = inspect_environment(ROOT)
    result = {'status': 'ERROR', 'production': 'NOT_RUN', 'overall': 'NOT_ACCEPTED',
              'runtime': 'NOT_RECERTIFIED',
              'boundary': 'source-reviewed caller contracts + delegated runtime proofs; not per-candidate browser execution'}
    try:
        require(not (args.inventory_only and args.logrotate_only), 'conflicting_acceptance_modes')
        require(not args.logrotate_only or (args.logrotate_archive and not any(
            (args.gates_dir, args.execution_dir, args.browser_evidence, args.controlled_evidence))),
            'logrotate_only_requires_archive_without_runtime')
        candidates, route_rows, logs = inventory(), routes(), logging_inventory()
        (output / 'inventory.json').write_text(json.dumps({'candidates': candidates, 'routes': route_rows,
                                                         'logging': logs}, indent=2) + '\n')
        result.update(candidates=len(candidates), route_methods=len(route_rows), logging_calls=len(logs))
        if args.inventory_only:
            result.update(status='INVENTORY_ONLY', overall='NOT_ACCEPTED')
        else:
            contract_sha = digest(CONTRACT)
            contract = load_contract()
            validate_contract(candidates, route_rows, contract)
            logrotate = {'status': 'NOT_RUN', 'production': 'NOT_RUN'}
            if args.logrotate_archive:
                logrotate = validate_logrotate_archive(args.logrotate_archive)
            # Persist scoped success even if unrelated old runtime evidence is rejected below.
            result['logrotate'] = logrotate
            if not args.logrotate_only:
                require(all((args.gates_dir, args.execution_dir, args.browser_evidence, args.controlled_evidence)),
                        'required_runtime_evidence_missing')
                groups, counts = validate_runtime(contract, args.gates_dir, args.execution_dir,
                                                  args.browser_evidence, args.controlled_evidence)
                result.update(evidence_groups=groups, counts=counts)
            require(digest(CONTRACT) == contract_sha, 'review_contract_changed_during_run')
            result.update(acceptance_state(logrotate, runtime=not args.logrotate_only))
            result.update(contract_sha256=contract_sha,
                          classifications=dict(Counter(row['classification'] for row in contract['callers'])))
        require(before['source_sha256'] == inspect_environment(ROOT)['source_sha256'], 'source_changed_during_run')
        result['source_sha256'] = before['source_sha256']
        return 0
    except Exception as exc:
        result.update(status='ERROR', reason=str(exc), overall='NOT_ACCEPTED')
        raise
    finally:
        (output / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        print(json.dumps({key: value for key, value in result.items() if key not in ('source_sha256', 'evidence_groups')}))


if __name__ == '__main__':
    sys.exit(main())
