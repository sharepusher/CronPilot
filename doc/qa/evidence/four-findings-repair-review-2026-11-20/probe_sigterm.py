"""Real SIGTERM/verify control flow; Docker is entirely replaced in owned child."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CHILD = r'''
import json, os, signal, sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, sys.argv[1])
from scripts.backend_test_resources import OwnedDockerService
from scripts.verify_backend_create_recovery import verify
root = Path(sys.argv[2])
output = root / 'output'
output.mkdir()
def transport(owner, *args, **kwargs):
    if args[0] == 'info': return 'owned-probe-daemon'
    if args[0] == 'image':
        return '{"/data":{}}' if args[-1] == '{{json .Config.Volumes}}' else 'sha256:owned-probe-image'
    if args[0] == 'ps': return 'a' * 64 if (root / 'external-alive').exists() else ''
    if args[0] == 'create':
        (root / 'external-alive').write_text('owned simulation')
        (root / 'created.json').write_text(json.dumps({'private': str(owner._private.root),
            'creation_state': owner.creation_state, 'intent': bool(owner.creation_intent)}))
        os.kill(os.getpid(), signal.SIGTERM)
        return 'a' * 64
    if args[0] == 'rm':
        (root / 'external-alive').unlink()
        return 'a' * 64
    raise AssertionError('unexpected command:' + args[0])
with patch.object(OwnedDockerService, '_docker', transport):
    verify(output, ['redis'], {'redis': 'sha256:owned-probe-image'})
'''
with tempfile.TemporaryDirectory(prefix='cp-review-term-') as directory:
    root = Path(directory)
    (root / 'allocations').mkdir()
    result = subprocess.run([sys.executable, '-c', CHILD, str(ROOT), str(root)],
                            capture_output=True, text=True, timeout=15,
                            env=dict(os.environ, TMPDIR=str(root / 'allocations')))
    created = json.loads((root / 'created.json').read_text())
    print(json.dumps({'exit_code': result.returncode,
        'external_resource_simulated_alive': (root / 'external-alive').exists(),
        'private_configuration_retained': Path(created['private']).exists(),
        'result_written': (root / 'output/result.json').exists(),
        'creation_intent_recorded': created['intent'], 'creation_state': created['creation_state'],
        'boundary': 'real SIGTERM on verifier child; Docker fully replaced; only probe-owned temp files'}))
