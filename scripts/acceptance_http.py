"""Exact, credential-safe live Web and API contracts; never follows redirects implicitly."""
import ipaddress
import json
import re
from contextvars import ContextVar
from html.parser import HTMLParser
from urllib.parse import parse_qsl, urljoin, urlsplit

import requests

_LAST_RESPONSE = ContextVar('acceptance_response', default=None)


class ContractError(AssertionError):
    pass


class PrerequisiteError(ValueError):
    pass


class Node:
    def __init__(self, tag='', attrs=(), parent=None):
        self.tag, self.attrs, self.parent = tag, dict(attrs), parent
        self.children, self.parts = [], []

    @property
    def text(self):
        return ''.join(p if isinstance(p, str) else p.text for p in self.parts).strip()

    def find(self, tag=None, cls=None, ident=None):
        result = []
        for n in self.children:
            if ((tag is None or n.tag == tag) and (cls is None or cls in n.attrs.get('class', '').split())
                    and (ident is None or n.attrs.get('id') == ident)):
                result.append(n)
            result.extend(n.find(tag, cls, ident))
        return result


class Document(HTMLParser):
    def __init__(self, text):
        super().__init__(convert_charrefs=True)
        self.root = Node()
        self.current = self.root
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.current)
        self.current.children.append(node)
        self.current.parts.append(node)
        if tag not in ('area', 'base', 'br', 'col', 'embed', 'hr', 'img', 'input', 'link', 'meta', 'param', 'source', 'track', 'wbr'):
            self.current = node

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)

    def handle_endtag(self, tag):
        node = self.current
        while node.parent is not None:
            if node.tag == tag:
                self.current = node.parent
                return
            node = node.parent

    def handle_data(self, text):
        self.current.parts.append(text)


def require(condition, reason):
    if not condition:
        raise ContractError(reason)


def origin(url):
    p = urlsplit(url)
    return p.scheme, p.hostname, p.port or (443 if p.scheme == 'https' else 80)


def validate_base(base):
    p = urlsplit(base)
    try:
        loopback = ipaddress.ip_address(p.hostname).is_loopback
        port = p.port
    except (ValueError, TypeError):
        raise PrerequisiteError('explicit_loopback_required') from None
    if (not loopback or p.scheme not in ('http', 'https') or p.username or p.password
            or p.path not in ('', '/') or p.query or p.fragment or not port):
        raise PrerequisiteError('explicit_loopback_required')
    return base.rstrip('/')


def new_session():
    session = requests.Session()
    session.trust_env = False
    session.headers['User-Agent'] = 'CronPilot-Owned-Acceptance/1'
    return session


def request(session, base, path, method='GET', data=None, redirects=()):
    url = base + path
    for _ in range(5):
        response = session.request(method, url, data=data, timeout=10, allow_redirects=False)
        _LAST_RESPONSE.set({'actual_status': response.status_code, 'path': urlsplit(url).path})
        require(origin(response.url) == origin(base), 'response_origin')
        if response.status_code not in (301, 302, 303, 307, 308):
            return response
        target = urljoin(url, response.headers.get('Location', ''))
        p = urlsplit(target)
        require(origin(target) == origin(base) and not p.username and not p.password, 'redirect_origin')
        if p.path in ('/rbac/complete_profile', '/rbac/force_change_password', '/rbac/password'):
            raise PrerequisiteError('account_completion_required')
        pairs = parse_qsl(p.query, keep_blank_values=True)
        diagnostic_only = (not pairs or len(pairs) == 1 and pairs[0][0] == '_cp_trace'
                           and re.fullmatch(r'[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}', pairs[0][1]))
        require(p.path in redirects and diagnostic_only and not p.fragment, 'redirect_path')
        # Credentials are only POSTed once to login; never replayed by 307/308.
        require(response.status_code in (301, 302, 303), 'redirect_replay_forbidden')
        method, data, url = 'GET', None, target
    raise ContractError('redirect_limit')


def html(response, status=200):
    require(response.status_code == status, 'http_status')
    require(response.headers.get('Content-Type', '').split(';')[0].strip().lower() == 'text/html', 'html_media')
    require('system err' not in response.text.lower(), 'system_error_body')
    return Document(response.text).root


def page(response, username, cls, heading):
    doc = html(response)
    mains = doc.find('main', cls)
    require(len(mains) == 1 and heading in [n.text for n in mains[0].find('h1')], 'page_identity')
    require([n.text for n in doc.find(cls='cp-topbar-username')] == [username], 'subject_identity')
    require(not doc.find(ident='login-form'), 'login_page_instead')
    return doc


