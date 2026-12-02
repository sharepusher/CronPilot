#!/usr/bin/env python3
"""Read-only source probe: rm succeeds, absence query fails, then close retries.

All Docker transport is substituted; subprocess.run is globally blocked. Only
this process's temporary allocation and the explicit JSON evidence are written.
"""
import ast
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from scripts.backend_test_resources import OwnedDockerService, ResourceError


def probe():
    fixture_path = ROOT / 'tests/test_backend_test_resources.py'
    tree = ast.parse(fixture_path.read_text())
    fixture = next(node for node in tree.body
                   if isinstance(node, ast.ClassDef) and node.name == 'RecoveryDaemon')
    namespace = {'json': json, 'subprocess': subprocess}
    # Compile only the transport class, never execute test-module imports/setup.
    exec(compile(ast.Module(body=[fixture], type_ignores=[]),
                 '<RecoveryDaemon-only>', 'exec'), namespace)
    result = {
        'status': 'NOT_RUN',
        'boundary': 'owned temporary directory; fake Docker; subprocess.run globally forbidden',
        'source_sha256': {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
                          for name in ('scripts/backend_test_resources.py',
                                       'tests/test_backend_test_resources.py')},
        'attempts': [],
    }
    with tempfile.TemporaryDirectory(prefix='cronpilot-review-cleanup-') as temporary:
        with patch('subprocess.run', side_effect=AssertionError('real subprocess forbidden')) as blocked:
            owner = OwnedDockerService('redis', Path(temporary))
            daemon = namespace['RecoveryDaemon'](owner)
            fail_absence = [True]

            def transport(*args, **kwargs):
                # Real Docker inspect fails after successful deletion. The
                # existing fixture otherwise returns an impossible live identity.
                if args[0] == 'inspect' and not daemon.created:
                    raise ResourceError('docker_command_failed')
                if (args[0] == 'ps' and args[-1].startswith('id=')
                        and not daemon.created and fail_absence[0]):
                    fail_absence[0] = False
                    raise subprocess.TimeoutExpired('docker ps', 30)
                return daemon(*args, **kwargs)

            try:
                with patch.object(owner, '_docker', side_effect=transport):
                    owner._create_container()
                    for attempt in (1, 2, 3):
                        error = None
                        try:
                            owner.close()
                        except BaseException as caught:
                            error = {'type': type(caught).__name__,
                                     'reason': str(caught)}
                        result['attempts'].append({
                            'attempt': attempt, 'error': error,
                            'container_exists': daemon.created,
                            'creation_state': owner.creation_state,
                            'closed': owner.closed,
                            'private_directory_retained': owner._private.root.exists(),
                        })
                result['rm_calls'] = sum(call[0] == 'rm' for call in daemon.calls)
                rows = result['attempts']
                reproduced = (rows[0]['error']['type'] == 'TimeoutExpired'
                              and all(row['error'] is not None and not row['container_exists']
                                      and row['creation_state'] == 'created'
                                      and not row['closed'] and row['private_directory_retained']
                                      for row in rows)
                              and all(row['error']['type'] == 'ResourceError' for row in rows[1:])
                              and result['rm_calls'] == 1)
                result['status'] = 'FINDING_REPRODUCED' if reproduced else 'NOT_REPRODUCED'
            finally:
                if owner._private is not None:
                    # This probe owns every file and has no real container.
                    owner._private.close()
                    result['probe_private_directory_removed'] = not owner._private.root.exists()
                result['real_subprocess_calls'] = blocked.call_count
    result['probe_output_temporary_directory_removed'] = not Path(temporary).exists()
    return result


if __name__ == '__main__':
    evidence = probe()
    target = Path(__file__).with_name('cleanup-retry.json')
    target.write_text(json.dumps(evidence, indent=2) + '\n')
    print(json.dumps(evidence, indent=2))
    raise SystemExit(0 if evidence['status'] == 'FINDING_REPRODUCED' else 1)
