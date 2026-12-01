"""B8 reconciler calibration and actual final-response cache/legacy-sender controls."""
import copy
import hashlib
import json
import tarfile
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from flask import Flask, Response, stream_with_context

from app.request_tracking import register_request_tracking
from scripts.verify_request_id_acceptance import (
    CONTRACT,
    Rejection,
    acceptance_state,
    inventory,
    load_contract,
    validate_contract,
    validate_logrotate_archive,
    validate_logrotate_members,
    validate_runtime,
)


class TestLogrotateEvidenceOracle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.archive = Path(__file__).resolve().parents[1] / (
            'doc/qa/evidence/logrotate-linux-validation-2026-11-16/evidence.tar.gz')
        with tarfile.open(cls.archive) as archive:
            cls.members = {entry.name: archive.extractfile(entry).read() for entry in archive.getmembers()}

    def specimens(self, change=None):
        members = dict(self.members)
        if change:
            name, mutate = change
            data = json.loads(members[name])
            mutate(data)
            members[name] = json.dumps(data).encode()
        return members

    def seal(self, members):
        # Internal semantic calibration only: production CLI always pins original archive bytes.
        members['member-sha256.json'] = json.dumps({
            name: hashlib.sha256(value).hexdigest() for name, value in members.items()
            if name != 'member-sha256.json'}).encode()
        return members

    def test_reviewed_archive_and_scoped_status(self):
        result = validate_logrotate_archive(self.archive)
        self.assertEqual(result['members_verified'], 227)
        self.assertEqual(result['requests'], {'default': 560, 'preload': 656})
        scoped = acceptance_state(result, runtime=False)
        self.assertEqual(scoped['runtime'], 'NOT_RECERTIFIED')
        self.assertEqual(scoped['overall'], 'PARTIAL_ACCEPTANCE')
        self.assertEqual(scoped['production'], 'NOT_RUN')
        self.assertNotIn('shared_multiworker_rotation', scoped['production_blockers'])
        self.assertIn('production_logrotate_deployment', scoped['production_blockers'])
        self.assertIn('paired_binary_deployment_rollback', scoped['production_blockers'])

    def test_old_call_without_archive_never_closes_logrotate(self):
        result = acceptance_state({'status': 'NOT_RUN', 'production': 'NOT_RUN'}, runtime=True)
        self.assertEqual(result['status'], 'PASS_LOCAL_CONTRACTS')
        self.assertIn('current_logrotate_evidence_missing', result['production_blockers'])
        self.assertEqual(result['overall'], 'PARTIAL_ACCEPTANCE')

    def test_archive_missing_and_summary_only_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'proof.tar.gz'
            with self.assertRaisesRegex(Rejection, '^logrotate_archive_missing$'):
                validate_logrotate_archive(path)
            path.write_text('{"status":"PASS_CONTROLLED_LINUX"}')
            with self.assertRaisesRegex(Rejection, '^logrotate_archive_hash_mismatch$'):
                validate_logrotate_archive(path)

    def test_member_integrity_and_missing_proof(self):
        name = 'run/final/default/result.json'
        members = dict(self.members)
        members[name] = b'changed'
        with self.assertRaisesRegex(Rejection, '^logrotate_member_hash_mismatch:' + name + '$'):
            validate_logrotate_members(members)
        members = dict(self.members)
        del members[name]
        with self.assertRaisesRegex(Rejection, '^logrotate_member_set_mismatch$'):
            validate_logrotate_members(members)
        self.seal(members)
        with self.assertRaisesRegex(Rejection, '^logrotate_member_missing:' + name + '$'):
            validate_logrotate_members(members)

    def test_semantic_target_negatives(self):
        cases = [
            ('run/acceptance.json', lambda d: d.update(production='PASS'), 'logrotate_scope_or_status_mismatch'),
            ('run/final/default/result.json', lambda d: d.update(status='ERROR'), 'logrotate_positive_incomplete:default'),
            ('run/final/preload/result.json', lambda d: d['proof'].update(missing=1),
             'logrotate_record_proof_incomplete:preload'),
            ('run/final/default/result.json', lambda d: d.update(workers=[1]), 'logrotate_workers_incomplete:default'),
            ('run/environment.json', lambda d: d['versions'].update(Flask='0'), 'logrotate_dependency_mismatch'),
            ('run/final/policy-observed/result.json', lambda d: d.update(checks=[]), 'logrotate_policy_incomplete'),
            ('run/cleanup.json', lambda d: d.update(remaining_owned_containers=['owned']), 'logrotate_cleanup_incomplete'),
        ]
        for name, mutate, reason in cases:
            with self.subTest(reason=reason):
                members = self.seal(self.specimens((name, mutate)))
                with self.assertRaisesRegex(Rejection, '^' + reason + '$'):
                    validate_logrotate_members(members)
        members = dict(self.members)
        members['run/final/no-watch.console'] = b'AssertionError: unrelated_failure\n'
        with self.assertRaisesRegex(Rejection, '^logrotate_negative_reason_mismatch:no-watch$'):
            validate_logrotate_members(self.seal(members))

    def test_disabled_source_guard_admits_only_target_mutant(self):
        from scripts import verify_request_id_acceptance as oracle
        members = dict(self.members)
        members['reviewed-source/app/logging_config.py'] = b'changed feature source'
        self.seal(members)
        reason = 'logrotate_source_stale:app/logging_config.py'
        with self.assertRaisesRegex(Rejection, '^' + reason + '$'):
            validate_logrotate_members(members)
        original = oracle.require

        def without_target(condition, failure):
            if failure != reason:
                original(condition, failure)

        with patch.object(oracle, 'require', side_effect=without_target):
            validate_logrotate_members(members)
            members['run/final/no-access.console'] = b'AssertionError: unrelated_failure\n'
            with self.assertRaisesRegex(Rejection, '^logrotate_negative_reason_mismatch:no-access$'):
                validate_logrotate_members(self.seal(members))


