"""Harvest real URL rules without DB connections, scheduler setup, or logging writes."""
import ast
import inspect
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
os.environ['CRONPILOT_SCHEDULER_ENABLED'] = 'false'
os.environ['TEST_DATABASE_URL'] = 'sqlite:///:memory:'
import app as project_app
from config import TestingConfig

TestingConfig.SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
TestingConfig.CRONPILOT_SCHEDULER_ENABLED = False
with patch.object(project_app, 'setup_logging'), \
     patch.object(project_app.scheduler, 'init_app') as init_scheduler, \
     patch.object(project_app.scheduler, 'start') as start_scheduler, \
     patch('sqlalchemy.engine.Engine.connect', side_effect=AssertionError('database access forbidden')) as db_connect:
    app = project_app.create_app('testing')
    rows = []
    for rule in sorted(app.url_map.iter_rules(), key=lambda r: (r.endpoint, r.rule)):
        view = app.view_functions[rule.endpoint]
        original = inspect.unwrap(view)
        source_file = inspect.getsourcefile(original)
        try:
            source_line = inspect.getsourcelines(original)[1]
        except (OSError, TypeError):
            source_line = None
        if source_file:
            try:
                source_file = str(Path(source_file).resolve().relative_to(ROOT))
            except ValueError:
                source_file = str(source_file)
        rows.append({'endpoint': rule.endpoint, 'url': rule.rule,
                     'methods': sorted(rule.methods),
                     'source': source_file, 'source_line': source_line})
    assert not start_scheduler.called and not db_connect.called
    assert app.config['SQLALCHEMY_DATABASE_URI'] == 'sqlite:///:memory:'
    result = {'scope': 'Actual testing app URL map, business DB in-memory; scheduler init/start mocked; Engine.connect forbidden; app logging setup mocked',
              'rules': rows, 'url_rule_count': len(rows),
              'db_connection_attempts': db_connect.call_count,
              'scheduler_start_calls': start_scheduler.call_count}
print(json.dumps(result, ensure_ascii=False, indent=2))
