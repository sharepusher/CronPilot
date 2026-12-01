"""Pure transport/DOM contract calibration, separate from explicitly owned real HTTP."""
import contextlib
import io
import json
import unittest
from unittest.mock import Mock, patch

from scripts import acceptance_http as h

BASE = 'http://127.0.0.1:12345'


def response(body, code=200, path='/cron_list', media='text/html', location=None):
    r = Mock(status_code=code, text=body, url=BASE + path)
    r.headers = {'Content-Type': media}
    if location:
        r.headers['Location'] = location
    r.json.side_effect = lambda: json.loads(body)
    return r


def dashboard(username='writer', main=True, heading='任务中心'):
    tag = 'main' if main else 'div'
    return '<span class="cp-topbar-username">%s</span><%s class="cp-page-dashboard"><h1>%s</h1></%s>' % (username, tag, heading, tag)


class TestLiveWebContract(unittest.TestCase):
    def test_page_positive_and_independent_identity_negatives(self):
        h.page(response(dashboard()), 'writer', 'cp-page-dashboard', '任务中心')
        for body, code, reason in ((dashboard(), 403, 'http_status'),
                                    (dashboard('other'), 200, 'subject_identity'),
                                    (dashboard(main=False), 200, 'page_identity'),
                                    (dashboard(heading='wrong'), 200, 'page_identity'),
                                    ('<form id="login-form">任务中心</form>', 200, 'page_identity')):
            with self.subTest(reason=reason), self.assertRaisesRegex(h.ContractError, reason):
                h.page(response(body, code), 'writer', 'cp-page-dashboard', '任务中心')

    def test_cross_origin_redirect_stops_before_second_request(self):
        client = Mock()
        client.request.return_value = response('', 302, '/rbac/login', location='http://127.0.0.1:54321/steal')
        with self.assertRaisesRegex(h.ContractError, 'redirect_origin'):
            h.request(client, BASE, '/rbac/login', 'POST', {'password': 'private'}, redirects=('/cron_list',))
        self.assertEqual(client.request.call_count, 1)
        self.assertIs(client.request.call_args.kwargs['allow_redirects'], False)

    def test_login_page_200_or_302_is_never_success(self):
        form = '<form id="login-form"><input name="csrf_token" value="csrf"></form>'
        for status in (200, 302):
            client = Mock()
            client.request.side_effect = [response(form, path='/rbac/login'),
                                          response(form, status, '/rbac/login', location='/rbac/login')]
            with self.subTest(status=status), self.assertRaisesRegex(h.ContractError, 'login_final_path|redirect_path'):
                h.login(client, BASE, 'writer', 'private', 'operator')

    def test_subject_role_from_profile_not_requested_role(self):
        form = '<form id="login-form"><input name="csrf_token" value="csrf"></form>'
        profile = '<main class="cp-page-pw"><h1>个人资料</h1><dl class="pf-info-list"><div class="pf-info-item"><dt>账号</dt><dd>writer</dd></div><div class="pf-info-item"><dt>角色</dt><dd>viewer</dd></div></dl></main><span class="cp-topbar-username">writer</span>'
        client = Mock()
        client.request.side_effect = [response(form, path='/rbac/login'),
                                      response(dashboard(), path='/cron_list'),
                                      response(profile, path='/rbac/profile')]
        with self.assertRaisesRegex(h.ContractError, 'profile_subject_role'):
            h.login(client, BASE, 'writer', 'private', 'operator')

    def test_preconditions_before_session_creation(self):
        with patch.object(h, 'new_session') as session:
            for kwargs in ({}, {'profile': 'api'}, {'profile': 'web', 'username': 'writer', 'password': 'p'}):
                with self.assertRaises(h.PrerequisiteError):
                    h.run_live(BASE, **kwargs)
            session.assert_not_called()

    def test_plaintext_password_rejected_without_echo_or_network(self):
        with patch.object(h, 'new_session') as session, contextlib.redirect_stderr(io.StringIO()) as output:
            self.assertEqual(h.live_cli(['--password', 'never-log-this']), 2)
            self.assertNotIn('never-log-this', output.getvalue())
            session.assert_not_called()

    def test_session_never_inherits_proxy_or_netrc(self):
        with h.new_session() as session:
            self.assertFalse(session.trust_env)


class TestLiveApiContract(unittest.TestCase):
    def test_legal_response_and_all_business_media_shape_negative_controls(self):
        valid = {'errcode': 0, 'data': {'items': [], 'count': 0, 'total': 0, 'limit': 20, 'offset': 0, 'has_more': False}}
        h.api_contract(response(json.dumps(valid), media='application/json'), query=True)
        for code in (1, False, '0', None):
            with self.subTest(code=code), self.assertRaisesRegex(h.ContractError, 'api_business_code'):
                h.api_contract(response(json.dumps(dict(valid, errcode=code)), media='application/json'))
        for key, value in (('items', {}), ('count', False), ('total', -1), ('has_more', 0)):
            bad = dict(valid, data=dict(valid['data'], **{key: value}))
            with self.subTest(key=key), self.assertRaises(h.ContractError):
                h.api_contract(response(json.dumps(bad), media='application/json'), query=True)
        with self.assertRaisesRegex(h.ContractError, 'api_media'):
            h.api_contract(response(json.dumps(valid)))
        with self.assertRaisesRegex(h.ContractError, 'api_http_status'):
            h.api_contract(response(json.dumps(valid), 401, media='application/json'))

    def test_query_shape_guard_calibration_disabling_guard_lets_target_mutant_through(self):
        bad = response('{"errcode":0,"data":{"items":"wrong"}}', media='application/json')
        with self.assertRaisesRegex(h.ContractError, 'api_query_items'):
            h.api_contract(bad, query=True)
        real = h.require
        def disabled(condition, reason):
            if reason.startswith('api_query'):
                return
            real(condition, reason)
        with patch.object(h, 'require', disabled):
            h.api_contract(bad, query=True)