class TestCoverageOracle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract = json.loads(CONTRACT.read_text())
        cls.actual = inventory()
        cls.routes = cls.contract['routes']

    def test_reviewed_positive_and_targeted_negatives(self):
        validate_contract(self.actual, self.routes, self.contract)
        cases = [
            ('caller_set_mismatch', lambda a, r, c: c['callers'].pop()),
            ('route_method_set_mismatch', lambda a, r, c: r.pop()),
            ('caller_expression_changed', lambda a, r, c: c['callers'][0].update(expression_sha256='wrong')),
            ('caller_metadata_missing:owner', lambda a, r, c: c['callers'][0].pop('owner')),
            ('unknown_evidence_group', lambda a, r, c: c['callers'][0].update(evidence_group='unknown')),
            ('contract_duplicate', lambda a, r, c: c['callers'].append(copy.deepcopy(c['callers'][0]))),
        ]
        for reason, mutate in cases:
            with self.subTest(reason=reason):
                actual, routes, contract = (copy.deepcopy(value) for value in
                                            (self.actual, self.routes, self.contract))
                mutate(actual, routes, contract)
                with self.assertRaisesRegex(Rejection, '^' + reason + '$'):
                    validate_contract(actual, routes, contract)

    def test_disabled_caller_guard_admits_its_mutant_but_not_unrelated_failure(self):
        contract = copy.deepcopy(self.contract)
        contract['callers'].pop()
        validate_contract(self.actual, self.routes, contract, check_callers=False)
        contract['routes'].pop()
        with self.assertRaisesRegex(Rejection, '^route_method_set_mismatch$'):
            validate_contract(self.actual, self.routes, contract, check_callers=False)

    def test_source_change_cannot_be_accepted_as_reviewed(self):
        contract = copy.deepcopy(self.contract)
        name = next(iter(contract['reviewed_source_sha256']))
        contract['reviewed_source_sha256'][name] = 'wrong'
        with self.assertRaisesRegex(Rejection, '^reviewed_source_changed:'):
            validate_contract(self.actual, self.routes, contract)

    def test_inventory_is_not_reported_as_runtime_coverage(self):
        self.assertTrue(all('layer' in row for row in self.contract['callers']))
        self.assertEqual(len({row['id'] for row in self.actual}), len(self.actual))
        self.assertTrue(all('browser' in spec['boundary'] for spec in self.contract['evidence_groups'].values()))
        self.assertTrue(Path(CONTRACT).is_file())

    def test_review_digest_rejects_metadata_rewrite_and_disabled_guard_calibrates(self):
        load_contract()
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'mutant.json'
            mutant = copy.deepcopy(self.contract)
            mutant['callers'][0]['owner'] = 'different unreviewed owner'
            path.write_text(json.dumps(mutant))
            with self.assertRaisesRegex(Rejection, '^review_contract_hash_mismatch$'):
                load_contract(path)
            self.assertEqual(load_contract(path, verify_sha=False)['callers'][0]['owner'],
                             'different unreviewed owner')

    def test_target_dashboard_byte_mutation_and_disabled_guard_cannot_hide_other_contract_failure(self):
        from scripts import verify_request_id_acceptance as oracle
        target = CONTRACT.parents[2] / 'app/templates/redesign/_dashboard_rows.html'
        original_digest, original_require = oracle.digest, oracle.require

        def changed_digest(path):
            return hashlib.sha256(Path(path).read_bytes() + b' ').hexdigest() if Path(path) == target else original_digest(path)

        reason = 'reviewed_source_changed:app/templates/redesign/_dashboard_rows.html'
        with patch.object(oracle, 'digest', side_effect=changed_digest):
            with self.assertRaisesRegex(Rejection, '^' + reason + '$'):
                validate_contract(self.actual, self.routes, self.contract)

            def disabled_target(condition, failure):
                if failure != reason:
                    original_require(condition, failure)
            with patch.object(oracle, 'require', side_effect=disabled_target):
                validate_contract(self.actual, self.routes, self.contract)
                with self.assertRaisesRegex(Rejection, '^route_method_set_mismatch$'):
                    validate_contract(self.actual, self.routes[:-1], self.contract)


