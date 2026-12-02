"""B4b cause-specific mutations of redacted CUA observations; frozen input stays intact."""
import copy
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_request_id_auth_browser import verify  # noqa: E402

BASE = Path(__file__).resolve().parent
rows = [json.loads(line) for line in (BASE / 'browser/http.jsonl').read_text().splitlines()]
events = (BASE / 'browser/request-events.jsonl').read_text()
results = []
for case, expected in [('response', 'response_mismatch'), ('carrier', 'carrier_mismatch'),
                       ('file', 'file_log_mismatch'), ('future', 'future_form_not_independent'),
                       ('effect', 'profile_effect_missing')]:
    changed = copy.deepcopy(rows)
    logs = events
    if case == 'response':
        changed[0]['response_id'] = 'bad'
    elif case == 'carrier':
        next(r for r in changed if r['navigation_ids'])['navigation_ids'].append('duplicate')
    elif case == 'file':
        logs = ''
    elif case == 'future':
        row = next(r for r in changed if r['path'] == '/rbac/login' and r['method'] == 'GET'
                   and r['completion'] == ['1'])
        row['forms'][0]['id'] = row['id']
    else:
        changed[-1]['completed_profile'] = False
    with tempfile.TemporaryDirectory(prefix='auth-negative-') as folder:
        path = Path(folder)
        (path / 'http.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in changed))
        (path / 'request-events.jsonl').write_text(logs)
        try:
            verify(path)
        except ValueError as error:
            if str(error) != expected:
                raise RuntimeError('Wrong rejection: ' + str(error)) from error
        else:
            raise RuntimeError('Mutation accepted: ' + case)
    results.append({'case': case, 'rejected_reason': expected})
print(json.dumps({'status': 'PASS', 'negative_controls': results}, indent=2))
