"""B2 transport helpers; Flask contexts only, no database or scheduler."""
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, parse_qsl, urlsplit

from flask import Flask, request
from werkzeug.datastructures import MultiDict

from app.rbac.decorators import require_login, require_permission, require_user_management_actor
from app.rbac.safe_redirect import clean_next_url, login_redirect_url, safe_next_url
from app.request_tracking import register_request_tracking
from app.request_tracking_urls import business_args, business_values, strip_trace_url, trace_url

T = '4ba91ec2-46e3-4622-b727-d016bdc9c38c'


class TestTrackingUrls(unittest.TestCase):
    def setUp(self):
        self.app = Flask('b2-url-fixture')
        self.app.secret_key = 'isolated-b2'
        self.app.add_url_rule('/cron_list', 'main.cron_list', lambda: 'ok')
        self.app.add_url_rule('/submit', 'main.submit', lambda: 'ok', methods=['POST'])
        self.app.add_url_rule('/docs/page', 'docs.serve', lambda: 'docs')
        register_request_tracking(self.app)

    def test_multivalue_fragment_and_idempotence(self):
        with self.app.test_request_context('/cron_list', base_url='https://EXAMPLE.test'):
            result = trace_url('/cron_list?a=1&a=&a=2&next=%2Fx%3Fa%3D1%26b%3D2#tab', T.upper())
            self.assertEqual(parse_qsl(urlsplit(result).query, keep_blank_values=True),
                             [('a', '1'), ('a', ''), ('a', '2'), ('next', '/x?a=1&b=2'), ('_cp_trace', T)])
            self.assertEqual(urlsplit(result).fragment, 'tab')
            self.assertEqual(trace_url(result, T), result)
            self.assertEqual(trace_url('/cron_list?_cp_trace=x&_cp_trace=y', T),
                             '/cron_list?_cp_trace=' + T)

    def test_origins_and_relative_resolution(self):
        with self.app.test_request_context('/nested/page', base_url='https://example.test'):
            for url in ('../cron_list', 'https://EXAMPLE.test:443/cron_list', '/cron_list'):
                self.assertEqual(trace_url(url, T), '/cron_list?_cp_trace=' + T)
            for url in ('https://example.test:444/cron_list', 'http://example.test/cron_list',
                        'https://example.test.evil/cron_list', '//example.test/cron_list'):
                self.assertEqual(trace_url(url, T), url)
        with self.app.test_request_context('/cron_list', base_url='http://example.test:80'):
            self.assertEqual(trace_url('http://example.test/cron_list', T), '/cron_list?_cp_trace=' + T)

    def test_ambiguous_external_and_invalid_targets_unchanged(self):
        values = ['javascript:alert(1)', 'https://user@example.test/cron_list',
                  '/\\evil.test', '/%2f%2fevil.test', '/%5cevil.test', '\n/cron_list',
                  '/cron_list\t', 'https://example.test:invalid/cron_list', 'http://[bad',
                  '/not-found', '/docs/page', '/static/file.js', 'https://evil.test/cron_list',
                  '/cron_list#bad\r\n', '/cron_list with-space']
        values.append('/cron_list?q=%FF')
        with self.app.test_request_context('/cron_list', base_url='https://example.test'):
            for value in values:
                with self.subTest(value=value):
                    self.assertEqual(trace_url(value, T), value)

    def test_signed_url_exact_and_explicit_method(self):
        with self.app.test_request_context('/cron_list'):
            signed = '/cron_list?sig=a%2fb+%20&x=&_cp_trace=legacy#tab'
            self.assertEqual(trace_url(signed, T, signed=True), signed)
            self.assertEqual(trace_url('/submit', T), '/submit')
            self.assertEqual(trace_url('/submit', T, method='POST'), '/submit?_cp_trace=' + T)

    def test_mount_prefix(self):
        with self.app.test_request_context('/cron_list', base_url='https://example.test/mount/'):
            self.assertEqual(trace_url('cron_list', T), '/mount/cron_list?_cp_trace=' + T)
            self.assertEqual(trace_url('/cron_list', T), '/cron_list')

    def test_invalid_ids_never_generate_or_attach(self):
        with self.app.test_request_context('/cron_list'), patch('uuid.uuid4') as generate:
            for value in (None, 1, '', 'bad', '00000000-0000-0000-0000-000000000000'):
                self.assertEqual(trace_url('/cron_list', value), '/cron_list')
            generate.assert_not_called()

    def test_diagnostic_failure_preserves_original_url(self):
        with self.app.test_request_context('/cron_list'), \
             patch('app.request_tracking_urls._LOGGER.debug', side_effect=RuntimeError('logging fault')), \
             patch('app.request_tracking_urls.report_logging_failure') as fallback:
            self.assertEqual(trace_url('/cron_list?sig=opaque', T, signed=True), '/cron_list?sig=opaque')
            fallback.assert_called_once_with()

    def test_strip_top_level_only_and_preserve_unmodified_bytes(self):
        url = '/cron_list?a=1&a=&_cp_trace=old&next=%2Fx%3F_cp_trace%3Dinner#frag'
        result = strip_trace_url(url)
        self.assertEqual(parse_qsl(urlsplit(result).query, keep_blank_values=True),
                         [('a', '1'), ('a', ''), ('next', '/x?_cp_trace=inner')])
        self.assertEqual(urlsplit(result).fragment, 'frag')
        url = '/cron_list?a=%2f+%20&sig=ABC#frag'
        self.assertEqual(strip_trace_url(url), url)
        self.assertEqual(strip_trace_url('/cron_list?q=%FF+%20&%5fcp_trace=x&next=%2f?q=1'),
                         '/cron_list?q=%FF+%20&next=%2f?q=1')

    def test_business_args_preserves_request_and_business_request_id(self):
        with self.app.test_request_context('/cron_list?a=1&a=&_cp_trace=x&_cp_trace=y&request_id=42'):
            before = list(request.args.items(multi=True))
            actual = business_args()
            self.assertEqual(actual.getlist('a'), ['1', ''])
            self.assertEqual(actual['request_id'], '42')
            self.assertNotIn('_cp_trace', actual)
            actual['a'] = 'changed'
            self.assertEqual(list(request.args.items(multi=True)), before)

    def test_business_values_preserves_precedence_and_method(self):
        data = MultiDict([('a', 'form'), ('a', ''), ('_cp_trace', 'form-id'), ('csrf_token', 'csrf')])
        for method in ('GET', 'POST'):
            with self.app.test_request_context('/submit?a=query&_cp_trace=query-id&request_id=7',
                                               method=method, data=data):
                result = business_values()
                self.assertEqual(result.getlist('a'), ['query'] if method == 'GET' else ['query', 'form', ''])
                self.assertEqual(result.to_dict()['a'], 'query')
                self.assertEqual(result['request_id'], '7')
                self.assertNotIn('_cp_trace', result)
                self.assertEqual(request.args['_cp_trace'], 'query-id')
                self.assertEqual(request.form['_cp_trace'], 'form-id')

    def test_login_next_whole_value_and_no_recursive_rewrite(self):
        target = '/cron_list?a=1&a=&page=2&next=%2Fdeep%3F_cp_trace%3Dinner&_cp_trace=old#tab'
        result = login_redirect_url(target, msg='错误&重试', reg_username='a+b')
        outer = parse_qs(urlsplit(result).query, keep_blank_values=True)
        self.assertEqual(set(outer), {'next', 'msg', 'reg_username'})
        self.assertEqual(outer['msg'], ['错误&重试'])
        self.assertEqual(outer['reg_username'], ['a+b'])
        expected = strip_trace_url(target)
        self.assertEqual(outer['next'], [expected])
        self.assertEqual(clean_next_url(expected), expected)

    def test_safe_next_ambiguous_cases(self):
        for value in ('//evil.test', '///evil.test', '\\evil.test', '/\\evil.test',
                      ' /cron_list', '\t/cron_list', '/%2f%2fevil.test', '/%5cevil',
                      '/%0acron_list', 'http://[bad', 'javascript:evil', '/cron_list\x00'):
            with self.subTest(value=value):
                self.assertEqual(safe_next_url(value), '/cron_list')
        for value in ('/cron_list?a=1&a=&q=x%26y#tab', 'cron_list?page=2'):
            self.assertEqual(safe_next_url(value), value)

    def test_three_real_auth_decorators_encode_next(self):
        for index, decorator in enumerate((require_login, require_permission('cron:read'),
                                           require_user_management_actor)):
            self.app.add_url_rule('/protected' + str(index), 'protected' + str(index),
                                  decorator(lambda: 'protected'))
        client = self.app.test_client()
        for index in range(3):
            target = '/protected%s?a=1&a=&page=2&next=%%2Fdeep%%3Fa%%3D1&_cp_trace=%s' % (index, T)
            response = client.get(target)
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response.headers['X-Request-Id'], T)
            outer = parse_qs(urlsplit(response.location).query, keep_blank_values=True)
            self.assertEqual(set(outer), {'next'})
            self.assertEqual(outer['next'], [strip_trace_url(target)])

    def test_auth_redirect_preserves_literal_trailing_question_mark(self):
        self.app.add_url_rule('/private', 'private', require_login(lambda: 'ok'))
        response = self.app.test_client().get('/private?q=why?')
        self.assertEqual(parse_qs(urlsplit(response.location).query)['next'], ['/private?q=why?'])
