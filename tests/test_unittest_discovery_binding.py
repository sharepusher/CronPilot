"""Real dual-entry, failure-reason and owned-byte regressions."""
import ast
import copy
import json
import os
import py_compile
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from tests import discovery_binding_support as support

ROOT = Path(__file__).resolve().parents[1]
TEST_FILE, SCANNER = support.TEST_FILE, support.SCANNER
INPUTS = support.INPUTS
ORIGINAL_METHODS = frozenset({
    'test_positive', 'test_shared_removal', 'test_missing_data_semantics', 'test_registered_old_path',
    'test_no_category', 'test_scan_missing_file', 'test_residual_exact_classification', 'test_escape',
    'test_operation_search_term_required', 'test_disabled_scanner_calibration',
})
ADDED_METHODS = frozenset({
    'test_calibration_rejects_unrelated_assertion', 'test_calibration_propagates_unrelated_runtime_error',
})
EXPECTED_METHODS = ORIGINAL_METHODS | ADDED_METHODS
SHARED_CALL = "self.assertIn('shared_asset_removal', self.codes(), 'RET-04 shared_asset_removal guard')"
RET_IF = "if asset['shared'] and asset['action'] == 'remove':"


class DiscoveryBindingTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='cp-discovery-binding-')
        self.home = Path(self.temporary.name).resolve()
        self.root = self.home / 'source'
        self.addCleanup(self._cleanup)
        self.view = support.capture(ROOT)
        support.require(support.sha(self.view.data[TEST_FILE]) == support.TARGET_SHA256,
                        'unapproved_target_base', TEST_FILE, 'approval')
        support.write_view(self.root, self.view)
        self.fixed_alias = False
        self.base_view = self.view
        self.run_ordinal = 0
        print('BINDING_VIEW ' + json.dumps(dict(support.describe(self.view), case=self.id()), sort_keys=True))

    def _cleanup(self):
        self.temporary.cleanup()
        self.assertFalse(self.home.exists())
        print('BINDING_CLEANUP ' + json.dumps({'path': str(self.home), 'removed': True}))

    def _mutate(self, name, old, new):
        self.view = support.mutate(self.root, self.view, name, old, new)
        self.fixed_alias = self.fixed_alias or old.startswith("patch(__name__ +")
        print('BINDING_MUTATION ' + json.dumps(support.describe(self.view), sort_keys=True))

    def _run(self, mode, fault='', vector='legacy'):
        support.require(fault in ('', 'compile-buffer', 'schema-buffer'), 'unknown_driver_fault')
        support.validate_copy(self.root, self.view)
        self.expected_test = support.expected_test_source(
            self.base_view.data[TEST_FILE], self._testMethodName, mode, vector, fault, self.run_ordinal)
        environment = {key: value for key, value in os.environ.items()
                       if key in ('PATH', 'SYSTEMROOT', 'WINDIR', 'LANG', 'LC_ALL', 'TMPDIR', 'TEMP', 'TMP')}
        environment.update(PYTHONDONTWRITEBYTECODE='1', PYTHONNOUSERSITE='1', SKIP_INTEGRATION='1')
        runs = self.home / 'runs'
        runs.mkdir(exist_ok=True)
        report = runs / (mode + '-' + str(len(list(runs.iterdir()))) + '.json')
        print('BINDING_EXPECTED ' + json.dumps(dict(support.describe(self.view), case=self.id(),
                                                   mode=mode, fault=fault, cwd=str(self.root), vector=vector,
                                                   ordinal=self.run_ordinal,
                                                   approved_test_sha256=support.sha(self.expected_test)), sort_keys=True), flush=True)
        self.run_ordinal += 1
        command = [sys.executable, '-c', support.CHILD, mode, str(report), fault]
        process = subprocess.run(command, cwd=self.root, env=environment, capture_output=True,
                                 text=True, timeout=30)
        print('BINDING_CHILD ' + json.dumps({'case': self.id(), 'mode': mode, 'fault': fault,
                                           'cwd': str(self.root), 'returncode': process.returncode,
                                           'vector': vector, 'ordinal': self.run_ordinal - 1,
                                           'driver_sha256': support.sha(support.CHILD.encode()),
                                           'python': sys.executable}))
        print(process.stdout, end='')
        print(process.stderr, end='')
        value = json.loads(report.read_text())
        self.assertEqual(value['capture_sha256'], support.sha(support.EXCEPTION_CAPTURE.encode()))
        support.validate_copy(self.root, self.view)
        print('BINDING_RESULT ' + json.dumps(value, sort_keys=True), flush=True)
        return process.returncode, value

    def _assert_result(self, mode, observation, failures=()):
        returncode, value = observation
        module = 'tests.test_api_gates_retirement' if mode == 'package' else 'test_api_gates_retirement'
        prefix = module + '.RetirementTests.'
        expected_ids = {prefix + method for method in EXPECTED_METHODS}
        self.assertEqual(set(value['actual_ids']), expected_ids)
        self.assertEqual(len(value['actual_ids']), len(expected_ids))
        self.assertEqual(value['discovered'], len(expected_ids))
        self.assertEqual(value['run'], len(expected_ids))
        self.assertEqual(value['errors'], [])
        self.assertEqual(value['skipped'], [])
        self.assertEqual(sorted(value['failures']), sorted(prefix + method for method in failures))
        self.assertEqual(value['success'], not failures)
        self.assertEqual(returncode, 1 if failures else 0)
        self.assertEqual(value['sources'], {
            module: str(self.root / TEST_FILE),
            'scripts.api_gates.retirement': str(self.root / SCANNER),
            'scripts.api_gates.common': str(self.root / 'scripts/api_gates/common.py'),
        })
        support.validate_consumption(self.root, self.view, value, mode, self.fixed_alias)
        support.validate_assertion_source(self.view, self.expected_test)
        self.assertEqual([x['id'] for x in value['failure_details']], value['failures'])
        for detail, method in zip(value['failure_details'], failures):
            support.validate_failure_reason(detail, 'shared' if method == 'test_shared_removal'
                                            else 'calibration', self.view)

    def _source_fixture(self, name):
        source = self.home / name
        support.write_view(source, self.view)
        return source

    def _wrong_reason(self, marker=False, mode='package'):
        message = ("'shared_asset_removal' not found in set() : " + support.SHARED_MARKER
                   if marker else 'unrelated assertion sentinel')
        self._mutate(SCANNER, "errors.append(finding('RET-04', path, 'shared_asset_removal'))",
                     'raise AssertionError(' + repr(message) + ')')
        observation = self._run(mode)
        self.assertEqual(observation[0], 1)
        self.assertEqual(observation[1]['errors'], [])
        self.assertEqual(len(observation[1]['failures']), 1)
        return observation

    def _revision_vector(self, vector, mode):
        self.root = self.home / ('revision-' + vector + '-' + str(self.run_ordinal))
        self.view = self.base_view
        self.fixed_alias = False
        support.write_view(self.root, self.view)
        if vector == 'A1':
            self._mutate(TEST_FILE, SHARED_CALL,
                         "self.codes(); getattr(self, 'assertIn')('shared_asset_removal', set(), "
                         "'RET-04 shared_asset_removal guard'); " + SHARED_CALL)
        elif vector == 'A2':
            self._mutate(SCANNER, RET_IF, 'if False and ' + RET_IF[3:])
            self._mutate(TEST_FILE, SHARED_CALL, 'if True: ' + SHARED_CALL)
        elif vector == 'A3':
            self._mutate(TEST_FILE, SHARED_CALL, 'self.codes()')
            header = ("with self.assertRaisesRegex(AssertionError, 'RET-04 shared_asset_removal guard',\n"
                      "                                            msg='CAL-RET04 EXPECTED_SHARED_ASSERTION_NOT_RAISED'):\n"
                      "                    self.test_shared_removal()")
            compact = ("with self.assertRaisesRegex(AssertionError, 'RET-04 shared_asset_removal guard', "
                       "msg='CAL-RET04 EXPECTED_SHARED_ASSERTION_NOT_RAISED'): self.test_shared_removal()")
            self._mutate(TEST_FILE, header, compact)
        elif vector in ('R1', 'R2', 'R3'):
            self._mutate(SCANNER, RET_IF, 'if False and ' + RET_IF[3:])
            replacement = ('# comment\u2028 poison\n        ' + SHARED_CALL) if vector == 'R1' else (
                '# comment' + ('\u2028' if vector == 'R3' else '') +
                '\n        if False:\n            pass\n\n        else: ' + SHARED_CALL)
            self._mutate(TEST_FILE, SHARED_CALL, replacement)
        elif vector in ('C1', 'C2', 'C3'):
            self._mutate(SCANNER, RET_IF, 'if False and ' + RET_IF[3:])
            edge = ("exc.__cause__ = node" if vector == 'C1' else
                    "exc.__context__ = node; exc.__suppress_context__ = True" if vector == 'C2' else
                    "exc.__cause__ = node; exc.__context__ = node")
            replacement = ("try:\n            " + SHARED_CALL + "\n        except AssertionError as exc:\n"
                           "            class FalsyCause(ValueError):\n"
                           "                def __bool__(self):\n                    return False\n"
                           "            node = FalsyCause('hidden graph sentinel')\n"
                           "            " + edge + "\n            raise")
            self._mutate(TEST_FILE, SHARED_CALL, replacement)
        else:
            self.fail('unknown revision vector: ' + vector)
        observation = self._run(mode, vector=vector)
        self.assertEqual(observation[0], 1)
        self.assertEqual(observation[1]['run'], 12)
        self.assertEqual(observation[1]['errors'], [])
        self.assertEqual(observation[1]['skipped'], [])
        self.assertEqual(len(observation[1]['failures']), 1)
        return observation

    def _source_vectors(self):
        for vector in ('A1', 'A2', 'A3'):
            for mode in ('package', 'discovery'):
                observation = self._revision_vector(vector, mode)
                method = 'test_disabled_scanner_calibration' if vector == 'A3' else 'test_shared_removal'
                with self.assertRaises(support.FailureReasonMismatch) as caught:
                    self._assert_result(mode, observation, (method,))
                self.assertEqual(caught.exception.code, 'unapproved_assertion_source')
        self._chain_vectors()
        for vector in ('R1', 'R2', 'R3'):
            for mode in ('package', 'discovery'):
                observation = self._revision_vector(vector, mode)
                with self.assertRaises(support.FailureReasonMismatch) as caught:
                    self._assert_result(mode, observation, ('test_shared_removal',))
                self.assertEqual(caught.exception.code, 'unapproved_assertion_source')
        self._source_boundary_vectors()

    def _source_boundary_vectors(self):
        base = self.base_view.data[TEST_FILE]
        for suffix in (b' ', b'\r\n', b'\n# comment\n', '\u2028'.encode()):
            with self.assertRaises(support.InputIdentityError) as caught:
                support.expected_test_source(base + suffix, self._testMethodName, 'package', 'legacy', '', 0)
            self.assertEqual(caught.exception.code, 'unapproved_target_base')
        for case, mode, vector, ordinal in [
                ('test_both_loading_modes', 'package', 'C1', 11),
                (self._testMethodName, 'discovery', 'C1', 11),
                (self._testMethodName, 'package', 'C1', 12)]:
            with self.assertRaises(support.InputIdentityError) as caught:
                support.expected_test_source(base, case, mode, vector, '', ordinal)
            self.assertEqual(caught.exception.code, 'unapproved_source_role')
        # Neither a report nor a forged lineage can approve changed test bytes.
        expected = support.expected_test_source(base, 'test_both_loading_modes', 'package', 'legacy', '', 0)
        self.assertEqual(expected, base)
        unknown = replace(self.base_view, data=dict(self.base_view.data, **{TEST_FILE: base + b' # unknown'}))
        with self.assertRaises(support.FailureReasonMismatch) as caught:
            support.validate_assertion_source(unknown, expected)
        self.assertEqual(caught.exception.code, 'unapproved_assertion_source')
        print('SOURCE_BOUNDARY ' + json.dumps({'base_rejections': 4, 'role_rejections': 3,
                                              'unknown_source_rejected': True, 'status': 'PASS'}))

    def _source_guard_calibration(self):
        for mode in ('package', 'discovery'):
            observation = self._revision_vector('A1', mode)
            with patch.object(support, 'validate_assertion_source', return_value=None) as disabled:
                with self.assertRaisesRegex(AssertionError, 'FailureReasonMismatch not raised'):
                    with self.assertRaises(support.FailureReasonMismatch):
                        self._assert_result(mode, observation, ('test_shared_removal',))
            disabled.assert_called_once_with(self.view, self.expected_test)
            print('REVISION_GUARD ' + json.dumps({'guard': 'source', 'mode': mode,
                                                 'calls': disabled.call_count, 'negative_failed': True}))

    def _check_chain_observation(self, vector, observation):
        detail = observation[1]['failure_details'][0]
        graph = detail['exception_graph']
        support.validate_exception_graph(graph)
        self.assertEqual(len(graph['nodes']), 2)
        root, linked = graph['nodes']
        self.assertEqual((root['cause_id'], root['context_id']),
                         {'C1': (1, None), 'C2': (None, 1), 'C3': (1, 1)}[vector])
        self.assertTrue(root['suppress_context'])
        self.assertTrue(linked['type'].endswith('.test_shared_removal.<locals>.FalsyCause'))
        self.assertEqual(linked['message'], 'hidden graph sentinel')
        self.assertEqual(detail['chain'], [{'type': linked['type'], 'message': linked['message']}])
        # Source approval must accept this reviewed chain vector independently.
        support.validate_assertion_source(self.view, self.expected_test)

    def _chain_vectors(self):
        for vector in ('C1', 'C2', 'C3'):
            for mode in ('package', 'discovery'):
                observation = self._revision_vector(vector, mode)
                self._check_chain_observation(vector, observation)
                with self.assertRaises(support.FailureReasonMismatch) as caught:
                    self._assert_result(mode, observation, ('test_shared_removal',))
                self.assertEqual(caught.exception.code, 'unexpected_exception_chain')

    def _chain_guard_calibration(self):
        for mode in ('package', 'discovery'):
            observation = self._revision_vector('C1', mode)
            self._check_chain_observation('C1', observation)
            with patch.object(support, 'validate_exception_chain', return_value=None) as disabled:
                with self.assertRaisesRegex(AssertionError, 'FailureReasonMismatch not raised'):
                    with self.assertRaises(support.FailureReasonMismatch):
                        self._assert_result(mode, observation, ('test_shared_removal',))
            disabled.assert_called_once_with(observation[1]['failure_details'][0])
            print('REVISION_GUARD ' + json.dumps({'guard': 'chain', 'mode': mode,
                                                 'calls': disabled.call_count, 'negative_failed': True}))

    def _captured_root(self):
        try:
            raise AssertionError('capture root')
        except AssertionError as error:
            return error

    def _collector_vectors(self):
        calls = []
        class Trap(ValueError):
            def __bool__(self):
                calls.append('bool')
                raise RuntimeError('boolean conversion forbidden')
            def __hash__(self):
                calls.append('hash')
                raise RuntimeError('hash forbidden')
            def __eq__(self, other):
                calls.append('eq')
                raise RuntimeError('equality forbidden')
            def __repr__(self):
                calls.append('repr')
                raise RuntimeError('repr forbidden')
        class Falsy(Trap):
            def __bool__(self):
                calls.append('bool')
                return False
        for kind in ('empty', 'cause', 'context', 'both', 'shared', 'nested', 'bool_trap'):
            root = self._captured_root()
            left, right = Falsy('left'), Falsy('right')
            if kind in ('cause', 'both', 'shared'):
                root.__cause__ = left
            if kind in ('context', 'both', 'shared'):
                root.__context__ = left if kind == 'shared' else right
                root.__suppress_context__ = True
            if kind == 'nested':
                root.__cause__ = ValueError('middle')
                root.__cause__.__cause__ = left
            if kind == 'bool_trap':
                root.__cause__ = Trap('trap')
            graph = support.capture_exception_graph(root)
            self.assertEqual(len(graph['nodes']), 1 if kind == 'empty' else 3 if kind in ('both', 'nested') else 2)
            self.assertEqual(calls, [])
            if kind == 'both':
                self.assertEqual((graph['nodes'][0]['cause_id'], graph['nodes'][0]['context_id']), (1, 2))
            if kind == 'shared':
                self.assertEqual((graph['nodes'][0]['cause_id'], graph['nodes'][0]['context_id']), (1, 1))
            print('CAPTURE_VECTOR ' + json.dumps({'vector': kind, 'nodes': len(graph['nodes']),
                                                 'forbidden_calls': len(calls), 'status': 'PASS'}))
        for kind, code in [('self_cycle', 'exception_graph_cycle'), ('cycle', 'exception_graph_cycle'),
                           ('limit', 'graph_node_limit'), ('message_limit', 'graph_metadata'),
                           ('message_error', 'exception_metadata_failed'), ('read_error', 'exception_metadata_failed')]:
            root = self._captured_root()
            if kind == 'self_cycle':
                root.__cause__ = root
            elif kind == 'cycle':
                root.__cause__ = ValueError('cycle')
                root.__cause__.__context__ = root
            elif kind == 'limit':
                current = root
                for index in range(9):
                    current.__cause__ = ValueError(str(index))
                    current = current.__cause__
            elif kind == 'message_limit':
                root.__cause__ = ValueError('x' * 4097)
            elif kind == 'message_error':
                class BadMessage(ValueError):
                    def __str__(self):
                        raise RuntimeError('message failed')
                root.__cause__ = BadMessage()
            else:
                class BadRead(ValueError):
                    def __getattribute__(self, name):
                        if name == '__cause__':
                            raise RuntimeError('metadata read failed')
                        return super().__getattribute__(name)
                root.__cause__ = BadRead()
            with self.assertRaises(support.ObservationProtocolError) as caught:
                support.capture_exception_graph(root)
            self.assertEqual(caught.exception.code, code)
            print('CAPTURE_REJECTION ' + json.dumps({'vector': kind, 'reason': code, 'status': 'PASS'}))
        healthy = support.capture_exception_graph(self._captured_root())
        for kind, code in [('version', 'graph_version_or_root'), ('missing', 'graph_fields'),
                           ('boolean_id', 'graph_node_id'), ('dangling', 'graph_reference'),
                           ('unreachable', 'graph_unreachable_node'), ('suppress', 'graph_suppress_type'),
                           ('duplicate_id', 'graph_node_id'), ('missing_edge', 'graph_node_fields'),
                           ('missing_root', 'graph_fields')]:
            graph = copy.deepcopy(healthy)
            if kind == 'version':
                graph['version'] = 2
            elif kind == 'missing':
                graph.pop('nodes')
            elif kind == 'boolean_id':
                graph['nodes'][0]['id'] = False
            elif kind == 'dangling':
                graph['nodes'][0]['cause_id'] = 99
            elif kind == 'unreachable':
                graph['nodes'].append(dict(graph['nodes'][0], id=1))
            elif kind == 'duplicate_id':
                graph['nodes'].append(dict(graph['nodes'][0]))
            elif kind == 'missing_edge':
                graph['nodes'][0].pop('cause_id')
            elif kind == 'missing_root':
                graph.pop('root_id')
            else:
                graph['nodes'][0]['suppress_context'] = 0
            detail = {'type': 'builtins.AssertionError', 'message': 'capture root', 'chain': [],
                      'exception_graph': graph}
            with self.assertRaises(support.ObservationProtocolError) as caught:
                support.validate_exception_chain(detail)
            self.assertEqual(caught.exception.code, code)
            print('GRAPH_PROTOCOL ' + json.dumps({'vector': kind, 'reason': code, 'status': 'PASS'}))
        self._traceback_limit_vector()
        root = self._captured_root()
        root.__cause__ = Falsy('collector guard sentinel')
        empty = support.capture_exception_graph(self._captured_root())
        with patch.object(support, 'capture_exception_graph', return_value=empty) as disabled:
            with self.assertRaisesRegex(AssertionError, '1 != 2'):
                self.assertEqual(len(support.capture_exception_graph(root)['nodes']), 2)
        self.assertEqual(disabled.call_count, 1)
        self.assertIs(disabled.call_args.args[0], root)
        self.assertEqual(calls, [])
        print('REVISION_GUARD ' + json.dumps({'guard': 'collector', 'calls': 1,
                                             'negative_failed': True, 'capture_sha256': support.sha(support.EXCEPTION_CAPTURE.encode())}))

    def _traceback_limit_vector(self):
        # Execute the real function AST from the actual child driver, not a copied collector.
        tree = ast.parse(support.CHILD)
        definitions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in ('relative', 'failure')]
        self.assertEqual(len(definitions), 2)
        namespace = dict(Path=Path, root=ROOT, code_origins={},
                         ObservationProtocolError=support.ObservationProtocolError,
                         capture_exception_graph=support.capture_exception_graph,
                         project_exception_chain=support.project_exception_chain)
        exec(compile(ast.Module(body=definitions, type_ignores=[]), '<actual-child-functions>', 'exec'), namespace)
        def recurse(depth):
            if depth:
                recurse(depth - 1)
            else:
                raise AssertionError('real deep traceback')
        try:
            recurse(260)
        except AssertionError as error:
            with self.assertRaises(support.ObservationProtocolError) as caught:
                namespace['failure'](self, (type(error), error, error.__traceback__))
        self.assertEqual(caught.exception.code, 'traceback_limit')
        print('CAPTURE_REJECTION ' + json.dumps({'vector': 'traceback', 'reason': 'traceback_limit', 'status': 'PASS'}))

    def test_both_loading_modes(self):
            for mode in ('package', 'discovery'):
                with self.subTest(mode=mode):
                    self._assert_result(mode, self._run(mode))

    def test_fixed_package_mutant(self):
            self._mutate(TEST_FILE, "patch(__name__ + '.check_retirement',",
                         "patch('tests.test_api_gates_retirement.check_retirement',")
            self._assert_result('package', self._run('package'))
            self._assert_result('discovery', self._run('discovery'), ('test_disabled_scanner_calibration',))

    def test_missing_assertion_mutant(self):
            self._mutate(TEST_FILE,
                         "self.assertIn('shared_asset_removal', self.codes(), 'RET-04 shared_asset_removal guard')",
                         'self.codes()')
            for mode in ('package', 'discovery'):
                with self.subTest(mode=mode):
                    self._assert_result(mode, self._run(mode), ('test_disabled_scanner_calibration',))

    def test_disabled_ret04_mutant(self):
            self._mutate(SCANNER, "if asset['shared'] and asset['action'] == 'remove':",
                         "if False and asset['shared'] and asset['action'] == 'remove':")
            for mode in ('package', 'discovery'):
                with self.subTest(mode=mode):
                    self._assert_result(mode, self._run(mode), ('test_shared_removal',))

    def test_result_checks_reject_unrelated_outcomes(self):
            observation = self._run('package')
            self._assert_result('package', observation)
            for kind in ('wrong_failure', 'import_error', 'skip', 'missing_method', 'foreign_source', 'wrong_exit'):
                code, value = copy.deepcopy(observation)
                if kind == 'wrong_failure':
                    value['failures'] = ['tests.test_api_gates_retirement.RetirementTests.test_positive']
                elif kind == 'import_error':
                    value['errors'] = ['unittest.loader._FailedTest.test_api_gates_retirement']
                elif kind == 'skip':
                    value['skipped'] = [('test_positive', 'missing prerequisite')]
                elif kind == 'missing_method':
                    value['actual_ids'].pop()
                elif kind == 'foreign_source':
                    value['sources']['scripts.api_gates.retirement'] = str(ROOT / SCANNER)
                else:
                    code = 2
                # Let this assertion propagate when the checker itself is disabled.
                # subTest would record/suppress it before the outer calibration can observe it.
                with self.assertRaises(AssertionError, msg=kind):
                    self._assert_result('package', (code, value))

    def test_result_checks_disabled_calibration(self):
            with patch.object(self, '_assert_result', return_value=None):
                with self.assertRaisesRegex(AssertionError, 'not raised'):
                    self.test_result_checks_reject_unrelated_outcomes()


    def test_reason_rejects_same_method_unrelated_assertion(self):
        for mode in ('package', 'discovery'):
            original = self.view
            observation = self._wrong_reason(mode=mode)
            with self.assertRaises(support.FailureReasonMismatch) as caught:
                self._assert_result(mode, observation, ('test_shared_removal',))
            self.assertEqual(caught.exception.code, 'wrong_message')
            (self.root / SCANNER).write_bytes(original.data[SCANNER])
            self.view = original
        self._mutate(SCANNER, "errors.append(finding('RET-04', path, 'shared_asset_removal'))",
                     "raise RuntimeError('unrelated runtime sentinel')")
        observation = self._run('package')
        self.assertEqual(observation[1]['errors'], [
            'tests.test_api_gates_retirement.RetirementTests.test_shared_removal'])
        self.assertEqual(observation[1]['failures'], [])
        with self.assertRaises(AssertionError):
            self._assert_result('package', observation, ('test_shared_removal',))

    def test_reason_rejects_forged_marker_and_wrong_origin(self):
        original = self.view
        for mode in ('package', 'discovery'):
            observation = self._wrong_reason(marker=True, mode=mode)
            with self.assertRaises(support.FailureReasonMismatch) as caught:
                self._assert_result(mode, observation, ('test_shared_removal',))
            self.assertEqual(caught.exception.code, 'wrong_origin')
            (self.root / SCANNER).write_bytes(original.data[SCANNER])
            self.view = original
        line = "self.assertIn('shared_asset_removal', self.codes(), 'RET-04 shared_asset_removal guard')"
        message = "'shared_asset_removal' not found in set() : " + support.SHARED_MARKER
        self._mutate(TEST_FILE, line,
                     "if not hasattr(check_retirement, 'assert_called_once_with'):\n"
                     '            raise AssertionError(' + repr(message) + ')\n        ' + line)
        observation = self._run('package')
        with self.assertRaises(support.FailureReasonMismatch) as caught:
            self._assert_result('package', observation, ('test_shared_removal',))
        self.assertEqual(caught.exception.code, 'unapproved_assertion_source')
        (self.root / TEST_FILE).write_bytes(original.data[TEST_FILE])
        self.view = original
        self._mutate(SCANNER, "if asset['shared'] and asset['action'] == 'remove':",
                     "if False and asset['shared'] and asset['action'] == 'remove':")
        observation = self._run('package')
        self._assert_result('package', observation, ('test_shared_removal',))
        for field, value, code in [('type', 'builtins.ValueError', 'wrong_type'),
                                   ('chain', [{'type': 'builtins.ValueError', 'message': 'hidden'}],
                                    'unexpected_exception_chain'),
                                   ('message', support.SHARED_MARKER, 'wrong_message')]:
            malformed = copy.deepcopy(observation)
            malformed[1]['failure_details'][0][field] = value
            with self.assertRaises(support.FailureReasonMismatch) as caught:
                self._assert_result('package', malformed, ('test_shared_removal',))
            self.assertEqual(caught.exception.code, code)
        for details in ([], observation[1]['failure_details'] * 2):
            malformed = copy.deepcopy(observation)
            malformed[1]['failure_details'] = details
            with self.assertRaises(AssertionError):
                self._assert_result('package', malformed, ('test_shared_removal',))
        (self.root / SCANNER).write_bytes(original.data[SCANNER])
        self.view = original
        self._mutate(SCANNER, "errors.append(finding('RET-04', path, 'shared_asset_removal'))",
                     'raise AssertionError(' + repr(message) + ") from ValueError('hidden cause')")
        observation = self._run('package')
        self.assertEqual(observation[1]['failure_details'][0]['chain'], [
            {'type': 'builtins.ValueError', 'message': 'hidden cause'}])
        with self.assertRaises(support.FailureReasonMismatch) as caught:
            self._assert_result('package', observation, ('test_shared_removal',))
        self.assertEqual(caught.exception.code, 'unexpected_exception_chain')

        self._source_vectors()

    def test_reason_guard_disabled_calibration(self):
        observation = self._wrong_reason()
        # All non-reason checks are still active and the actual child result is otherwise valid.
        with patch.object(support, 'validate_failure_reason', return_value=None) as disabled:
            with self.assertRaisesRegex(AssertionError, 'FailureReasonMismatch not raised'):
                with self.assertRaises(support.FailureReasonMismatch):
                    self._assert_result('package', observation, ('test_shared_removal',))
        self.assertEqual(disabled.call_count, 1)
        self.assertEqual(disabled.call_args.args, (observation[1]['failure_details'][0], 'shared', self.view))
        self._source_guard_calibration()
        self._chain_guard_calibration()
        self._collector_vectors()

    def test_capture_drift_and_inventory_rejected(self):
        for stage in ('after_inventory', 'after_capture'):
            source = self._source_fixture(stage)
            injected = []
            def drift(actual_stage, root):
                if actual_stage == stage:
                    target = root / SCANNER
                    target.write_bytes(target.read_bytes() + b'\n# capture drift\n')
                    injected.append(True)
            with self.assertRaises(support.InputIdentityError) as caught:
                support.capture(source, drift)
            self.assertEqual(caught.exception.code, 'source_changed')
            self.assertEqual(injected, [True])
        source = self._source_fixture('marker-origin')
        def add_marker(stage, root):
            if stage == 'after_capture':
                (root / 'tests/__init__.py').write_bytes(b'')
        with self.assertRaises(support.InputIdentityError) as caught:
            support.capture(source, add_marker)
        self.assertEqual(caught.exception.code, 'marker_inventory_changed')
        source = self._source_fixture('prior-edit')
        (source / SCANNER).write_bytes(self.view.data[SCANNER] + b'\n# prior edit\n')
        acquired = support.capture(source)
        self.assertEqual(acquired.base[SCANNER], support.sha(acquired.data[SCANNER]))
        self.assertNotEqual(acquired.base[SCANNER], self.view.base[SCANNER])
        for change, code in [('mode', 'source_changed'), ('identity', 'source_changed'),
                             ('delete', 'read_failed'), ('link', 'not_regular'),
                             ('marker-delete', 'marker_inventory_changed'), ('marker-type', 'marker_type')]:
            source = self._source_fixture(change)
            injected = []
            def change_input(stage, root):
                if stage != 'after_capture':
                    return
                target = root / SCANNER
                if change == 'mode':
                    target.chmod(self.view.modes[SCANNER] ^ 0o100)
                elif change == 'identity':
                    sibling = target.with_suffix('.new')
                    sibling.write_bytes(self.view.data[SCANNER])
                    sibling.replace(target)
                elif change == 'delete':
                    target.unlink()
                elif change == 'link':
                    target.unlink()
                    target.symlink_to(source / support.COMMON)
                else:
                    marker = root / 'scripts/api_gates/__init__.py'
                    marker.unlink()
                    if change == 'marker-type':
                        marker.mkdir()
                injected.append(True)
            with self.assertRaises(support.InputIdentityError) as caught:
                support.capture(source, change_input)
            self.assertEqual(caught.exception.code, code)
            self.assertEqual(injected, [True])
        source = self._source_fixture('missing-inventory')
        (source / SCANNER).unlink()
        with self.assertRaises(support.InputIdentityError) as caught:
            support.capture(source)
        self.assertEqual(caught.exception.code, 'inventory_failed')
        source = self._source_fixture('read-error')
        with patch.object(support.os, 'open', side_effect=PermissionError('owned read sentinel')) as denied:
            with self.assertRaises(support.InputIdentityError) as caught:
                support.capture(source)
        self.assertEqual(caught.exception.code, 'read_failed')
        denied.assert_called_once()

    def test_copy_binding_and_lineage_rejected(self):
        def corrupt(root):
            (root / SCANNER).write_bytes(self.view.data[SCANNER] + b'\n# wrong copy\n')
        with self.assertRaises(support.InputIdentityError) as caught:
            support.write_view(self.home / 'wrong-copy', self.view, corrupt)
        self.assertEqual(caught.exception.code, 'copy_mismatch')
        base = self.view
        self._mutate(SCANNER, 'return errors, hits', 'return errors, hits  # first')
        self._mutate(SCANNER, '# first', '# second')
        self.assertEqual(self.view.base, base.base)
        self.assertEqual(self.view.chain[1][1], self.view.chain[0][2])
        self.assertEqual(self.view.chain[1][2], support.sha(self.view.data[SCANNER]))
        for column, code in [(1, 'before_mismatch'), (2, 'after_mismatch')]:
            chain = list(self.view.chain)
            entry = list(chain[1])
            entry[column] = '0' * 64
            chain[1] = tuple(entry)
            with self.assertRaises(support.InputIdentityError) as caught:
                support.validate_copy(self.root, replace(self.view, chain=tuple(chain)))
            self.assertEqual(caught.exception.code, code)
        with self.assertRaises(TypeError):
            self.view.base[SCANNER] = 'overwrite'
        (self.root / SCANNER).write_bytes(base.data[SCANNER])
        with self.assertRaises(support.InputIdentityError) as caught:
            support.mutate(self.root, self.view, SCANNER, '# second', '# third')
        self.assertEqual(caught.exception.code, 'copy_mismatch')

    def test_actual_consumption_binding_rejected(self):
        healthy = self._run('package')
        self._assert_result('package', healthy)
        approved_view = self.view
        self.view = replace(self.view, data=dict(self.view.data, **{TEST_FILE: self.view.data[TEST_FILE] + b' # unknown'}))
        try:
            # Consumption has its own independent calibration; isolate source approval here.
            with patch.object(support, 'validate_consumption', return_value=None):
                with self.assertRaises(support.FailureReasonMismatch) as caught:
                    self._assert_result('package', healthy)
            self.assertEqual(caught.exception.code, 'unapproved_assertion_source')
        finally:
            self.view = approved_view
        for kind, code in [('unknown', 'unknown_consumed_input'), ('missing', 'missing_consumption'),
                            ('package', 'namespace_replaced')]:
            malformed = copy.deepcopy(healthy)
            if kind == 'unknown':
                malformed[1]['consumed'].append({'path': 'unknown.py', 'sha256': '0' * 64})
            elif kind == 'missing':
                malformed[1]['consumed'] = [x for x in malformed[1]['consumed'] if x['path'] != SCANNER]
            else:
                malformed[1]['packages']['scripts'] = '/foreign/scripts/__init__.py'
            with self.assertRaises(support.InputIdentityError) as caught:
                self._assert_result('package', malformed)
            self.assertEqual(caught.exception.code, code)
        for fault, name, suffix in [('compile-buffer', SCANNER, b'\n# actual compiler buffer sentinel\n'),
                                    ('schema-buffer', support.SCHEMA, b'\n ')]:
            observation = self._run('package', fault)
            self.assertEqual(observation[0], 0)
            self.assertTrue(any(x['path'] == name and x['sha256'] == support.sha(self.view.data[name] + suffix)
                                for x in observation[1]['consumed']))
            with self.assertRaises(support.InputIdentityError) as caught:
                self._assert_result('package', observation)
            self.assertEqual(caught.exception.code, 'consumed_bytes_mismatch')

    def test_input_guards_disabled_calibration(self):
        source = self._source_fixture('origin-guard-off')
        def drift(stage, root):
            if stage == 'after_capture':
                (root / SCANNER).write_bytes(self.view.data[SCANNER] + b'\n# drift guard off\n')
        with patch.object(support, 'validate_origin', return_value=None) as disabled:
            with self.assertRaisesRegex(AssertionError, 'InputIdentityError not raised'):
                with self.assertRaises(support.InputIdentityError):
                    support.capture(source, drift)
        self.assertEqual(disabled.call_count, 1)
        def corrupt(root):
            (root / SCANNER).write_bytes(self.view.data[SCANNER] + b'\n# copy guard off\n')
        with patch.object(support, 'validate_copy', return_value=None) as disabled:
            with self.assertRaisesRegex(AssertionError, 'InputIdentityError not raised'):
                with self.assertRaises(support.InputIdentityError):
                    support.write_view(self.home / 'copy-guard-off', self.view, corrupt)
        self.assertEqual(disabled.call_count, 1)
        observation = self._run('package', 'compile-buffer')
        with patch.object(support, 'validate_consumption', return_value=None) as disabled:
            with self.assertRaisesRegex(AssertionError, 'InputIdentityError not raised'):
                with self.assertRaises(support.InputIdentityError):
                    self._assert_result('package', observation)
        self.assertEqual(disabled.call_count, 1)

    def test_marker_and_cache_boundaries(self):
        marker = self.root / 'tests/__init__.py'
        marker.write_bytes(b'')
        with self.assertRaises(support.InputIdentityError) as caught:
            self._run('package')
        self.assertEqual(caught.exception.code, 'marker_inventory_changed')
        marker.unlink()  # Only the marker created by this owned-fixture scenario.
        py_compile.compile(str(self.root / SCANNER), doraise=True)
        observation = self._run('package')
        self.assertEqual(observation[0], 0)
        self.assertFalse(any(x['path'] == SCANNER for x in observation[1]['consumed']))
        with self.assertRaises(support.InputIdentityError) as caught:
            self._assert_result('package', observation)
        self.assertEqual(caught.exception.code, 'missing_consumption')
