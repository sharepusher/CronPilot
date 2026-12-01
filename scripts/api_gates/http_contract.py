"""Real HTTP scenario runner with exact errors and DB side-effect boundaries."""
import http.cookiejar
import json
import re
import urllib.error
import urllib.parse
import urllib.request

from scripts.api_gates.common import finding, validate_manifest


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request(base, method, path, data=None, token=None, opener=None):
    opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    headers = {'Authorization': 'Bearer ' + token} if token else {}
    if data and method == 'GET':
        path += '?' + urllib.parse.urlencode(data)
    body = urllib.parse.urlencode(data or {}).encode() if method == 'POST' else None
    req = urllib.request.Request(base + path, data=body, headers=headers, method=method)
    try:
        response = opener.open(req, timeout=10)
    except urllib.error.HTTPError as exc:
        response = exc
    with response:
        return response.status, response.read().decode(), dict(response.headers)


def login(base, password):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}),
                                        urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()), NoRedirect())
    status, body, _ = request(base, 'GET', '/rbac/login', opener=opener)
    matches = re.findall(r'name="csrf_token"[^>]*value="([^"]+)"', body)
    if status != 200 or len(matches) != 1:
        raise ValueError('web_login_csrf')
    status, _, _ = request(base, 'POST', '/rbac/login',
                           {'username': 'owned-viewer', 'password': password, 'csrf_token': matches[0]}, opener=opener)
    if status != 302:
        raise ValueError('web_login_failed')
    return opener


def run_http(scenarios):
    from scripts.api_gates.http_resources import service

    problems = validate_manifest({'schema_version': 1, 'scenarios': scenarios}, 'http-scenarios')
    if problems:
        return problems, {'results': [], 'completed': []}
    errors, completed, results = [], [], []
    with service() as (app, base, tokens, password, observations):
        inventory = {(method, route.rule) for route in app.url_map.iter_rules()
                     for method in route.methods if route.rule.startswith('/api/') or route.rule == '/metrics'}
        declared = {(s['method'], s['path']) for s in scenarios}
        for method, path in sorted(inventory - declared):
            errors.append(finding('COVERAGE', method + ' ' + path, 'scenario_missing'))
        for method, path in sorted(inventory):
            if method not in ('GET', 'POST') or not path.startswith('/api/') or path.startswith('/api/swagger') or path == '/api/openapi.json':
                continue
            cases = [s for s in scenarios if (s['method'], s['path']) == (method, path)]
            if not any(s['status'] == 200 and s.get('json', {}).get('errcode') == 0
                       or s.get('json_type') == 'array' for s in cases):
                errors.append(finding('COVERAGE', method + ' ' + path, 'positive_scenario_missing'))
            if not any(s['role'] == 'anonymous' and s['status'] in (401, 302) for s in cases):
                errors.append(finding('COVERAGE', method + ' ' + path, 'anonymous_scenario_missing'))
        ids = [s['id'] for s in scenarios]
        if len(ids) != len(set(ids)):
            raise ValueError('duplicate_scenario_id')
        web = login(base, password)
        for scenario in scenarios:
            role = scenario.get('role', 'anonymous')
            data = dict(scenario.get('data', {}))
            if data.get('password') == '$PASSWORD':
                data['password'] = password
            status, body, headers = request(base, scenario['method'], scenario['path'], data,
                                            tokens.get(role), web if role == 'web-viewer' else None)
            observed = observations[-1]
            changed = observed['changed_tables']
            failures = assess(scenario, status, body, headers, changed)
            completed.append(scenario['id'])
            results.append({'id': scenario['id'], 'method': scenario['method'], 'path': scenario['path'],
                            'role': role, 'status': status, 'changed_tables': changed,
                            'failures': failures})
            errors.extend(finding('HTTP', scenario['id'], reason) for reason in failures)
        resources = app.extensions['smoke_resources']
    return errors, {'results': results, 'completed': completed,
                    'inventory': [m + ' ' + p for m, p in sorted(inventory)],
                    'resources': resources, 'boundary': 'memory SQLite; scheduler and DNS substitutes; real loopback HTTP'}


def assess(scenario, status, body, headers, changed):
    failures = []
    if status != scenario['status']:
        failures.append('http_status')
    if 'json' in scenario:
        try:
            payload = json.loads(body)
            for key, value in scenario['json'].items():
                if not isinstance(payload, dict) or payload.get(key) != value:
                    failures.append('json_' + key)
        except (ValueError, TypeError):
            failures.append('json_body')
    if scenario.get('body_contains') and scenario['body_contains'] not in body:
        failures.append('body_marker')
    if scenario.get('json_type'):
        try:
            payload = json.loads(body)
            if not isinstance(payload, {'array': list, 'object': dict}[scenario['json_type']]):
                failures.append('json_type')
        except ValueError:
            failures.append('json_body')
    # Query semantics include shape, count consistency and scope preservation.
    if scenario['id'] in ('read-query', 'read-logs') and not failures:
        data_result = json.loads(body).get('data', {})
        if (not isinstance(data_result, dict) or not isinstance(data_result.get('items'), list)
                or data_result.get('count') != len(data_result.get('items', []))):
            failures.append('query_shape')
        if 'outside-task' in json.dumps(data_result):
            failures.append('scope_leak')
    if not set(changed) <= set(scenario.get('allowed_changes', [])):
        failures.append('unexpected_db_side_effect')
    if not set(scenario.get('required_changes', [])) <= set(changed):
        failures.append('expected_db_side_effect_missing')
    if scenario['method'] == 'OPTIONS':
        if not headers.get('Allow'):
            failures.append('options_allow_missing')
    return failures