class TestCacheAndProtocolRollback(unittest.TestCase):
    def app(self, tracked):
        app = Flask('b8-cache', static_folder=None)
        app.config['SECRET_KEY'] = 'owned-cache-comparison'

        @app.route('/probe/<int:status>', methods=['GET', 'POST'])
        def probe(status):
            response = Response('same-business-body', status=status)
            response.headers.add('Set-Cookie', 'a=1; HttpOnly')
            response.headers.add('Set-Cookie', 'b=2; HttpOnly')
            response.headers.add('Cache-Control', 'public, max-age=60')
            response.headers.add('Cache-Control', 'no-cache, must-revalidate')
            response.headers['Vary'] = 'Accept-Language'
            if status == 302:
                response.headers['Location'] = '/result?business=keep'
            return response

        @app.get('/stream')
        def stream():
            return Response(stream_with_context(iter(['one', 'two'])))

        if tracked:
            register_request_tracking(app)
        return app

    def test_paired_cache_status_body_location_and_repeated_cookies(self):
        control, tracked = self.app(False).test_client(), self.app(True).test_client()
        for method in ('GET', 'POST'):
            for status in (200, 302, 400, 403, 404, 500):
                with self.subTest(method=method, status=status):
                    baseline = control.open('/probe/' + str(status), method=method)
                    actual = tracked.open('/probe/' + str(status), method=method)
                    self.assertEqual(actual.status_code, baseline.status_code)
                    self.assertEqual(actual.data, baseline.data)
                    self.assertEqual(actual.headers.getlist('Set-Cookie'), baseline.headers.getlist('Set-Cookie'))
                    self.assertEqual(actual.headers.get('Location'), baseline.headers.get('Location'))
                    self.assertEqual(actual.headers['Vary'], baseline.headers['Vary'])
                    self.assertTrue(actual.cache_control.private and actual.cache_control.no_store)
                    self.assertTrue(actual.cache_control.no_cache and actual.cache_control.must_revalidate)
                    self.assertFalse(actual.cache_control.public)
                    self.assertNotIn('X-Request-Id', baseline.headers)
                    self.assertEqual(str(uuid.UUID(actual.headers['X-Request-Id'])), actual.headers['X-Request-Id'])

    def test_old_sender_after_opt_in_sender_has_no_business_dependency_on_id(self):
        client = self.app(True).test_client()
        root = str(uuid.uuid4())
        opt_in = client.post('/probe/200', headers={'X-Request-Id': root})
        old_sender = client.post('/probe/200')
        self.assertEqual(opt_in.status_code, old_sender.status_code)
        self.assertEqual(opt_in.data, old_sender.data)
        self.assertEqual(opt_in.headers['X-Request-Id'], root)
        self.assertNotEqual(old_sender.headers['X-Request-Id'], root)

    def test_stream_iterable_preserved_with_and_without_tracking(self):
        control, tracked = self.app(False).test_client(), self.app(True).test_client()
        self.assertEqual(control.get('/stream').data, tracked.get('/stream').data)


