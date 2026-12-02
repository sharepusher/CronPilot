"""Read-only source checks for rev.9 review; no app import or business execution."""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
FILES = ['doc/design/P0-A-lite-Request-ID协议设计-2026-10.html', 'app/templates/redesign/dashboard.html', 'app/templates/redesign/task_detail.html', 'app/templates/redesign/tags.html', 'app/templates/redesign/cron_retire.html', 'app/main/views.py', 'app/static/js/common-redesign.js', 'doc/qa/evidence/request-id-coverage-2026-11-05/verify_rev9_contract.py']
texts = {f: (ROOT / f).read_text() for f in FILES}
dashboard = texts[FILES[1]]
manual = dashboard.split('function cpRunNow(', 1)[1].split('/* ── Close dropdown', 1)[0]
assert "$.post('/cron_run_now'" in manual
assert 'location.' not in manual and 'r.url' not in manual
assert 'new XMLHttpRequest()' in texts[FILES[2]]
assert "xhr.open('POST', '/cron_run_now?id='" in texts[FILES[2]]
assert 'if (r.url)' in texts[FILES[2]]
tags = texts[FILES[3]]
view = tags.split('/* ── 查看关联任务', 1)[1].split('/* ── 重命名标签', 1)[0]
edit = tags.split('/* ── 重命名标签', 1)[1].split('/* ── 删除标签', 1)[0]
assert 'rbac.tag_tasks' in view and 'rbac.tag_update' not in view
assert 'rbac.tag_tasks' not in edit and 'rbac.tag_update' in edit
assert 'doDeleteTag(tagId, tagName, true)' in tags
assert "r.errcode === 2 && r.data && r.data.need_confirm" in tags
module = ast.parse(texts['app/main/views.py'])
retire = next(n for n in module.body if isinstance(n, ast.FunctionDef) and n.name == 'cron_retire')
retire_source = ast.get_source_segment(texts['app/main/views.py'], retire)
assert "request.method == 'GET'" in retire_source and 'render_template' in retire_source
assert 'js-ajax-form' in texts['app/templates/redesign/cron_retire.html']
assert "outcome === 'no_change' || outcome === 'already_applied'" in texts['app/static/js/common-redesign.js']
result = {'scope': 'Static source facts only. Does not execute JS, HTTP chains, DB, scheduler or new protocol.', 'checks': ['dashboard manual run ignores result URL and stays on page', 'task detail manual run uses raw XHR and follows result URL', 'tag tasks view and tag editing are separate handlers', 'tag deletion confirmation invokes same POST again with force', 'cron_retire GET renders a standalone Ajax form', 'common Ajax handler has outcomes that finish without navigation'], 'source_sha256': {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in FILES}}
Path(__file__).with_name('probe-result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print('PASS: 6 source-fact groups; no app/DB/scheduler/network')
