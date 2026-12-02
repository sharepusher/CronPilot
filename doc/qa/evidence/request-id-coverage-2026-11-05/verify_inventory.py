"""Validate review inventories against current isolated routes and source hashes."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from bs4 import BeautifulSoup

FOLDER = Path(__file__).resolve().parent
ROOT = FOLDER.parents[3]
result = subprocess.run([sys.executable, str(FOLDER / 'generate_inventory.py')],
                        check=True, capture_output=True, text=True, cwd=str(ROOT))
current = json.loads(result.stdout)
saved = json.loads((FOLDER / 'coverage-registry.json').read_text())
key = lambda r: (r['endpoint'], r.get('url'), tuple(sorted(r['methods'])))
assert {key(r) for r in current['rules']} == {key(r) for r in saved['rows']}, 'route drift: review registry before implementation'
assert current['db_connection_attempts'] == current['scheduler_start_calls'] == 0
logs = json.loads((FOLDER / 'logging-inventory.json').read_text())
for filename, expected in logs['source_sha256'].items():
    assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == expected, filename
soup = BeautifulSoup((ROOT / 'doc/design/P0-A-lite-Request-ID协议设计-2026-10.html').read_text(), 'html.parser')
listed = []
for anchor in ('endpoint-registry', 'endpoint-exemptions'):
    for row in soup.find(id=anchor).find_next('table').find_all('tr')[1:]:
        cells = row.find_all('td')
        listed.append((cells[0].get_text(), cells[1].get_text(), tuple(sorted(cells[2].get_text().split(',')))))
assert set(listed) == {(r['registry_id'], r['url'], tuple(sorted(r['methods']))) for r in saved['rows']}
assert len(listed) == len(saved['rows'])
chains = json.loads((FOLDER / 'request-chain-map.json').read_text())
assert len(chains['chains']) == 8
for filename, expected in chains['source_sha256'].items():
    assert hashlib.sha256((ROOT / filename).read_bytes()).hexdigest() == expected, filename
assert len(soup.find(id='request-chain-boundaries').find_next('table').find_all('tr')) == 9
print('PASS: current isolated URL map and documented rules match; logger and 8 chain source snapshots match; no DB connections or scheduler start')
