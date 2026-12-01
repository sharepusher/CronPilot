"""Read-only design contract gate, not protocol runtime verification."""
import json
from pathlib import Path

from bs4 import BeautifulSoup

FOLDER = Path(__file__).resolve().parent
ROOT = FOLDER.parents[3]
soup = BeautifulSoup((ROOT / 'doc/design/P0-A-lite-Request-ID协议设计-2026-10.html').read_text(), 'html.parser')
registry = json.loads((FOLDER / 'coverage-registry.json').read_text())['rows']
patterns = json.loads((FOLDER / 'operation-roles-rev10.json').read_text())['rows']
key = lambda r: (r['registry_id'], r['endpoint'], r['url'])
assert {key(r) for r in registry} == {key(r) for r in patterns}
assert len(patterns) == len(registry) == 72
assert sum(r['pattern'] == 'P-X' for r in patterns) == 9
rows = soup.find(id='all-operation-map').find_next('table').find_all('tr')[1:]
assert len(rows) == len(patterns)
for row, expected in zip(rows, patterns):
    values = [cell.get_text() for cell in row.find_all('td')]
    assert values[0].startswith(expected['registry_id'] + ' ')
    assert values[1:] == [expected['url'], expected['pattern'], expected['contract'], expected['interface_role'], expected['generation_responsibility']]
anchors = ['implementation-contract', 'root-lifecycle', 'url-contract', 'all-operation-map', 'scope-placement', 'cache-logging-contract', 'rev8-acceptance']
for anchor in anchors:
    assert len(soup.find_all(id=anchor)) == 1, anchor
text = soup.get_text()
assert '版本：rev.10' in text
assert len(soup.find_all(id='interface-chain-map')) == 1
for n in range(1, 9):
    assert f'链路L{n:02}' in text
for rid in ['RID-002', 'RID-034', 'RID-035']:
    assert next(r for r in patterns if r['registry_id'] == rid)['interface_role'].startswith('D：')
for n in range(1, 11):
    assert f'R7-{n:02}' in text
for token in ['adopt', 'begin', 'next', 'single_task', 'private,no-store', '未验证', '不表示10项发现已通过运行验收']:
    assert token in text, token
# More than mirrored HTML/JSON: preserve the reviewed source facts and their differing contracts.
import ast
import hashlib
facts = json.loads((FOLDER / 'rev10-source-facts.json').read_text())
for filename, expected in facts['source_sha256'].items():
    assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == expected, filename
for anchor in ['sender-contract', 'carrier-rotation', 'action-completion', 'rev10-findings']:
    assert len(soup.find_all(id=anchor)) == 1, anchor
for n in range(1, 7):
    assert f'V9-{n:02}' in text
lookup = {r['registry_id']: r for r in patterns}
assert lookup['RID-023']['pattern'].startswith('P-F/P-A')
assert 'GET' in lookup['RID-023']['interface_role'] and '表单POST D' in lookup['RID-023']['interface_role']
assert '原生XHR' in lookup['RID-024']['contract'] and '只Toast' in lookup['RID-024']['contract']
assert '第二POST D' in lookup['RID-060']['interface_role']
assert '不作为' in lookup['RID-063']['contract']
assert '没有tag_tasks前置' in lookup['RID-064']['contract']
dashboard = (ROOT / 'app/templates/redesign/dashboard.html').read_text()
manual = dashboard.split('function cpRunNow(', 1)[1].split('/* ── Close dropdown', 1)[0]
assert "$.post('/cron_run_now'" in manual and 'r.url' not in manual and 'location.' not in manual
detail = (ROOT / 'app/templates/redesign/task_detail.html').read_text()
assert 'new XMLHttpRequest()' in detail and 'if (r.url)' in detail
tags = (ROOT / 'app/templates/redesign/tags.html').read_text()
view = tags.split('/* ── 查看关联任务', 1)[1].split('/* ── 重命名标签', 1)[0]
edit = tags.split('/* ── 重命名标签', 1)[1].split('/* ── 删除标签', 1)[0]
assert 'rbac.tag_tasks' in view and 'rbac.tag_update' not in view
assert 'rbac.tag_tasks' not in edit and 'rbac.tag_update' in edit
assert 'doDeleteTag(tagId, tagName, true)' in tags
views = (ROOT / 'app/main/views.py').read_text()
retire = next(n for n in ast.parse(views).body if isinstance(n, ast.FunctionDef) and n.name == 'cron_retire')
assert "request.method == 'GET'" in ast.get_source_segment(views, retire)
assert 'js-ajax-form' in (ROOT / 'app/templates/redesign/cron_retire.html').read_text()
assert len(soup.find(id='sender-contract').find_next('table').find_all('tr')) == 14
print('PASS: 72 roles, 13 sender cases, reviewed source facts, carrier/completion contracts, 6 finding dispositions; document only')
