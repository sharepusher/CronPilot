"""Read-only source-extracted Request-ID probe; no project app or database imports."""
import ast
import hashlib
import json
import sys
import uuid
from contextvars import Context, ContextVar
from pathlib import Path

from flask import Flask, g

ROOT = Path(__file__).resolve().parents[4]
source = (ROOT / 'app/__init__.py').read_text()
tree = ast.parse(source)
node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == '_inject_trace_id')
node.decorator_list = []
ctx = ContextVar('isolated_request_id_probe', default=None)
namespace = {'_uuid': uuid, '_ctx_trace_id': ctx}
exec(compile(ast.fix_missing_locations(ast.Module(body=[node], type_ignores=[])), '<source-extracted-hook>', 'exec'), namespace)
app = Flask('isolated_request_id_probe')


def probe():
    observations = []
    for incoming in ('not-a-uuid', '4ba91ec2-46e3-4622-b727-d016bdc9c38c',
                     '4ba91ec2-46e3-4622-b727-d016bdc9c38c', None, None):
        headers = {} if incoming is None else {'X-Request-Id': incoming}
        with app.test_request_context('/isolated', headers=headers):
            namespace['_inject_trace_id']()
            value = g.trace_id
        observations.append({'incoming': incoming, 'g_trace_id': value,
                             'context_after_test_request': ctx.get()})
    assert observations[0]['g_trace_id'] == 'not-a-uuid'
    assert observations[1]['g_trace_id'] == observations[2]['g_trace_id']
    assert observations[3]['g_trace_id'] != observations[4]['g_trace_id']
    assert observations[0]['context_after_test_request'] == 'not-a-uuid'
    return observations


observations = Context().run(probe)
files = ['app/__init__.py', 'app/logging_config.py', 'app/static/js/common-redesign.js',
         'app/templates/redesign/register.html', 'app/templates/redesign/users.html',
         'app/rbac/services.py', 'doc/design/P0-A-lite-Request-ID协议设计-2026-10.html',
         'doc/design/scheduling-operation-state-machine-2026-11-04.html']
assert 'app' not in sys.modules
result = {
    'scope': 'AST-extracted existing hook in isolated Flask contexts; not full application/concurrency validation',
    'project_app_imported': False, 'database_accessed': False,
    'observations': observations,
    'findings': {'invalid_value_accepted_by_existing_hook': True,
                 'same_caller_id_preserved': True,
                 'missing_id_generates_different_values': True,
                 'hook_has_no_context_reset': True},
    'source_sha256': {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in files},
}
print(json.dumps(result, ensure_ascii=False, indent=2))
