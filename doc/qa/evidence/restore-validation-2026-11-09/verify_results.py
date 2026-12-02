"""Cross-check archived browser observations against actual fixture HTTP records."""
import json
from pathlib import Path

folder = Path(__file__).resolve().parent
browser = json.loads((folder / 'browser-observations.json').read_text())
http = json.loads((folder / 'server-observations.json').read_text())
slow = browser['held_suggestion_return']
if slow['before_seed'] == slow['after_seed'] or slow['pageshow_persisted']:
    raise SystemExit('Archive does not establish the recorded reload outcome')
if not slow['suggest_rejected_at'] < slow['pagehide_at'] < slow['pageshow_at']:
    raise SystemExit('Browser cancellation ordering mismatch')
fresh = [row for row in http if row.get('path') == '/api/tags/suggest'
         and row.get('incoming_id') == slow['after_seed']
         and row.get('response_id') == slow['after_seed']]
held = [row for row in http if row.get('event') == 'hold_start'
        and row.get('id') == slow['before_seed']]
if not fresh or not held or fresh[0]['cache_control'] != 'private, no-store':
    raise SystemExit('Real held/fresh requests or production cache contract missing')
control = browser['cache_eligible_control']
if control['pageshow_persisted'] or control['before_document'] == control['after_document']:
    raise SystemExit('Control outcome differs; reassess the reachability conclusion')
print('PASS archive cross-check: real held request; cancellation; new ID; no-store preserved')
print('RESULT: NO_FAILURE_OBSERVED; BFCache positive control NOT_ESTABLISHED')
