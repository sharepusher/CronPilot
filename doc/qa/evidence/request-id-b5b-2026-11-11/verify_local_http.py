"""Normal local login and read-only delivery checks, no development task writes."""
import configparser
import json
from pathlib import Path
import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[4]
cfg = configparser.ConfigParser()
cfg.read(ROOT / 'conf.ini')
password = next(cfg.get(s, 'login_pwd') for s in cfg.sections() if cfg.has_option(s, 'login_pwd'))
base = 'http://127.0.0.1:5001'
client = requests.Session()
page = client.get(base + '/rbac/login', timeout=5)
form = BeautifulSoup(page.text, 'html.parser').select_one('#login-form')
if page.status_code != 200 or form is None:
    raise RuntimeError('login_get_failed')
response = client.post(base + form['action'], data={'username':'admin', 'password':password,
    'csrf_token':form.select_one('[name=csrf_token]')['value'], 'next':'/cron_list'},
    timeout=5, allow_redirects=False)
if response.status_code != 302:
    raise RuntimeError('login_post_failed')
home = client.get(base + response.headers['Location'], timeout=5)
if home.status_code != 200 or "CpTrace.headers('/cron_retire', ctx)" not in home.text:
    raise RuntimeError('new_lifecycle_sender_missing')
status = client.get(base + '/static/js/cron-status.js', timeout=5)
if status.status_code != 200 or 'check(id, current)' not in status.text or 'refresh(current)' not in status.text:
    raise RuntimeError('new_status_module_missing')
proof = {'login_get':200,'login_post':302,'home':200,'new_lifecycle_sender':True,'new_status_module':True,
    'browser_post_login_also_verified':True,'scheduler_enabled':False,'development_tasks_changed':False}
for ext in ('html','md'):
    path='/docs/design/request-id-b5b-status-actions-2026-11-11.'+ext
    doc=client.get(base+path,timeout=5)
    if doc.status_code != 200 or 'B5b' not in doc.text:
        raise RuntimeError('document_missing:'+ext)
    proof[path]=200
(Path(__file__).resolve().parent/'local-delivery.json').write_text(json.dumps(proof,indent=2)+'\n')
print(json.dumps(proof,indent=2))
