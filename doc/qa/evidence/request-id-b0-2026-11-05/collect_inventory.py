"""B0 read-only source/worktree inventory. No app import, DB or business HTTP."""
import ast
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
OLD = ROOT / 'doc/qa/evidence/request-id-coverage-2026-11-05'

def command(*args):
    return subprocess.check_output(args, cwd=ROOT)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def write(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n')

head = command('git', 'rev-parse', 'HEAD').decode().strip()
paths = sorted(list((ROOT / 'app').rglob('*.py')) + list((ROOT / 'app/templates').rglob('*.html')) + list((ROOT / 'app/static/js').rglob('*.js')) + [ROOT / 'config.py', ROOT / 'configs.py'])
source_hashes = {str(p.relative_to(ROOT)): sha(p.read_bytes()) for p in paths + sorted((ROOT/'datas/model').glob('*.py'))}
# Tracked patch is docs-only in this baseline; capture hash + path/status and preserve exact patch for review.
patch = command('git', 'diff', '--binary')
(OUT / 'tracked-working-tree.patch').write_bytes(patch)
status = command('git', 'status', '--porcelain=v1', '-z').decode().split('\0')
write('worktree-baseline.json', {'head': head, 'tracked_patch_sha256': sha(patch), 'status_entries': [x for x in status if x], 'b0_input_document_sha256':{f:sha((ROOT/f).read_bytes()) for f in ['doc/design/P0-A-lite-Request-ID协议设计-2026-10.html','doc/design/request-id-implementation-plan-2026-11-05.html']}, 'source_sha256': source_hashes, 'app_diff_empty': not bool(command('git', 'diff', '--', 'app/')), 'scope': 'No conf.ini values, credentials or DB contents captured; collect before B0 report/plan update. Untracked source content not archived; hashes recorded.'})

fresh=json.loads(command(sys.executable,str(OLD/'generate_inventory.py')))
write('runtime-routes.json',fresh)
assert fresh['db_connection_attempts']==fresh['scheduler_start_calls']==0
roles = json.loads((OLD / 'operation-roles-rev10.json').read_text())['rows']
by_endpoint = {}
for r in roles:
    by_endpoint.setdefault(r['endpoint'], []).append(r)
# Broad regex candidate scan is followed by explicit per-file semantics below. It is not a JS parser.
patterns = {
    'fetch': re.compile(r'\bfetch\s*\('),
    'jquery_request': re.compile(r'\$\.(?:ajax|get|post|getJSON)\s*\('),
    'xhr_create': re.compile(r'new\s+XMLHttpRequest\s*\('),
    'native_submit': re.compile(r'(?:\$form(?:\[0\])?|form|f)\.submit\s*\('),
    'navigation': re.compile(r'(?:(?:window|document)\.)?(?:location|loc)\.(?:href\s*=|reload\s*\(|assign\s*\(|replace\s*\()'),
    'form_declaration': re.compile(r'<form\b[\s\S]*?>'),
    'anchor_declaration': re.compile(r'<a\b[\s\S]*?>'),
}
# Files and events are manually read; candidate lines below receive scope and batch responsibilities.
file_batches = {
    'common-redesign.js':'B3', 'cron-status.js':'B5b', 'cron-edit-noop.js':'B4a', 'redesign-shell.js':'B4b',
    '_topbar.html':'B4b', 'run_inspector.html':'B6c', 'task_detail.html':'B5a', 'dashboard.html':'B5/B6c', 'task_form.html':'B3/B4a',
    'cron_retire.html':'B4a', 'user_form.html':'B4a', 'group_form.html':'B4a',
    'login.html':'B4b', 'register.html':'B4b', 'change_password.html':'B4b', 'user_profile.html':'B4b',
    'complete_profile.html':'B4b', 'forgot_password.html':'B4b', 'users.html':'B6a', 'users_set_active.html':'B6a',
    'groups.html':'B6a', 'api_token.html':'B6a', 'registration_review.html':'B6b', 'tags.html':'B6c',
    'operation_log.html':'B6c', 'audit_logs.html':'B6c', 'execution_logs.html':'B6c',
    '_dashboard_pagination.html':'B6c', '_users_pagination.html':'B6a', '_oplog_pagination.html':'B6c',
    '_exec_logs_pagination.html':'B6c', '_audit_logs_pagination.html':'B6c',
}
candidates = []
for p in paths:
    if p.suffix not in {'.html', '.js'} or p.name == 'jquery.js':
        continue
    source = p.read_text()
    for kind, pattern in patterns.items():
        for match in pattern.finditer(source):
            line = source.count('\n', 0, match.start()) + 1
            snippet = source[match.start():match.end()] if kind in {'form_declaration','anchor_declaration'} else source.splitlines()[line-1].strip()
            endpoints = sorted(set(re.findall(r'url_for\([\'\"]([^\'\"]+)', snippet)))
            if kind == 'anchor_declaration':
                decision = 'independent_navigation_or_link_dispatch'
                batch = 'B8: root navigation audit; caller-specific hooks where declared'
                if 'um-confirm-action' in snippet:
                    decision = 'intercepted_link_to_dynamic_POST'; batch = 'B6a'
                elif not ('href=' in snippet or 'href =' in snippet):
                    decision = 'local_or_placeholder_no_HTTP'; batch = 'EXEMPT-local'
                elif 'static' in endpoints or 'javascript:' in snippet or re.search(r'href=[\'\"]#', snippet):
                    decision = 'asset_or_local_link'; batch = 'EXEMPT-local'
            else:
                batch = file_batches.get(p.name)
                if not batch:
                    raise AssertionError(f'Unclassified sender {p}:{line}:{kind}')
                decision = 'reviewed_sender_or_transport_declaration'
            candidates.append({'id': f'{p.relative_to(ROOT)}:{line}:{kind}', 'source':str(p.relative_to(ROOT)), 'line':line, 'kind':kind, 'source_excerpt':snippet[:1000], 'template_endpoints':endpoints, 'batch':batch, 'classification':decision})
write('browser-candidates.json', {'scope':'Regex candidates in all repository HTML/first-party JS; jquery.js vendor excluded. Declarations and dispatch sites overlap, so counts are NOT independent operations. JS computed URLs are manually mapped in caller-contracts.json. Not runtime/browser coverage.', 'file_count_scanned':sum(p.suffix in {'.html','.js'} and p.name!='jquery.js' for p in paths), 'count':len(candidates), 'by_kind':dict(Counter(r['kind'] for r in candidates)), 'rows':candidates})
# Inventory server result URL builders, real outbound clients, cron entry decorators.
server = []
for p in paths:
    if p.suffix != '.py':continue
    source = p.read_text(); tree=ast.parse(source)
    class Visitor(ast.NodeVisitor):
        def __init__(self): self.stack=[]
        def visit_FunctionDef(self,node):
            self.stack.append(node.name)
            for deco in node.decorator_list:
                if 'single_task' in ast.unparse(deco):
                    server.append({'source':str(p.relative_to(ROOT)), 'line':node.lineno, 'caller':'.'.join(self.stack), 'kind':'execution_entry', 'expression':ast.unparse(deco), 'batch':'B7a'})
            self.generic_visit(node);self.stack.pop()
        def visit_Call(self,node):
            name=ast.unparse(node.func)
            kind=None;batch=None
            if name in {'redirect','url_for'}:
                kind='redirect_or_url_builder';batch='B2 + caller B4/B5/B6 activation'
            elif any(k.arg=='url' for k in node.keywords) and name in {'web_api_return','json_response','_users_form_response'}:
                kind='response_url';batch='B2 + caller B4/B5/B6 activation'
            elif name in {'_http.get','_http.post','requests.get','requests.post','urllib.request.urlopen'}:
                kind='outbound_HTTP';batch='B7a-business-trigger' if p.name=='crons.py' else 'B7a-review-side-channel-scope'
            if kind:server.append({'source':str(p.relative_to(ROOT)), 'line':node.lineno, 'caller':'.'.join(self.stack), 'kind':kind, 'expression':ast.unparse(node)[:450], 'batch':batch})
            self.generic_visit(node)
    Visitor().visit(tree)
write('server-boundaries.json', {'scope':'AST URL builders/response URLs and configured Python HTTP calls/execution decorators; no evaluation or network. URL builder calls overlap actual responses.', 'count':len(server), 'rows':server})
route_rows=[]
for r in roles:
    ep=r['endpoint']
    if r['pattern']=='P-X': specific='B1/B8 exemptions'
    elif ep.startswith('api.'):specific='B7b' if ep=='api.cron_add_log' else 'B1/B8 API independent entry + downstream contract'
    elif ep.startswith('main.'):
        specific='B3/B4a' if ep in {'main.cron_add','main.cron_edit','main.tag_suggest'} else 'B4a/B5b' if ep=='main.cron_retire' else 'B5' if ep in {'main.cron_run_now','main.cron_reschedule','main.update_status','main.task_detail_v2'} else 'B6c/B8'
    else:
        specific='B4b' if ep in {'rbac.login','rbac.logout','rbac.register','rbac.change_password','rbac.edit_profile','rbac.complete_profile','rbac.forgot_password'} else 'B4a/B6a' if ep in {'rbac.users_add','rbac.users_edit','rbac.groups_add','rbac.groups_edit'} else 'B6b' if 'registration_' in ep else 'B6c' if 'tag_' in ep else 'B6a'
    route_rows.append(dict(r,common_batches=['B1','B2' if any(x['endpoint']==ep and x.get('navigation_filter_required') for x in json.loads((OLD/'coverage-registry.json').read_text())['rows']) else 'B8'],caller_batch=specific))
write('route-batch-map.json', {'route_count':len(route_rows),'scope':'All registered rules assigned; detailed method/caller splits are in caller-contracts.json. Not all route methods executed in B0.','rows':route_rows})
print(json.dumps({'head':head,'app_diff_empty':not bool(command('git','diff','--','app/')),'candidate_count':len(candidates),'candidate_kinds':dict(Counter(r['kind'] for r in candidates)),'server_boundaries':len(server),'route_rules':len(route_rows)},ensure_ascii=False))
