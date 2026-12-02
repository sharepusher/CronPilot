"""Real archived CLI, strict frozen source, optimization, and input immutability."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
B0 = ROOT / 'doc/qa/evidence/request-id-b0-2026-11-05'
work = json.loads((B0/'worktree-baseline.json').read_text())
results = []

def run(label, optimized=False, source_tree=None):
    command = [sys.executable, '-B'] + (['-O'] if optimized else []) + [str(ROOT/'scripts/verify_request_id_evidence.py')]
    if source_tree is not None:
        command.extend(['--source-tree', str(source_tree)])
    env = dict(os.environ)
    env.pop('PYTHONOPTIMIZE', None)
    result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, env=env)
    payload = json.loads(result.stdout)
    results.append({'case':label,'optimized':optimized,'exit_code':result.returncode,'result':payload})
    return result.returncode, payload

for optimized in (False, True):
    status, row = run('archive', optimized)
    if status != 0 or row['status'] != 'PASS' or len(row['negative_cases']) != 3:
        raise RuntimeError('Archive guards failed')
    status, row = run('current-source-precondition', optimized, ROOT)
    if status != 2 or row['status'] != 'NOT_RUN' or row['negative_suite'] != 'not_run':
        raise RuntimeError('Current source was misreported')
with tempfile.TemporaryDirectory(prefix='cronpilot-p2-frozen-', dir='/private/tmp') as directory:
    tree = Path(directory)
    for name, expected in work['source_sha256'].items():
        blob = subprocess.check_output(['git','show',work['head']+':'+name],cwd=ROOT)
        if hashlib.sha256(blob).hexdigest() != expected:
            raise RuntimeError('Frozen object mismatch')
        target = tree/name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(blob)
    for optimized in (False, True):
        status, row = run('matching-frozen-source',optimized,tree)
        if status != 0 or not row['strict_source_tree_checked']:
            raise RuntimeError('Matching frozen source rejected')
    with (tree/'app/__init__.py').open('ab') as stream:
        stream.write(b'\n# drift in disposable source\n')
    status, row = run('drifted-frozen-source',False,tree)
    if status != 2 or row.get('reason') != 'environment_mismatch':
        raise RuntimeError('Frozen drift accepted')
protected = json.loads((OUT/'before-protected.json').read_text())
for name, expected in protected.items():
    if hashlib.sha256((ROOT/name).read_bytes()).hexdigest() != expected:
        raise RuntimeError('Protected input changed: '+name)
(OUT/'cli-results.json').write_text(json.dumps({'runs':results,'protected_files_unchanged':len(protected)},ensure_ascii=False,indent=2)+'\n')
print('PASS: 7 real CLI runs; archive/strict source/optimization behavior correct; %d protected files unchanged' % len(protected))
