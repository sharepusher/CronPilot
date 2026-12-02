"""Read-only smoke probe; only this process's temporary handler is installed."""
import json
import logging
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from scripts.smoke_routes import _run_internal_smoke

root = logging.getLogger()
level = root.level
with tempfile.TemporaryDirectory(prefix='cp-review-log-') as directory:
    path = Path(directory) / 'owned.log'
    handler = logging.FileHandler(path)
    root.addHandler(handler)
    root.setLevel(logging.INFO)
    try:
        passed, failed, errors = _run_internal_smoke()
        handler.flush()
        data = path.read_text()
        print(json.dumps({'passed': passed, 'failed': failed, 'errors': errors,
                          'existing_handler_bytes_after': len(path.read_bytes()),
                          'request_completion_records_written': data.count('request.completed'),
                          'handler_preserved': handler in root.handlers,
                          'boundary': 'test-owned temporary handler; no developer logging configured'}))
    finally:
        root.removeHandler(handler)
        handler.close()
        root.setLevel(level)
