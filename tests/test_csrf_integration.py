# -*- coding: utf-8 -*-
"""CSRF 全链路集成测试（requests.Session，不依赖浏览器）。

回归防护：
- js-ajax-form 的 AJAX 提交若未在 POST body 中包含 csrf_token，服务端应拒绝（errcode=1）
- 带正确 csrf_token 的提交应通过 CSRF 校验（errcode精确为整数0）

测试方式：
  - 通过 requests.Session 模拟完整 cookie/CSRF 流程（GET 页面 → 提取 token → POST）
  - 自动探测本地服务（:5001 或 :5860），无需手动设置环境变量
  - 可通过 CRONPILOT_BASE_URL 指定地址，SKIP_INTEGRATION=1 强制跳过

运行示例：
  python -m unittest tests.test_csrf_integration -v          # 自动探测本地服务
  CRONPILOT_BASE_URL=http://... python -m unittest tests.test_csrf_integration -v  # 指定地址
  SKIP_INTEGRATION=1 python -m unittest tests.test_csrf_integration -v             # 强制跳过
"""
import os
import re
import unittest

BASE_URL = os.environ.get('CRONPILOT_BASE_URL', '').rstrip('/')
LOGIN_USER = os.environ.get('CRONPILOT_USER', 'admintest')
LOGIN_PASS = os.environ.get('CRONPILOT_PASS', 'changeme')

_SKIP_REASON = None
if os.environ.get('SKIP_INTEGRATION', '').lower() in ('1', 'true', 'yes'):
    _SKIP_REASON = 'SKIP_INTEGRATION=1; skipping integration tests'
elif not BASE_URL:
    import requests as _req
    for _port in (5001, 5860):
        try:
            _req.get('http://127.0.0.1:%d/rbac/login' % _port, timeout=2)
            BASE_URL = 'http://127.0.0.1:%d' % _port
            break
        except Exception:
            pass
    if not BASE_URL:
        _SKIP_REASON = 'No CronPilot service on :5001 or :5860; set CRONPILOT_BASE_URL or start the service'
else:
    try:
        import requests as _req
        _req.get(BASE_URL + '/rbac/login', timeout=3)
    except Exception as e:
        _SKIP_REASON = 'Service at %s unreachable: %s' % (BASE_URL, e)


def _extract_csrf(html):
    m = re.search(r'<meta\s+name=["\']csrf-token["\']\s+content=["\']([^"\']+)["\']', html)
    if not m:
        m = re.search(r'<meta\s+content=["\']([^"\']+)["\']\s+name=["\']csrf-token["\']', html)
    return m.group(1) if m else ''


def _login_session():
    """登录专用测试管理员；失败时在解析业务响应前给出明确诊断。"""
    import requests
    session = requests.Session()
    response = session.get(BASE_URL + '/rbac/login', timeout=5)
    login_csrf = _extract_csrf(response.text)
    if not login_csrf:
        raise AssertionError('登录页缺少 csrf-token meta tag')
    login = session.post(
        BASE_URL + '/rbac/login',
        data={
            'username': LOGIN_USER,
            'password': LOGIN_PASS,
            'csrf_token': login_csrf,
        },
        allow_redirects=False,
        timeout=5,
    )
    location = login.headers.get('Location', '')
    if login.status_code != 302 or '/rbac/login' in location:
        raise AssertionError(
            '测试管理员登录失败: status=%s location=%s user=%s'
            % (login.status_code, location, LOGIN_USER)
        )
    return session


def _assert_csrf_rejected(case, response):
    case.assertEqual(response.status_code, 200)
    data = response.json()
    case.assertIs(type(data.get('errcode')), int)
    case.assertEqual(data['errcode'], 1)
    case.assertEqual(data.get('errmsg'), 'CSRF 校验失败，请刷新页面重试')


@unittest.skipIf(_SKIP_REASON, _SKIP_REASON)
class TestCsrfGroupsAdd(unittest.TestCase):
    """groups/add：带/不带 csrf_token 行为差异断言。"""

    @classmethod
    def setUpClass(cls):
        cls.session = _login_session()

    def _get_page_csrf(self, path):
        r = self.session.get(BASE_URL + path, timeout=5)
        self.assertEqual(r.status_code, 200, 'GET %s failed: %s' % (path, r.status_code))
        token = _extract_csrf(r.text)
        self.assertTrue(token, 'No csrf-token meta tag found in %s' % path)
        return token

    def test_post_without_csrf_token_is_rejected(self):
        """缺令牌精确命中CSRF拒绝；403不能替代CSRF保证。"""
        # 注意：不取 csrf token，直接 POST
        resp = self.session.post(
            BASE_URL + '/rbac/groups/add',
            data={'name': 'IntegrationNoToken', 'description': 'should fail'},
            headers={'X-Requested-With': 'XMLHttpRequest', 'Accept': 'application/json'},
            timeout=5,
        )
        _assert_csrf_rejected(self, resp)

    def test_post_with_csrf_token_passes_csrf_check(self):
        """有效令牌和完整合法输入必须实际创建成功。"""
        csrf = self._get_page_csrf('/rbac/groups/add')
        resp = self.session.post(
            BASE_URL + '/rbac/groups/add',
            data={'name': 'IntegrationWithToken', 'description': 'csrf pass test', 'csrf_token': csrf},
            headers={'X-Requested-With': 'XMLHttpRequest', 'Accept': 'application/json'},
            timeout=5,
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIs(type(data.get('errcode')), int)
        self.assertEqual(data['errcode'], 0, data)



@unittest.skipIf(_SKIP_REASON, _SKIP_REASON)
class TestCsrfUsersAdd(unittest.TestCase):
    """users/add：带/不带 csrf_token 行为差异断言。"""

    @classmethod
    def setUpClass(cls):
        cls.session = _login_session()

    def _get_page_csrf(self, path):
        r = self.session.get(BASE_URL + path, timeout=5)
        self.assertEqual(r.status_code, 200)
        token = _extract_csrf(r.text)
        self.assertTrue(token)
        return token

    def test_post_without_csrf_token_is_rejected(self):
        resp = self.session.post(
            BASE_URL + '/rbac/users/add',
            data={'username': 'integration_no_token', 'role': 'operator'},
            headers={'X-Requested-With': 'XMLHttpRequest', 'Accept': 'application/json'},
            timeout=5,
        )
        _assert_csrf_rejected(self, resp)

    def test_post_with_csrf_token_passes_csrf_check(self):
        csrf = self._get_page_csrf('/rbac/users/add')
        resp = self.session.post(
            BASE_URL + '/rbac/users/add',
            data={'username': 'integration_with_token', 'role': 'admin', 'group_ids': '__ALL__', 'job_title': 'tech',
                  'email': 'integration@example.invalid', 'nickname': 'Integration', 'csrf_token': csrf},
            headers={'X-Requested-With': 'XMLHttpRequest', 'Accept': 'application/json'},
            timeout=5,
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIs(type(data.get('errcode')), int)
        self.assertEqual(data['errcode'], 0, data)



if __name__ == '__main__':
    unittest.main()
