"""Frozen positive/negative evidence and disabled-target/unrelated-error calibration."""
import copy
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'scripts'))
import verify_request_id_status_browser as production

HERE = Path(__file__).resolve().parent
SOURCE = HERE / 'browser'
rows = [json.loads(line) for line in (SOURCE / 'http.jsonl').read_text().splitlines()]
logs = (SOURCE / 'request-events.jsonl').read_text()
checks = json.loads((SOURCE / 'interaction-checks.json').read_text())
results = [{'positive': production.verify(SOURCE)}]


def reject(fn, path, expected):
    try:
        fn(path)
    except ValueError as error:
        if str(error) != expected:
            raise RuntimeError('unrelated_error:' + type(error).__name__) from error
    else:
        raise RuntimeError('negative_control_accepted')


for reason in ('cancel_sent_http', 'invalid_retire_sent_post', 'request_header_mismatch',
               'actions_not_independent', 'result_not_adopted', 'file_completion_mismatch',
               'result_business_query_changed', 'result_page_identity', 'retire_not_persisted'):
    changed, counters, events = copy.deepcopy(rows), dict(checks), logs
    roots = [r for r in changed if r['path'] in ('/update_status', '/cron_retire', '/cron_reschedule')]
    result = next(r for r in changed if r['path'] == '/task_detail' and r['navigation_ids'])
    if reason == 'cancel_sent_http':
        counters['cancel_after'] += 1
    elif reason == 'invalid_retire_sent_post':
        counters['empty_retire_after'] += 1
    elif reason == 'request_header_mismatch':
        roots[0]['incoming_id'] = None
    elif reason == 'actions_not_independent':
        roots[1]['id'] = roots[0]['id']
    elif reason == 'result_not_adopted':
        result['navigation_ids'] = []
    elif reason == 'file_completion_mismatch':
        events = ''
    elif reason == 'result_business_query_changed':
        result['query_id'] = 'WRONG'
    elif reason == 'result_page_identity':
        result['has_main'] = False
    else:
        retired = next(r for r in changed if r['path'] == '/cron_list' and r['id'] == roots[-1]['id'])
        retired['task_states'][str(roots[-1]['body_id'])] = 1
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp)
        (output / 'http.jsonl').write_text('\n'.join(json.dumps(r) for r in changed))
        (output / 'request-events.jsonl').write_text(events)
        (output / 'interaction-checks.json').write_text(json.dumps(counters))
        reject(production.verify, output, reason)
        results.append({'negative': reason, 'status': 'rejected_exact_cause'})
        if reason == 'request_header_mismatch':
            namespace = {'__name__': 'b5b_mutant', '__file__': str(Path(production.__file__).resolve())}
            source = Path(production.__file__).read_text()
            if source.count('if check_headers:') != 1:
                raise RuntimeError('mutation_target_not_unique')
            exec(compile(source.replace('if check_headers:', 'if False:'), '<disabled-header-check>', 'exec'), namespace)
            try:
                reject(namespace['verify'], output, reason)
            except RuntimeError as error:
                if str(error) != 'negative_control_accepted':
                    raise
                results.append({'disabled_target_check': 'calibration_detected_acceptance', 'status': 'PASS'})
            else:
                raise RuntimeError('mutation_not_detected')
            (output / 'http.jsonl').write_text('{broken')
            try:
                reject(production.verify, output, reason)
            except RuntimeError as error:
                if str(error) != 'unrelated_error:JSONDecodeError':
                    raise
                results.append({'unrelated_exception': 'ERROR_not_counted_as_target_rejection', 'status': 'PASS'})
            else:
                raise RuntimeError('unrelated_error_misclassified')
print(json.dumps(results, indent=2))
