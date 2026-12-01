"""Reproduce cause-specific negative controls without modifying frozen evidence."""
import copy
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_request_id_b4a_evidence import verify  # noqa: E402

BASE = Path(__file__).resolve().parent
rows = [json.loads(s) for s in (BASE / 'browser/http.jsonl').read_text().splitlines()]
logs = (BASE / 'browser/request-events.jsonl').read_text()
results = []
for case, expected in (
    ('response', 'response_id_mismatch'), ('carrier', 'post_carrier_mismatch'),
    ('result', 'missing_actual_result_get'), ('log', 'completion_log_mismatch'),
    ('cancel', 'cancel_changed_user'),
):
    changed = copy.deepcopy(rows)
    events = logs
    if case == 'response':
        changed[0]['response_id'] = 'wrong'
    elif case == 'carrier':
        next(r for r in changed if r['method'] == 'POST')['incoming_id'] = None
    elif case == 'result':
        changed = [r for r in changed if not (r['path'] == '/rbac/groups' and r['method'] == 'GET')]
    elif case == 'log':
        events = ''
    elif case == 'cancel':
        next(u for u in changed[-1]['facts']['users'] if u['username'] == 'b4-disabled')['active'] = 1
    with tempfile.TemporaryDirectory(prefix='b4a-negative-') as folder:
        path = Path(folder)
        (path / 'http.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in changed))
        (path / 'request-events.jsonl').write_text(events)
        (path / 'fixture-preflight.json').write_text((BASE / 'browser/fixture-preflight.json').read_text())
        try:
            verify(path, BASE / 'interaction-checks.json')
        except ValueError as error:
            if str(error) != expected:
                raise RuntimeError('Unexpected rejection: ' + str(error)) from error
        else:
            raise RuntimeError('Mutation was accepted: ' + case)
    results.append({'case': case, 'rejected_reason': expected, 'status': 'PASS'})
print(json.dumps({'status': 'PASS', 'negative_controls': results}, indent=2))
