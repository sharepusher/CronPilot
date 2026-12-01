"""Evaluate existing guard behavior in controlled copies; no implementation edits."""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
B0 = ROOT / 'doc/qa/evidence/request-id-b0-2026-11-05'
OUT = Path(__file__).resolve().parent
source_files = ['app/request_tracking.py', 'app/logging_config.py', 'app/__init__.py',
                'tests/test_request_tracking.py', 'tests/test_request_tracking_integration.py',
                'tests/test_request_tracking_final_response.py']
protected = list(B0.glob('*')) + [ROOT/name for name in source_files]
protected = [path for path in protected if path.is_file()]
before = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in protected}
work = json.loads((B0/'worktree-baseline.json').read_text())

def run(script, optimized=False):
    result = subprocess.run([sys.executable, '-B'] + (['-O'] if optimized else []) + [str(script)],
                            cwd=script.parents[4], capture_output=True, text=True)
    return {'exit_code': result.returncode, 'stdout': result.stdout.splitlines(),
            'failure_tail': result.stderr.splitlines()[-2:]}

results = {'scope':'Assessment only; no app, original verifier, baseline, plan or tests changed. No DB, scheduler or network.',
           'current_normal':run(B0/'verify_baseline.py'),
           'current_optimized':run(B0/'verify_baseline.py', optimized=True)}
if results['current_normal']['exit_code'] == 0 or results['current_optimized']['exit_code'] != 0:
    raise RuntimeError('Unexpected current/optimized behavior; inspect before concluding')
blobs = {}
for name, expected in work['source_sha256'].items():
    blob = subprocess.check_output(['git', 'show', work['head'] + ':' + name], cwd=ROOT)
    if hashlib.sha256(blob).hexdigest() != expected:
        raise RuntimeError('Frozen source cannot be reconstructed: ' + name)
    blobs[name] = blob
results['frozen_head_source_count'] = len(blobs)
results['frozen_source_all_hashes_match'] = True
with tempfile.TemporaryDirectory(prefix='cronpilot-p2-guard-', dir='/private/tmp') as directory:
    replay = Path(directory)
    for name, blob in blobs.items():
        target = replay / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(blob)
    evidence = replay / 'doc/qa/evidence/request-id-b0-2026-11-05'
    evidence.mkdir(parents=True)
    for source in B0.glob('*'):
        if source.is_file():
            shutil.copyfile(source, evidence/source.name)
    # The old verifier runs git diff against the index. A temporary index holds
    # the reconstructed source; hashes, not a synthetic commit, prove its identity.
    subprocess.run(['git','init','-q',str(replay)], check=True, capture_output=True)
    subprocess.run(['git','-C',str(replay),'add','--','app'], check=True, capture_output=True)
    results['frozen_positive'] = run(evidence/'verify_baseline.py')
    results['frozen_negative'] = run(evidence/'verify_negative_cases.py')
    if results['frozen_positive']['exit_code'] != 0 or results['frozen_negative']['exit_code'] != 0:
        raise RuntimeError('Positive/negative frozen replay failed; inspect fixture')
    driver = evidence/'noop_control.py'
    driver.write_text("import runpy\nfrom pathlib import Path\nns=runpy.run_path(str(Path(__file__).with_name('verify_negative_cases.py')))\nns['run_case']('NO-OP CONTROL', 'caller-contracts.json', lambda data: None)\n")
    results['frozen_noop_control'] = run(driver)
    if results['frozen_noop_control']['exit_code'] == 0:
        raise RuntimeError('Clean no-op unexpectedly accepted as a negative proof')
    # Add unrelated source drift in the disposable copy, without touching the
    # target data files: the same harness now reports even the no-op as PASS.
    with (replay/'app/__init__.py').open('ab') as stream:
        stream.write(b'\n# unrelated review fixture source drift\n')
    results['drifted_positive'] = run(evidence/'verify_baseline.py')
    results['drifted_noop_control'] = run(driver)
    if results['drifted_positive']['exit_code'] == 0 or results['drifted_noop_control']['exit_code'] != 0:
        raise RuntimeError('Expected wrong-reason false positive was not reproduced')
    # Replace disposable absolute paths in traceback excerpts; no workspace details needed.
    for value in results.values():
        if isinstance(value, dict) and 'failure_tail' in value:
            value['failure_tail'] = [line.replace(str(replay), '<temporary-replay>') for line in value['failure_tail']]
after = {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest() for path in protected}
if before != after:
    raise RuntimeError('Protected input changed during assessment')
results['protected_inputs_unchanged'] = True
results['protected_sha256'] = before
(OUT/'guard-assessment-results.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({key:value for key,value in results.items() if key != 'protected_sha256'},ensure_ascii=False,indent=2))
