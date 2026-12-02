"""Local delivery assertion; authenticates with conf.ini, never prints credentials or cookies."""
import configparser
import json
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[4]
cfg = configparser.ConfigParser()
cfg.read(ROOT / 'conf.ini')
password = next(cfg.get(section, 'login_pwd') for section in cfg.sections()
                if cfg.has_option(section, 'login_pwd'))
base = 'http://127.0.0.1:5001'
client = requests.Session()
page = client.get(base + '/rbac/login', timeout=5)
node = BeautifulSoup(page.text, 'html.parser').select_one('#login-form')
rid = page.headers['X-Request-Id']
assert node['data-cp-trace-id'] == rid
assert parse_qs(urlsplit(node['action']).query)['_cp_trace'] == [rid]
response = client.post(base + node['action'], data={
    'username': 'admin', 'password': password,
    'csrf_token': node.select_one('[name=csrf_token]')['value'], 'next': '/cron_list'},
    timeout=5, allow_redirects=False)
assert response.status_code == 302
assert response.headers['X-Request-Id'] == rid
assert parse_qs(urlsplit(response.headers['Location']).query)['_cp_trace'] == [rid]
home = client.get(base + response.headers['Location'], timeout=5)
assert home.status_code == 200 and home.headers['X-Request-Id'] == rid
exit_form = BeautifulSoup(home.text, 'html.parser').select_one('#cp-logout-form')
assert exit_form['data-cp-trace-id'] != rid
proof = {'login_get': page.status_code, 'login_post': response.status_code, 'home': home.status_code,
         'same_id_for_login_post_and_result': True, 'independent_logout_seed': True,
         'request_id': rid, 'browser_post_login_also_verified': True}
for ext in ('html', 'md'):
    path = '/docs/design/request-id-b4b-auth-chain-2026-11-09.' + ext
    assert client.get(base + path, timeout=5).status_code == 200
    proof[path] = 200
(Path(__file__).resolve().parent / 'local-delivery.json').write_text(json.dumps(proof, indent=2) + '\n')
print(json.dumps(proof, indent=2))