class TestRuntimeEvidenceOracle(unittest.TestCase):
    def test_valid_matrix_and_specific_evidence_rejections(self):
        from scripts.run_test_gates import catalog
        from scripts.verify_test_governance_browser import expected_scenes
        from scripts.visual_verification import PAGE_IDENTITIES, PAGES
        source = {'app/owned-fixture.py': 'fixture-hash'}
        root = str(uuid.uuid4())
        case = {'root': root, 'manual_id': root, 'proxy_id': root, 'partner_id': root, 'progress_id': root,
                'manual_status': 200, 'manual_errcode': 0, 'trigger_status': 'success', 'progress_status': 200,
                'progress_errcode': 0, 'progress_delta': 1, 'execution_id': 'separate-execution',
                'business_preserved': True}
        matrix = catalog()
        gate = {'status': 'PASS', 'environment': {'source_sha256': source}, 'gates': [
            {'gate': name, 'status': 'PASS', 'expected_scenes': matrix[name], 'completed_scenes': matrix[name][:]}
            for name in ('unit', 'js', 'http')]}
        execution = {'status': 'PASS', 'source_sha256': source, 'cases': [case] * 4,
                     'auth_negatives': [{'role': role, 'status': status, 'zero_write': True}
                                        for role, status in (('unauthenticated', 401), ('viewer', 403), ('outside', 200))],
                     'header_mutants_detected': 2, 'cleanup': {'owned': True}}
        browser = {'status': 'PASS', 'source_sha256': source, 'driver': 'CUA', 'base_url': 'http://127.0.0.1:12345',
                   'completed_scenes': expected_scenes(), 'observations': [
                       {'scene': scene, 'status': 200, 'role': 'admin', 'url': 'http://127.0.0.1:12345' + path,
                        'main_class': PAGE_IDENTITIES[scene][0], 'body_text': PAGE_IDENTITIES[scene][1]}
                       for scene, path in PAGES] + [
                       {'scene': scene, 'status': 403, 'role': 'viewer', 'url': 'http://127.0.0.1:12345' + path,
                        'body_text': '权限不足'} for scene, path in (
                            ('viewer_users_403', '/rbac/users'), ('viewer_task_form_403', '/cron_add'))]}
        controlled = {'status': 'PASS', 'source_sha256': source, 'cache_comparison': 'PASS',
                      'protocol_rollback': 'PASS', 'shared_rotation_risk': 'REPRODUCED',
                      'shared_rollover': {'missing': ['A-before']}, 'isolated_control': {'missing': []}}
        unit = {'failures': [], 'errors': [], 'actual_method_ids': ['probe.test_valid'],
                'methods_skipped': [], 'methods_run': 1}
        contract = {'evidence_groups': {'probe': {'tests': ['probe.test_valid'], 'boundary': 'oracle calibration only'}}}
        specimens = {'gate': gate, 'execution': execution, 'browser': browser, 'controlled': controlled, 'unit': unit}
        mutations = [
            ('gate_source_stale', lambda d: d['gate']['environment'].update(source_sha256={})),
            ('gate_matrix_incomplete:js', lambda d: d['gate']['gates'][1]['completed_scenes'].pop()),
            ('group_methods_missing:probe', lambda d: d['unit']['methods_skipped'].append({'id': 'probe.test_valid'})),
            ('execution_auth_negative_mismatch', lambda d: d['execution']['auth_negatives'][0].update(zero_write=False)),
            ('browser_identity_or_status', lambda d: d['browser']['observations'][0].update(status=403)),
            ('browser_actor_mismatch', lambda d: d['browser']['observations'][0].update(role='viewer')),
            ('controlled_contract_incomplete', lambda d: d['controlled'].update(protocol_rollback='NOT_RUN')),
        ]
        for reason, mutation in [(None, None)] + mutations:
            with self.subTest(reason=reason), tempfile.TemporaryDirectory() as directory:
                data = copy.deepcopy(specimens)
                if mutation:
                    mutation(data)
                folder = Path(directory)
                (folder / 'unit/evidence').mkdir(parents=True)
                locations = {'gate': folder / 'run-manifest.json', 'unit': folder / 'unit/evidence/result.json',
                             'execution': folder / 'execution/result.json', 'browser': folder / 'browser.json',
                             'controlled': folder / 'controlled.json'}
                for key, path in locations.items():
                    path.parent.mkdir(exist_ok=True, parents=True)
                    path.write_text(json.dumps(data[key]))
                with patch('scripts.verify_request_id_acceptance.inspect_environment', return_value={'source_sha256': source}):
                    if reason:
                        with self.assertRaisesRegex(Rejection, '^' + reason + '$'):
                            validate_runtime(contract, folder, folder / 'execution', locations['browser'], locations['controlled'])
                    else:
                        validate_runtime(contract, folder, folder / 'execution', locations['browser'], locations['controlled'])
