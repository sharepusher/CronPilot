"""Audit-only preflight; does not create environments, contact services or mutate Git."""
import importlib
import json
import subprocess
import sys
from pathlib import Path

root = Path.cwd().resolve()
required = ('app/__init__.py', 'tests', 'conf.ci.ini', '.git')
missing = [name for name in required if not (root / name).exists()]
if missing:
    raise SystemExit('missing repository prerequisites: ' + ', '.join(missing))
if not ((3, 8) <= sys.version_info[:2] <= (3, 11)):
    raise SystemExit('unsupported audit interpreter')
for name in ('flask', 'sqlalchemy', 'pymysql', 'requests'):
    importlib.import_module(name)
head = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
subprocess.check_output(['git', 'show', head + ':app/__init__.py'])
print(json.dumps({'status': 'PASS', 'head': head, 'python': sys.version.split()[0],
                  'scope': 'repository metadata and installed imports only; resource targets need separate validation'}))
