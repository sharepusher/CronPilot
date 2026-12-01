"""Read-only design contract gate, not protocol runtime verification."""
import json
from pathlib import Path

from bs4 import BeautifulSoup

FOLDER = Path(__file__).resolve().parent
ROOT = FOLDER.parents[3]
soup = BeautifulSoup((ROOT / 'doc/design/P0-A-lite-Request-ID协议设计-2026-10.html').read_text(), 'html.parser')
registry = json.loads((FOLDER / 'coverage-registry.json').read_text())['rows']
patterns = json.loads((FOLDER / 'operation-roles-rev9.json').read_text())['rows']
key = lambda r: (r['registry_id'], r['endpoint'], r['url'])
assert {key(r) for r in registry} == {key(r) for r in patterns}
assert len(patterns) == len(registry) == 72
assert sum(r['pattern'] == 'P-X' for r in patterns) == 9
rows = soup.find(id='all-operation-map').find_next('table').find_all('tr')[1:]
assert len(rows) == len(patterns)
for row, expected in zip(rows, patterns):
    values = [cell.get_text() for cell in row.find_all('td')]
    assert values[0].startswith(expected['registry_id'] + ' ')
    assert values[1:] == [expected['url'], expected['pattern'], expected['contract'], expected['interface_role'], expected['generation_responsibility']]
anchors = ['implementation-contract', 'root-lifecycle', 'url-contract', 'all-operation-map', 'scope-placement', 'cache-logging-contract', 'rev8-acceptance']
for anchor in anchors:
    assert len(soup.find_all(id=anchor)) == 1, anchor
text = soup.get_text()
assert '版本：rev.9' in text
assert len(soup.find_all(id='interface-chain-map')) == 1
for n in range(1, 9):
    assert f'链路L{n:02}' in text
for rid in ['RID-002', 'RID-034', 'RID-035']:
    assert next(r for r in patterns if r['registry_id'] == rid)['interface_role'].startswith('D：')
for n in range(1, 11):
    assert f'R7-{n:02}' in text
for token in ['adopt', 'begin', 'next', 'single_task', 'private,no-store', '未验证', '不表示10项发现已通过运行验收']:
    assert token in text, token
print('PASS: 72 unique route mappings (63 TRACK/9 EXEMPT), 8 concrete chains, generation/continuation roles, 7 contracts; document only')
