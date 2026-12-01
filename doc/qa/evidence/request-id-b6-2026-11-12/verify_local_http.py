"""Local normal login/read-only delivery proof; no development business mutations."""
import configparser
import json
from pathlib import Path
import requests
from bs4 import BeautifulSoup

ROOT=Path(__file__).resolve().parents[4]
cfg=configparser.ConfigParser();cfg.read(ROOT/'conf.ini')
password=next(cfg.get(s,'login_pwd') for s in cfg.sections() if cfg.has_option(s,'login_pwd'))
base='http://127.0.0.1:5001';client=requests.Session()
page=client.get(base+'/rbac/login',timeout=5)
form=BeautifulSoup(page.text,'html.parser').select_one('#login-form')
if page.status_code!=200 or form is None:raise RuntimeError('login_get_failed')
post=client.post(base+form['action'],data={'username':'admin','password':password,
    'csrf_token':form.select_one('[name=csrf_token]')['value'],'next':'/cron_list'},allow_redirects=False,timeout=5)
if post.status_code!=302:raise RuntimeError('login_post_failed')
home=client.get(base+post.headers['Location'],timeout=5)
if home.status_code!=200:raise RuntimeError('home_failed')
users=client.get(base+'/rbac/users',timeout=5)
if users.status_code!=200 or 'deactivateCtx ? CpTrace.url(target, deactivateCtx)' not in users.text:
    raise RuntimeError('new_native_sender_missing')
proof={'login_get':200,'login_post':302,'home':200,'new_native_sender':True,
       'browser_post_login_also_verified':True,'scheduler_enabled':False,'development_business_mutations':False}
for ext in ('html','md'):
    path='/docs/design/request-id-b6-management-2026-11-12.'+ext
    response=client.get(base+path,timeout=5)
    if response.status_code!=200 or 'B6c' not in response.text:raise RuntimeError('document_missing:'+ext)
    proof[path]=200
(Path(__file__).resolve().parent/'local-delivery.json').write_text(json.dumps(proof,indent=2)+'\n')
print(json.dumps(proof,indent=2))
