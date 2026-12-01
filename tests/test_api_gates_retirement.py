"""Static retirement positive/negative checks use only owned temporary files."""
import tempfile
import unittest
from pathlib import Path

from scripts.api_gates.retirement import CATEGORIES, check_retirement


class RetirementTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='cp-retire-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        (self.root / 'app').mkdir()
        (self.root / 'app/routes.py').write_text('nothing remaining\n')
        self.plan = {'schema_version': 1, 'change_id': 'retire-fixture', 'operations': ['POST /api/removed'],
                     'assets': [{'id': k, 'kind': k, 'shared': False, 'action': 'retain', 'owner': 'reviewer',
                                 'reason': 'retained fixture asset', 'evidence': ['app/routes.py']}
                                for k in sorted(CATEGORIES)],
                     'window': {'start': '2026-11-01T00:00:00Z', 'end': '2026-11-02T00:00:00Z',
                                'threshold': 0, 'rationale': 'fixture'},
                     'rollback': 'restore fixture', 'manual_requirements': ['ops'],
                     'scan': {'terms': ['removed', '/api/removed'], 'files': ['app/routes.py'], 'historical': []}}
        self.inventory = {'routes': []}

    def codes(self):
        return {e['code'] for e in check_retirement(self.plan, self.inventory, self.root)[0]}

    def test_positive(self):
        self.assertEqual(self.codes(), set())

    def test_shared_removal(self):
        self.plan['assets'][0].update(shared=True, action='remove')
        self.assertIn('shared_asset_removal', self.codes(), 'RET-04 shared_asset_removal guard')

    def test_missing_data_semantics(self):
        next(a for a in self.plan['assets'] if a['kind'] == 'column')['action'] = 'remove'
        self.assertIn('data_removal_evidence_missing', self.codes())

    def test_registered_old_path(self):
        self.inventory['routes'] = [{'method': 'POST', 'path': '/api/removed'}]
        self.assertIn('retired_route_still_registered', self.codes())

    def test_no_category(self):
        self.plan['assets'] = self.plan['assets'][:-1]
        self.assertTrue(any(code.startswith('category_unaccounted_') for code in self.codes()))

    def test_scan_missing_file(self):
        (self.root / 'app/other.py').write_text('removed\n')
        self.assertIn('scan_coverage_missing', self.codes())

    def test_residual_exact_classification(self):
        from scripts.api_gates.common import digest
        (self.root / 'app/routes.py').write_text('# removed historical\n')
        self.assertIn('unclassified_residual', self.codes())
        self.plan['scan']['historical'] = [{'path': 'app/routes.py', 'line': 1,
                                          'sha256': digest(b'# removed historical'),
                                          'reason': 'historical comment', 'reviewer': 'pending-domain-review'}]
        self.assertEqual(self.codes(), set())
        (self.root / 'app/routes.py').write_text('# removed changed\n')
        self.assertIn('stale_historical_reference', self.codes())

    def test_escape(self):
        self.plan['scan']['files'] = ['../private.py']
        self.assertIn('scan_file_missing_or_unsafe', self.codes())

    def test_operation_search_term_required(self):
        self.plan['scan']['terms'] = ['unrelated']
        self.assertIn('operation_term_missing', self.codes())

    def test_disabled_scanner_calibration(self):
        from unittest.mock import patch
        original = check_retirement
        try:
            with patch(__name__ + '.check_retirement', return_value=([], [])) as disabled:
                with self.assertRaisesRegex(AssertionError, 'RET-04 shared_asset_removal guard',
                                            msg='CAL-RET04 EXPECTED_SHARED_ASSERTION_NOT_RAISED'):
                    self.test_shared_removal()
                disabled.assert_called_once_with(self.plan, self.inventory, self.root)
        finally:
            self.assertIs(check_retirement, original)

    def test_calibration_rejects_unrelated_assertion(self):
        from unittest.mock import patch
        original = check_retirement
        with patch.object(self, 'test_shared_removal', side_effect=AssertionError('unrelated assertion sentinel')):
            with self.assertRaisesRegex(AssertionError, 'does not match'):
                self.test_disabled_scanner_calibration()
        self.assertIs(check_retirement, original)

    def test_calibration_propagates_unrelated_runtime_error(self):
        from unittest.mock import patch
        original = check_retirement
        with patch.object(self, 'test_shared_removal', side_effect=RuntimeError('unrelated runtime sentinel')):
            with self.assertRaisesRegex(RuntimeError, '^unrelated runtime sentinel$'):
                self.test_disabled_scanner_calibration()
        self.assertIs(check_retirement, original)
