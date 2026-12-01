"""Replay real B3 evidence with isolated, cause-specific corruption controls."""
import copy
import importlib.util
import json
import shutil
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
EVIDENCE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('b3_verifier', ROOT / 'scripts/verify_request_id_browser.py')
verifier = importlib.util.module_from_spec(spec)
spec.loader.exec_module(verifier)
original = [json.loads(line) for line in (EVIDENCE / 'browser/http.jsonl').read_text().splitlines()]
logs = [json.loads(line) for line in (EVIDENCE / 'browser/request-events.jsonl').read_text().splitlines()]
rid = next(row['id'] for row in original if row.get('errcode') == 0 and row['incoming_id'])
cases = [('missing_leg', 'missing_chain_leg'), ('bad_generation', 'root_or_response_mismatch'),
         ('bad_log', 'file_log_or_service_chain_mismatch'), ('inherited_list_root', 'root_owner_mismatch'),
         ('wrong_carrier', 'downstream_carrier_mismatch'), ('duplicate_log', 'file_log_or_service_chain_mismatch')]
results = []
for name, reason in cases:
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp)
        for path in (EVIDENCE / 'browser').iterdir():
            shutil.copyfile(path, output / path.name)
        rows, records = copy.deepcopy(original), copy.deepcopy(logs)
        if name == 'missing_leg':
            rows = [r for r in rows if not (r['id'] == rid and r['path'] == '/api/tags/suggest')]
        if name == 'bad_generation':
            next(r for r in rows if r['id'] == rid)['generated'] = 9
        if name == 'bad_log':
            records = []
        if name == 'inherited_list_root':
            index = next(i for i, r in enumerate(rows) if r['id'] == rid)
            parent = dict(rows[index], path='/cron_list')
            rows[index]['generated'] = 0
            rows.insert(index, parent)
        if name == 'wrong_carrier':
            next(r for r in rows if r['id'] == rid and r['path'] == '/api/tags/suggest')['incoming_id'] = None
        if name == 'duplicate_log':
            first = next(r for r in records if r.get('request_id') == rid and r.get('event') == 'request.completed')
            index = next(i for i, r in enumerate(records) if r.get('request_id') == rid and r.get('endpoint') == 'main.tag_suggest')
            records[index] = copy.deepcopy(first)
        (output / 'http.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
        (output / 'request-events.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in records))
        try:
            verifier.verify(output, 'chain')
        except ValueError as error:
            if str(error) != reason:
                raise RuntimeError('wrong rejection reason: ' + str(error))
        else:
            raise RuntimeError('corruption falsely accepted: ' + name)
        results.append({'case': name, 'rejected_with': reason})
(EVIDENCE / 'negative-controls.json').write_text(json.dumps(results, indent=2) + '\n')
print('PASS: 6 cause-specific controls against real B3 evidence')
