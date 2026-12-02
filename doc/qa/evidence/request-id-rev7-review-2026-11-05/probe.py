"""Read-only source snapshot and URL composition probe; no project app imports."""
import hashlib
import json
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

ROOT = Path(__file__).resolve().parents[4]
FILES = ['doc/design/P0-A-lite-Request-ID协议设计-2026-10.html', 'app/rbac/decorators.py', 'app/rbac/safe_redirect.py', 'app/__init__.py', 'app/logging_config.py', 'app/crons.py', 'app/static/js/common-redesign.js', 'app/static/js/cron-status.js']
source = (ROOT / 'app/rbac/decorators.py').read_text()
assert "redirect(f'/rbac/login?next={next_url}')" in source
tracking = '4ba91ec2-46e3-4622-b727-d016bdc9c38c'
target = f'/rbac/users?username=alice&_cp_trace={tracking}&page=2'
existing = '/rbac/login?next=' + target
parsed = parse_qs(urlsplit(existing).query)
assert parsed['next'] == ['/rbac/users?username=alice']
assert parsed['_cp_trace'] == [tracking]
assert parsed['page'] == ['2']
encoded = '/rbac/login?' + urlencode({'next': target})
assert parse_qs(urlsplit(encoded).query)['next'] == [target]
result = {'scope': 'URL composition only; existing source pattern, not implemented rev.7, no app/DB/network', 'source_sha256': {f: hashlib.sha256((ROOT / f).read_bytes()).hexdigest() for f in FILES}, 'target': target, 'existing_redirect': existing, 'parsed_login_query': parsed, 'encoded_reference': encoded, 'assertions': '5 passed'}
Path(__file__).with_name('probe-result.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
print('PASS: source snapshot and 5 URL composition assertions; no app/DB/network')
