"""Verify the frozen B0 evidence; no live app or DB required."""
import hashlib
import json
import subprocess
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
load=lambda name:json.loads((OUT/name).read_text())
work=load('worktree-baseline.json')
assert hashlib.sha256((OUT/'tracked-working-tree.patch').read_bytes()).hexdigest()==work['tracked_patch_sha256']
assert work['app_diff_empty']
assert not subprocess.check_output(['git','diff','--','app/'],cwd=ROOT), 'B0 must not implement application changes'
current_files=set(str(p.relative_to(ROOT)) for pattern in ['app/**/*.py','app/templates/**/*.html','app/static/js/**/*.js','datas/model/*.py'] for p in ROOT.glob(pattern)) | {'config.py','configs.py'}
assert current_files==set(work['source_sha256']), 'source file added/removed: review B0 coverage'
for filename,expected in work['source_sha256'].items():
    assert hashlib.sha256((ROOT/filename).read_bytes()).hexdigest()==expected,filename
runtime=load('runtime-routes.json');routes=load('route-batch-map.json')['rows']
key=lambda r:(r['endpoint'],r.get('url') or r.get('rule'))
assert {key(r) for r in runtime['rules']}=={key(r) for r in routes}
assert len(routes)==72 and runtime['db_connection_attempts']==runtime['scheduler_start_calls']==0
assert all(r['caller_batch'] and r['common_batches'] for r in routes)
candidates=load('browser-candidates.json')['rows'];callers=load('caller-contracts.json')['rows']
assert {r['id'] for r in candidates}=={r['id'] for r in callers}
assert len({r['id'] for r in callers})==len(callers)==176
# Recompute syntactic candidate keys without importing the collector or changing frozen evidence.
scan_patterns={
'fetch':r'\bfetch\s*\(', 'jquery_request':r'\$\.(?:ajax|get|post|getJSON)\s*\(',
'xhr_create':r'new\s+XMLHttpRequest\s*\(', 'native_submit':r'(?:\$form(?:\[0\])?|form|f)\.submit\s*\(',
'navigation':r'(?:(?:window|document)\.)?(?:location|loc)\.(?:href\s*=|reload\s*\(|assign\s*\(|replace\s*\()',
'form_declaration':r'<form\b[\s\S]*?>', 'anchor_declaration':r'<a\b[\s\S]*?>'}
rescanned=set()
for filename in work['source_sha256']:
    path=ROOT/filename
    if path.suffix not in {'.html','.js'} or path.name=='jquery.js':continue
    source=path.read_text()
    for kind,pattern in scan_patterns.items():
        for match in re.finditer(pattern,source):
            line=source.count('\n',0,match.start())+1
            rescanned.add(f'{filename}:{line}:{kind}')
assert rescanned=={r['id'] for r in callers}, 'new or removed unreviewed browser candidate'
assert all(r['batch'] and r['context_owner'] and r['target'] and r['review_status'] for r in callers)
assert sum(r['kind'] in {'fetch','jquery_request','xhr_create','native_submit'} for r in callers)==26
assert any(r['source'].endswith('redesign-shell.js') and r['kind']=='native_submit' and r['target']=='/rbac/logout via #cp-logout-form' for r in callers)
assert any(r['source'].endswith('cron-edit-noop.js') and 'new operation' in r['context_owner'] for r in callers)
http=load('http-baseline.json')
assert len(http['rows'])==94 and http['non_memory_connections']==http['scheduler_start_calls']==http['outbound_calls']==0
assert http['non_memory_attempts']==0
assert http['fixture_csrf_enabled']
assert all(r['status']!=500 for r in http['rows'])
assert all(r['headers']['X-Request-Id'] is None for r in http['rows'])
lookup={(r['case'],r['path']):r for r in http['rows']}
for case,path,status in [('b0-admin','/cron_add',200),('b0-operator','/cron_add',200),('b0-viewer','/cron_add',403),('admin','/cron_add',403),('b0-operator','/rbac/users',403),('b0-viewer','/rbac/users',403),('b0-admin','/rbac/users',200)]:
    assert lookup[case,path]['status']==status,(case,path)
assert lookup['csrf-denial-b0-admin','/cron_run_now']['errcode']==1
assert lookup['api-schema-rejection','/api/cron/status']['status']==422
assert lookup['method-not-allowed','/cron_run_now']['status']==405
assert lookup['head-entry','/rbac/login']['status']==302
assert http['current_trace_hook_observations'][1]['g_trace_id']=='4ba91ec2-46e3-4622-b727-d016bdc9c38c'
assert http['current_trace_hook_observations'][2]['g_trace_id']=='not-a-uuid'
assert all(p['name']!='X-Request-Id' for op in http['api_operations'] for p in op['parameters'])
env=load('environment-targets.json')
assert env['targets']['access_mode']=='SQLite URI mode=ro + PRAGMA query_only=ON'
assert all(r['forwards_request_id']=='unverified' for r in env['targets']['targets'])
print('PASS: immutable app/config source baseline; 72 route owners; 176 classified candidates / 26 dispatches; 94 isolated HTTP observations / 4 roles; no scheduler/outbound/non-memory test DB')
