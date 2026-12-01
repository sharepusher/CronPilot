"""Cause-specific B5a evidence controls; frozen inputs remain unchanged."""
import copy
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
from verify_request_id_run_now_browser import verify

HERE = Path(__file__).resolve().parent
rows = [json.loads(x) for x in (HERE / 'browser/http.jsonl').read_text().splitlines()]
logs = (HERE / 'browser/request-events.jsonl').read_text()
checks = json.loads((HERE / 'interaction-checks.json').read_text())
results = [{'positive': verify(HERE / 'browser')}]
for reason in ('cancel_sent_post', 'independent_actions_reused_id',
               'action_root_or_header_mismatch', 'detail_result_not_adopted',
               'file_completion_mismatch', 'json_contract_changed'):
    changed = copy.deepcopy(rows)
    counters = dict(checks)
    events = logs
    posts = [r for r in changed if r['path'] == '/cron_run_now' and r.get('errcode') == 0]
    if reason == 'cancel_sent_post':
        counters['cancel_after'] += 1
    elif reason == 'independent_actions_reused_id':
        posts[1]['id'] = posts[0]['id']
    elif reason == 'action_root_or_header_mismatch':
        posts[0]['incoming_id'] = None
    elif reason == 'detail_result_not_adopted':
        changed = [r for r in changed if r['path'] != '/job_log_detail']
    elif reason == 'file_completion_mismatch':
        events = ''
    else:
        posts[0]['url'] += '&_cp_trace=' + posts[0]['id']
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / 'browser'
        output.mkdir()
        (output / 'http.jsonl').write_text('\n'.join(json.dumps(r) for r in changed))
        (output / 'request-events.jsonl').write_text(events)
        (output.parent / 'interaction-checks.json').write_text(json.dumps(counters))
        try:
            verify(output)
        except ValueError as error:
            if str(error) != reason:
                raise RuntimeError('wrong cause: %s != %s' % (error, reason)) from error
            results.append({'negative': reason, 'status': 'rejected_expected_cause'})
        else:
            raise RuntimeError('negative control accepted: ' + reason)
print(json.dumps(results, indent=2))
