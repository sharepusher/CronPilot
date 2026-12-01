"""Read-only HTTP checks plus normal login; no task mutation/execution or secret output."""
import json
import re
import sys
import uuid
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from configs import configs

OUT = Path(__file__).resolve().parent
base = 'http://127.0.0.1:5001'
rid = str(uuid.uuid4())
log_path = ROOT / 'datas/logs/info.log'
offset = log_path.stat().st_size
rows = []
client = requests.Session()

def observe(method, path, **kwargs):
    response = client.request(method, base + path, timeout=10, allow_redirects=False, **kwargs)
    rows.append({'method': method, 'path': path, 'status': response.status_code,
                 'request_id': response.headers.get('X-Request-Id'),
                 'cache_control': response.headers.get('Cache-Control')})
    return response

login = observe('GET', '/rbac/login')
assert login.status_code == 200
csrf = re.search(r'name="csrf_token" value="([^"]+)"', login.text).group(1)
assert observe('POST', '/rbac/login', data={'username': 'admin', 'password': configs('login_pwd'), 'csrf_token': csrf}).status_code == 302
response = observe('GET', '/cron_list', headers={'X-Request-Id': rid.upper()})
assert response.status_code == 200 and response.headers['X-Request-Id'] == rid
assert 'no-store' in response.headers['Cache-Control']
response = observe('GET', '/b1-not-a-route', headers={'X-Request-Id': rid})
assert response.status_code == 404 and response.headers['X-Request-Id'] == rid
response = observe('POST', '/api/cron/status', json={}, headers={'X-Request-Id': rid})
assert response.status_code == 422 and response.headers['X-Request-Id'] == rid
response = observe('GET', '/rbac/login', headers={'X-Request-Id': 'b1-invalid-secret-never-log'})
assert response.status_code == 200 and uuid.UUID(response.headers['X-Request-Id']).version == 4
invalid_id = response.headers['X-Request-Id']
assert 'X-Request-Id' not in observe('GET', '/static/js/common-redesign.js').headers
assert 'X-Request-Id' not in observe('GET', '/docs/design/request-id-b1-final-response-fix-2026-11-06.html').headers
with log_path.open('rb') as stream:
    stream.seek(offset)
    contents = stream.read().decode('utf-8')
records = []
for line in contents.splitlines():
    try:
        record = json.loads(line)
    except ValueError:
        continue
    if record.get('event') == 'request.completed' and record.get('request_id') in (rid, invalid_id):
        records.append({key: record.get(key) for key in (
            'filename','lineno','event','request_id','trace_id','execution_trace_id','request_id_source',
            'request_id_reason','method','endpoint','status_code','http_duration_ms','duration_ms')})
assert len(records) == 4, records
assert sorted(row['status_code'] for row in records if row['request_id'] == rid) == [200,404,422]
assert all(row['trace_id'] == row['request_id'] and row['execution_trace_id'] is None for row in records)
assert any(row['request_id_reason'] == 'invalid_length' for row in records)
assert 'b1-invalid-secret-never-log' not in contents
(OUT/'local-http-after-p1.json').write_text(json.dumps({'scope':'Local web-only service, scheduler disabled; normal login and read/reject-only requests.', 'rows':rows,'matching_file_summaries':records,'browser_post_login':'Verified separately through CUA, task center visible; local-login.png'},ensure_ascii=False,indent=2)+'\n')
print('PASS local: GET login=200; POST login=302; task center=200; headers=file summaries (4); 404/422 correlated; malformed input excluded; static/docs exempt')