def login(session, base, username, password, role):
    require(role in ('admin', 'operator', 'viewer') and bool(username), 'expected_subject_required')
    response = request(session, base, '/rbac/login')
    doc = html(response)
    forms = doc.find('form', ident='login-form')
    require(len(forms) == 1, 'login_form')
    tokens = [n.attrs.get('value') for n in forms[0].find('input') if n.attrs.get('name') == 'csrf_token']
    require(len(tokens) == 1 and bool(tokens[0]), 'login_csrf')
    response = request(session, base, '/rbac/login', 'POST',
                       {'username': username, 'password': password, 'csrf_token': tokens[0], 'next': '/cron_list'},
                       redirects=('/', '/cron_list'))
    require(urlsplit(response.url).path == '/cron_list', 'login_final_path')
    page(response, username, 'cp-page-dashboard', '任务中心')
    doc = page(request(session, base, '/rbac/profile'), username, 'cp-page-pw', '个人资料')
    lists = doc.find('dl', 'pf-info-list')
    require(len(lists) == 1, 'profile_structure')
    pairs = {}
    for item in lists[0].find(cls='pf-info-item'):
        dt, dd = item.find('dt'), item.find('dd')
        if len(dt) == len(dd) == 1:
            pairs[dt[0].text] = dd[0].text
    require(pairs.get('账号') == username and pairs.get('角色') == role, 'profile_subject_role')
    return response


# Source templates, not broad status alternatives. Unknown/data-dependent old rows
# remain internal-smoke coverage; live only claims the declared read-only matrix.
PAGES = (
    ('/cron_list', 'cp-page-dashboard', '任务中心'),
    ('/job_log_all_list', 'cp-page-exec-logs', '执行记录'),
    ('/rbac/profile', 'cp-page-pw', '个人资料'),
    ('/rbac/password', 'cp-page-pw', '修改密码'),
    ('/rbac/api_token', 'cp-page-api-token', 'API Token'),
)


def api_contract(response, query=False, expected_code=0, status=200):
    require(response.status_code == status, 'api_http_status')
    require(response.headers.get('Content-Type', '').split(';')[0].strip().lower() == 'application/json', 'api_media')
    try:
        value = response.json()
    except ValueError:
        raise ContractError('api_json') from None
    require(isinstance(value, dict), 'api_object')
    require(type(value.get('errcode')) is int and value['errcode'] == expected_code, 'api_business_code')
    if query:
        data = value.get('data')
        require(isinstance(data, dict), 'api_query_shape')
        require(isinstance(data.get('items'), list), 'api_query_items')
        for key in ('count', 'total', 'limit', 'offset'):
            require(type(data.get(key)) is int and data[key] >= 0, 'api_query_' + key)
        require(type(data.get('has_more')) is bool and data['count'] == len(data['items'])
                and data['count'] <= data['total'] and data['limit'] > 0
                and data['count'] <= data['limit']
                and data['has_more'] == (data['offset'] + data['count'] < data['total']), 'api_query_counts')
    return value


