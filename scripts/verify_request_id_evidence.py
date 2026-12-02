#!/usr/bin/env python3
"""Verify archived B0 caller/batch/source guards, not current application behavior.

Default source identity is read from recorded Git objects. --source-tree adds a
strict B0 environment precondition; a later working tree must not pass it.
Historical artifacts/tools are read-only. No application imports or network.
"""
import argparse
import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EVIDENCE = ROOT / 'doc/qa/evidence/request-id-b0-2026-11-05'
SCOPE = 'archived B0 caller/batch/source guards; not current application behavior or full B0 acceptance'


class GuardFailure(Exception):
    def __init__(self, reason, subject):
        self.reason = reason
        self.subject = subject
        super().__init__(reason + ': ' + subject)


def check_callers(candidates, callers):
    expected = [row['id'] for row in candidates]
    actual = [row['id'] for row in callers]
    if len(expected) != len(set(expected)):
        raise GuardFailure('candidate_duplicate', 'candidate_ids')
    if len(actual) != len(set(actual)):
        duplicate = next(value for value in actual if actual.count(value) > 1)
        raise GuardFailure('caller_duplicate', duplicate)
    if set(expected) != set(actual):
        subject = sorted(set(expected) ^ set(actual))[0]
        raise GuardFailure('caller_set', subject)
    for row in callers:
        if not row.get('batch') or not row['batch'].strip():
            raise GuardFailure('batch_missing', row['id'])
        if not all(row.get(key) for key in ('context_owner', 'target', 'review_status')):
            raise GuardFailure('caller_metadata', row['id'])


def check_source_hashes(expected, actual):
    if set(expected) != set(actual):
        raise GuardFailure('source_set', sorted(set(expected) ^ set(actual))[0])
    for name in sorted(expected):
        if expected[name] != actual[name]:
            raise GuardFailure('source_hash', name)


def verify_guards(data):
    candidates, callers, expected, actual = data
    check_callers(candidates, callers)
    check_source_hashes(expected, actual)


def expect_rejection(data, transform, reason, subject, validator=None):
    validator = validator or verify_guards
    mutated = copy.deepcopy(data)
    transform(mutated)
    if mutated == data:
        raise GuardFailure('mutation_not_applied', subject)
    try:
        validator(mutated)
    except GuardFailure as error:
        if error.reason != reason or error.subject != subject:
            raise GuardFailure('negative_wrong_reason', subject) from error
        return
    # Other exceptions deliberately escape: a broken checker is not a rejection.
    raise GuardFailure('negative_not_rejected', subject)


def run_guard_suite(data, validator=None):
    validator = validator or verify_guards
    validator(data)  # The same real rules must accept the unmodified control.
    candidates, callers, expected, actual = data
    if not callers or not expected:
        raise GuardFailure('empty_control', 'guard_suite')
    caller_id = callers[-1]['id']
    batch_id = callers[0]['id']
    source = sorted(expected)[0]
    expect_rejection(data, lambda value: value[1].pop(), 'caller_set', caller_id, validator)
    expect_rejection(data, lambda value: value[1][0].update(batch=''), 'batch_missing', batch_id, validator)
    # A guaranteed different value, even for a synthetic all-zero fixture hash.
    replacement = '0' * 64 if expected[source] != '0' * 64 else '1' * 64
    expect_rejection(data, lambda value: value[2].update({source: replacement}),
                     'source_hash', source, validator)
    return ['missing_caller', 'missing_batch', 'wrong_source_hash']


def source_files(root):
    patterns = ('app/**/*.py', 'app/templates/**/*.html', 'app/static/js/**/*.js', 'datas/model/*.py')
    return {str(path.relative_to(root)) for pattern in patterns for path in root.glob(pattern)
            if path.is_file()} | {
        name for name in ('config.py', 'configs.py') if (root / name).is_file()
    }


def load_inputs(evidence, repository, source_tree=None):
    work = json.loads((evidence / 'worktree-baseline.json').read_text())
    patch = hashlib.sha256((evidence / 'tracked-working-tree.patch').read_bytes()).hexdigest()
    if patch != work['tracked_patch_sha256']:
        raise GuardFailure('patch_checksum', 'tracked-working-tree.patch')
    expected = work['source_sha256']
    if source_tree is not None:
        if source_files(source_tree) != set(expected):
            raise GuardFailure('environment_mismatch', 'source_file_set')
        observed = {name: hashlib.sha256((source_tree / name).read_bytes()).hexdigest()
                    for name in expected}
        if observed != expected:
            changed = next(name for name in sorted(expected) if observed[name] != expected[name])
            raise GuardFailure('environment_mismatch', changed)
    # Archive validation is intentionally independent of the current worktree.
    actual = {}
    for name in expected:
        blob = subprocess.check_output(['git', 'show', work['head'] + ':' + name],
                                       cwd=repository, stderr=subprocess.PIPE)
        actual[name] = hashlib.sha256(blob).hexdigest()
    candidates = json.loads((evidence / 'browser-candidates.json').read_text())['rows']
    callers = json.loads((evidence / 'caller-contracts.json').read_text())['rows']
    return candidates, callers, expected, actual


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence-dir', type=Path, default=EVIDENCE)
    parser.add_argument('--source-tree', type=Path, help='Require this source tree to match frozen B0 exactly')
    args = parser.parse_args(argv)
    strict = args.source_tree is not None
    try:
        data = load_inputs(args.evidence_dir.resolve(), ROOT,
                           args.source_tree.resolve() if strict else None)
        cases = run_guard_suite(data)
    except GuardFailure as error:
        not_run = error.reason == 'environment_mismatch'
        print(json.dumps({'status': 'NOT_RUN' if not_run else 'FAIL', 'scope': SCOPE,
                          'reason': error.reason, 'subject': error.subject,
                          'negative_suite': 'not_run' if not_run else 'not_certified'}))
        return 2 if not_run else 1
    except Exception as error:
        print(json.dumps({'status': 'ERROR', 'scope': SCOPE, 'reason': 'checker_error',
                          'error_type': type(error).__name__, 'negative_suite': 'not_certified'}))
        return 2
    print(json.dumps({'status': 'PASS', 'scope': SCOPE, 'source_identity': 'recorded Git objects',
                      'strict_source_tree_checked': strict, 'positive_control': 'PASS',
                      'negative_cases': cases, 'source_count': len(data[2])}))
    return 0


if __name__ == '__main__':
    sys.exit(main())
