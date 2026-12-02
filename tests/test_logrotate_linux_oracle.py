"""Calibrate the Linux log record oracle independently of the file handlers."""
import json
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from scripts import verify_logrotate_linux as oracle


class TestLogrotateOracle(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.logs = Path(self.directory.name)
        self.tag = 'independent-probe'
        self.rows = {
            'info': {'message': 'probe-info|' + self.tag + '|中文',
                     'request_id': str(uuid.uuid5(uuid.NAMESPACE_DNS, self.tag)),
                     'execution_trace_id': str(uuid.uuid5(uuid.NAMESPACE_URL, self.tag))},
            'error': {'message': 'probe-error|' + self.tag,
                      'request_id': str(uuid.uuid5(uuid.NAMESPACE_DNS, self.tag)),
                      'execution_trace_id': str(uuid.uuid5(uuid.NAMESPACE_URL, self.tag)),
                      'exc_info': 'ValueError: owned-fixture-traceback'},
            'access': {'path': '/probe/' + self.tag, 'status': 200},
        }
        for name, row in self.rows.items():
            (self.logs / (name + '.log')).write_text(json.dumps(row) + '\n')

    def test_valid_current_and_archived_rows(self):
        (self.logs / 'info.log').rename(self.logs / 'info.log.1')
        result = oracle.reconcile(self.logs, [self.tag])
        self.assertEqual(result['records'], {'info': 1, 'error': 1, 'access': 1})

    def test_loss_and_duplicate_are_both_rejected(self):
        path = self.logs / 'access.log'
        for content in ('', (json.dumps(self.rows['access']) + '\n') * 2):
            path.write_text(content)
            with self.assertRaisesRegex(AssertionError, '^record_multiset_mismatch:access$'):
                oracle.reconcile(self.logs, [self.tag])

    def test_context_corruption_and_invalid_json_are_not_accepted(self):
        path = self.logs / 'info.log'
        row = dict(self.rows['info'], request_id='wrong')
        path.write_text(json.dumps(row) + '\n')
        with self.assertRaisesRegex(AssertionError, '^request_context_changed$'):
            oracle.reconcile(self.logs, [self.tag])
        path.write_text('{broken\n')
        with self.assertRaises(json.JSONDecodeError):
            oracle.reconcile(self.logs, [self.tag])

    def test_disabling_target_guard_admits_duplicate_but_not_other_fault(self):
        path = self.logs / 'access.log'
        path.write_text((json.dumps(self.rows['access']) + '\n') * 2)
        real_require = oracle.require

        def disabled(value, reason):
            if reason != 'record_multiset_mismatch:access':
                real_require(value, reason)

        with patch.object(oracle, 'require', side_effect=disabled):
            result = oracle.reconcile(self.logs, [self.tag])
            self.assertEqual(result['records']['access'], 2)
            path.write_text(json.dumps(dict(self.rows['access'], status=500)) + '\n')
            with self.assertRaisesRegex(AssertionError, '^access_status$'):
                oracle.reconcile(self.logs, [self.tag])
