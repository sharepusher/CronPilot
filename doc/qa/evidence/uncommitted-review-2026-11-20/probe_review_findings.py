"""Read-only production-code probes; REPRODUCED means a defect, not acceptance PASS.

No real Docker calls. SQLAlchemy connections and scheduler starts are blocked
before resource access. Run from the repository with its installed Python.
"""
import json
import subprocess
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]


def docker_lost_response():
    from scripts.backend_test_resources import OwnedDockerService
    remaining = []

    def docker(*args, **kwargs):
        if args[0] == 'info':
            return 'review-owned-daemon'
        if args[:2] == ('image', 'inspect'):
            return 'sha256:review-owned-image'
        if args[0] == 'create':
            remaining.append('daemon-created-container')
            raise subprocess.TimeoutExpired('docker create', 30)
        if args[0] == 'rm':
            remaining.clear()
            return ''
        raise AssertionError('unexpected docker operation')

    with tempfile.TemporaryDirectory() as tmp:
        owner = OwnedDockerService('redis', Path(tmp))
        with patch.object(owner, '_docker', side_effect=docker):
            try:
                with owner:
                    pass
            except subprocess.TimeoutExpired:
                pass
        record = json.loads((Path(tmp) / 'service-ownership.json').read_text())
        return {'external_resource_remaining': remaining, 'container_id': owner.container_id,
                'closed': owner.closed, 'cleanup': record.get('cleanup'),
                'private_configuration_exists': owner._private.root.exists()}


def smoke_before_connect():
    import app
    from config import TestingConfig
    from scripts import smoke_routes
    from sqlalchemy.engine import Engine

    class Blocked(Exception):
        pass

    records = []

    def connect_guard(engine, *args, **kwargs):
        records.append({'event': 'connection_blocked', 'driver': engine.url.drivername,
                        'database': engine.url.database})
        raise Blocked('BEFORE opening database')

    def scheduler_guard(*args, **kwargs):
        records.append({'event': 'scheduler_start_blocked'})
        raise Blocked('BEFORE scheduler start')

    for phase in ('scheduler', 'business'):
        records.append({'phase': phase, 'preimport_testing_uri': TestingConfig.SQLALCHEMY_DATABASE_URI,
                        'scheduler_enabled': TestingConfig.CRONPILOT_SCHEDULER_ENABLED})
        with patch.object(app, 'setup_logging'), patch.object(Engine, 'connect', connect_guard), \
                patch.object(app.scheduler, 'start', side_effect=scheduler_guard if phase == 'scheduler' else None):
            try:
                smoke_routes._make_test_app()
            except Blocked:
                pass
    return records


if __name__ == '__main__':
    import sys
    sys.path.insert(0, str(ROOT))
    print(json.dumps({'docker_lost_response': docker_lost_response(),
                      'smoke_before_connect': smoke_before_connect(),
                      'boundary': 'Docker substitute; all Engine.connect and scheduler.start blocked'},
                     ensure_ascii=False, indent=2))