def run_live(base, username=None, password=None, role=None, token=None, profile='all', owned=False):
    base = validate_base(base)
    if profile not in ('web', 'api', 'all'):
        raise PrerequisiteError('profile_invalid')
    if profile in ('web', 'all') and not (username and password and role in ('admin', 'operator', 'viewer')):
        raise PrerequisiteError('explicit_web_credentials_required')
    if profile in ('api', 'all') and not token:
        raise PrerequisiteError('explicit_api_token_required')
    scenes = []

    def observe(ident, action, auth, expected=200):
        record = {'id': ident, 'required': True, 'auth': auth, 'expected_status': expected,
                  'status': 'NOT_RUN'}
        scenes.append(record)
        _LAST_RESPONSE.set(None)
        try:
            response = action()
            record.update(status='PASS', actual_status=response.status_code if response is not None else None)
        except PrerequisiteError as error:
            record.update(status='FAIL' if owned else 'NOT_RUN', reason=str(error))
        except ContractError as error:
            record.update(status='FAIL', reason=str(error))
        except Exception as error:
            record.update(status='ERROR', reason='transport:' + type(error).__name__)
        if _LAST_RESPONSE.get():
            record.update(_LAST_RESPONSE.get())
        return record['status'] == 'PASS'

    if profile in ('web', 'all'):
        with new_session() as session, new_session() as guest:
            ok = observe('web.login_identity', lambda: login(session, base, username, password, role), 'web')
            # Fix selected required set even if initialization fails.
            matrix = [(path, cls, heading, 200) for path, cls, heading in PAGES]
            matrix += [('/cron_add', 'cp-page-task-form', '新建定时任务', 200 if role in ('admin', 'operator') and username != 'admin' else 403),
                       ('/rbac/users', 'cp-page-users', '用户管理', 200 if role == 'admin' else 403)]
            for path, cls, heading, expected in matrix:
                def check(path=path, cls=cls, heading=heading, expected=expected):
                    response = request(session, base, path)
                    if expected == 403:
                        doc = html(response, 403)
                        require(len(doc.find('body', 'cp-page-error')) == 1
                                and [n.text for n in doc.find('h1', 'cp-error-title')] == ['无权访问']
                                and '您没有权限访问此页面' in doc.text, 'permission_denial_reason')
                        require(not doc.find(ident='login-form'), 'permission_denial_login')
                    else:
                        page(response, username, cls, heading)
                    return response
                if ok:
                    observe('web' + path, check, 'web', expected)
                else:
                    scenes.append({'id': 'web' + path, 'required': True, 'status': 'NOT_RUN', 'reason': 'login_failed'})
            for authenticated, client in ((False, guest), (True, session)):
                def not_found(client=client, authenticated=authenticated):
                    response = request(client, base, '/__smoke_404_probe__')
                    doc = html(response, 404)
                    require(len(doc.find('body', 'cp-page-error')) == 1 and '页面不存在' in doc.text and ('返回任务中心' if authenticated else '前往登录') in doc.text,
                            'not_found_identity')
                    return response
                if not authenticated or ok:
                    observe('web.404.' + str(authenticated), not_found, 'web' if authenticated else 'guest', 404)
                else:
                    scenes.append({'id': 'web.404.True', 'required': True, 'status': 'NOT_RUN', 'reason': 'login_failed'})
            for path in ('/docs/', '/docs/index.html', '/docs/RELEASE_NOTES.html'):
                def docs(path=path):
                    response = request(guest, base, path)
                    doc = html(response)
                    require(bool(doc.find('title')) and 'CronPilot' in doc.text, 'documentation_identity')
                    return response
                observe('public' + path, docs, 'guest')
    else:
        scenes.append({'id': 'web', 'required': False, 'status': 'NOT_RUN', 'reason': 'not_selected'})
    if profile in ('api', 'all'):
        with new_session() as api:
            api.headers['Authorization'] = 'Bearer ' + token
            for path in ('/api/test', '/api/cron/query'):
                def check_api(path=path):
                    response = request(api, base, path)
                    api_contract(response, query=path == '/api/cron/query')
                    return response
                observe(path, check_api, 'api_token')
    else:
        scenes.append({'id': 'api', 'required': False, 'status': 'NOT_RUN', 'reason': 'not_selected'})
    required = [s for s in scenes if s['required']]
    status = ('ERROR' if any(s['status'] == 'ERROR' for s in required) else
              'FAIL' if any(s['status'] == 'FAIL' for s in required) else
              'NOT_RUN' if any(s['status'] != 'PASS' for s in required) else 'PASS')
    return {'status': status, 'profile': profile, 'scenes': scenes,
            'boundary': 'POST login may write login audit/last_login/limiter; remaining probes GET; Web/API independent',
            'exit_code': 0 if status == 'PASS' else 1 if status == 'FAIL' else 2}


def live_cli(argv=None):
    import argparse
    import os
    import sys
    from pathlib import Path

    from scripts.acceptance_resources import safe_output
    args_in = list(sys.argv[1:] if argv is None else argv)
    # Do this before argparse can echo a plaintext credential or unknown value.
    if any(a == '--password' or a.startswith('--password=') for a in args_in):
        print('ERROR: plaintext_password_removed_use_password_env', file=sys.stderr)
        return 2
    parser = argparse.ArgumentParser(description='Exact live smoke; explicit loopback credentials only', allow_abbrev=False)
    parser.add_argument('--base')
    parser.add_argument('--port', type=int, default=5001)
    parser.add_argument('--username')
    parser.add_argument('--expected-role', choices=('admin', 'operator', 'viewer'))
    parser.add_argument('--profile', choices=('web', 'api', 'all'), default='all')
    parser.add_argument('--password-env')
    parser.add_argument('--api-token-env')
    parser.add_argument('--output-dir', type=Path)
    args = parser.parse_args(args_in)
    output = None
    try:
        if args.output_dir:
            output = safe_output(args.output_dir, Path(__file__).resolve().parents[1])
        result = run_live(args.base or 'http://127.0.0.1:%d' % args.port, args.username,
                          os.environ.get(args.password_env, '') if args.password_env else None,
                          args.expected_role,
                          os.environ.get(args.api_token_env, '') if args.api_token_env else None,
                          args.profile)
    except (PrerequisiteError, ValueError) as error:
        result = {'status': 'NOT_RUN', 'reason': str(error), 'exit_code': 2}
    except Exception as error:
        result = {'status': 'ERROR', 'reason': type(error).__name__, 'exit_code': 2}
    if output:
        (output / 'live-result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps(result, ensure_ascii=False))
    return result['exit_code']


if __name__ == '__main__':
    raise SystemExit(live_cli())
