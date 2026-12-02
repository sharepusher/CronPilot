"""Reserved trigger parameters: production normalization and owned save boundaries."""
import json
import unittest
from unittest.mock import patch

from sqlalchemy import select

from app import db
from app.services.cron_edit_concurrency import build_task_edit_snapshot, save_task_edit
from app.services.cron_service import add_cron_web, edit_cron_web, upsert_cron_by_task_name
from app.services.cron_validator import normalize_cron_form
from datas.model.cron_infos import CronInfos
from tests import test_cron_edit_noop as noop_tests


def form(**changes):
    return dict(task_name='reserved-test', task_keyword='test', minute='0', hour='1',
                req_url='https://example.invalid/task', req_method='POST',
                req_body='', **changes)


class ReservedParameterValidationTests(unittest.TestCase):
    def test_query_decoding_duplicates_empty_and_both_methods(self):
        for method in ('GET', 'POST'):
            for query in ('cronpilot_trace_id=x', 'cronpilot_sign=',
                          'cronpilot%5Fsign=x', 'a=1&cronpilot_sign=x&cronpilot_sign=y'):
                with self.subTest(method=method, query=query):
                    raw = form()
                    raw.update(req_method=method, req_url='https://example.invalid/?' + query)
                    err, value, field = normalize_cron_form(raw, 0)
                    self.assertEqual(field, 'req_url')
                    self.assertIn('系统保留字段', err)
                    self.assertIsNone(value)

    def test_body_top_level_keys_all_values_and_json_escape(self):
        for key in ('cronpilot_trace_id', 'cronpilot_sign'):
            for value in ('secret-value', '', None, 0):
                with self.subTest(key=key, value=value):
                    raw = form()
                    raw['req_body'] = json.dumps({key: value})
                    err, normalized, field = normalize_cron_form(raw, 0)
                    self.assertEqual(field, 'req_body')
                    self.assertIn(key, err)
                    self.assertNotIn('secret-value', err)
                    self.assertIsNone(normalized)
        raw = form()
        raw['req_body'] = '{"cronpilot_\\u0073ign":"private"}'
        self.assertEqual(normalize_cron_form(raw, 0)[2], 'req_body')

    def test_legitimate_business_fields_are_not_rewritten(self):
        cases = [
            ('GET', 'https://example.invalid/?a=1&a=2#cronpilot_sign=x', '{"cronpilot_sign":"unused"}'),
            ('POST', 'https://example.invalid/?Cronpilot_sign=x', '{"nested":{"cronpilot_sign":"business"}}'),
            ('POST', 'https://example.invalid/?trace_id=x&request_id=y', ''),
        ]
        for method, url, body in cases:
            with self.subTest(method=method, url=url):
                raw = form()
                raw.update(req_method=method, req_url=url, req_body=body)
                err, normalized, field = normalize_cron_form(raw, 0)
                self.assertIsNone(err)
                self.assertIsNone(field)
                self.assertEqual((normalized['req_url'], normalized['req_body']), (url, body))


class ReservedParameterSaveTests(unittest.TestCase):
    setUp = noop_tests.TestCronEditNoop.setUp
    tearDown = noop_tests.TestCronEditNoop.tearDown
    assert_noop = noop_tests.TestCronEditNoop.assert_noop

    def test_all_service_entries_reject_before_dynamic_validation(self):
        bad = dict(self.raw, req_method='POST', req_body='{"cronpilot_sign":"private"}')
        actions = [lambda: add_cron_web(dict(bad, task_name='new'), 0, {}),
                   lambda: edit_cron_web(bad, 0, {}, self.task_id),
                   lambda: upsert_cron_by_task_name(bad, 0, {})]
        with patch('app.services.cron_validator.validate_trigger_url', side_effect=AssertionError('DNS')):
            for action in actions:
                result = self.assert_noop(action)
                self.assertIn('系统保留字段', result[0])

    def test_historical_conflict_noop_and_description_only_are_rejected(self):
        self.task.req_url += '?cronpilot_sign=private'
        db.session.commit()
        raw = dict(self.raw, req_url=self.task.req_url)
        for changes in ({}, {'task_keyword': 'description only'}):
            token = build_task_edit_snapshot(1, self.task)
            result = self.assert_noop(lambda: save_task_edit(
                1, self.task_id, token, dict(raw, **changes), 0, {}))
            self.assertEqual((result['outcome'], result['field']), ('failed', 'req_url'))
            self.assertFalse(result['reload_required'])

    def test_current_merged_request_is_checked_even_for_noop(self):
        token = build_task_edit_snapshot(1, self.task)
        self.task.req_url += '?cronpilot_sign=private'
        db.session.commit()
        for changes in ({}, {'timeout_sec': '12'}):
            result = self.assert_noop(lambda: save_task_edit(
                1, self.task_id, token, dict(self.raw, **changes), 0, {}))
            self.assertEqual((result['outcome'], result['field']), ('failed', 'req_url'))
        self.assertIn('cronpilot_sign', db.session.get(CronInfos, self.task_id).req_url)

    def test_corrected_input_can_save_with_original_baseline(self):
        self.task.req_url += '?cronpilot_sign=private'
        db.session.commit()
        token = build_task_edit_snapshot(1, self.task)
        bad = dict(self.raw, req_url=self.task.req_url)
        result = self.assert_noop(lambda: save_task_edit(1, self.task_id, token, bad, 0, {}))
        self.assertEqual(result['field'], 'req_url')
        with patch('app.services.cron_validator.validate_trigger_url', return_value=(True, '')), \
                patch('app.services.cron_edit_apply.scheduler'):
            result = save_task_edit(1, self.task_id, token, dict(self.raw), 0, {})
        self.assertEqual(result['outcome'], 'updated', result)
        self.assertEqual(db.session.scalar(select(CronInfos.req_url)), self.raw['req_url'])
