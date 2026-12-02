"""Parent-owned real Docker cancellation validation; installed images only."""
import argparse
import json
import os
import select
import signal
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.acceptance_resources import safe_output
from scripts.backend_test_resources import OwnedDockerService


def verify(output, backends, images):
    result = {'status': 'ERROR', 'scenes': []}
    try:
        for backend in backends:
            folder = output / (backend + '-sentinel')
            folder.mkdir()
            sentinel = OwnedDockerService(backend, folder)
            sentinel.IMAGES = dict(sentinel.IMAGES, **{backend: images[backend]})
            try:
                sentinel._create_container()
                for phase in ('create-response', 'cleanup'):
                    target = output / (backend + '-' + phase)
                    argv = [sys.executable, str(ROOT / 'scripts/verify_backend_create_recovery.py'),
                            '--output-dir', str(target), '--backends', backend,
                            '--' + backend + '-image', images[backend], '--cancel-at', phase]
                    child = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                             stderr=subprocess.PIPE, text=True, cwd=ROOT)
                    try:
                        if not select.select([child.stdout], [], [], 90)[0]:
                            raise AssertionError('cancel_ready_timeout')
                        if child.stdout.readline().strip() != 'CANCEL_READY':
                            raise AssertionError('cancel_ready_missing')
                        os.kill(child.pid, signal.SIGTERM)
                        stdout, stderr = child.communicate('SIGNALLED\n', timeout=180)
                        (output / (backend + '-' + phase + '.log')).write_text(stdout + stderr)
                        observed = json.loads((target / 'result.json').read_text())
                        if (child.returncode != 143 or observed.get('reason') != 'cancelled'
                                or observed['status'] != 'ERROR' or observed['cleanup'] != 'PASS'):
                            raise AssertionError('cancel_result_invalid')
                        receipts = list(target.rglob('service-ownership.json'))
                        if not receipts:
                            raise AssertionError('ownership_receipt_missing')
                        for path in receipts:
                            receipt = json.loads(path.read_text())
                            if receipt['cleanup'] != 'PASS' or not receipt['closed']:
                                raise AssertionError('owned_cleanup_incomplete')
                            if receipt.get('private_root') and Path(receipt['private_root']).exists():
                                raise AssertionError('private_directory_retained')
                            for kind, ident in [('id', receipt.get('container_id'))]:
                                if ident and sentinel._docker('ps', '-aq', '--no-trunc', '--filter', kind + '=' + ident):
                                    raise AssertionError('container_retained')
                            if receipt.get('volume_name') and sentinel._docker('volume', 'ls', '-q', '--filter',
                                    'name=^' + receipt['volume_name'] + '$'):
                                raise AssertionError('volume_retained')
                        sentinel.assert_identity()
                        result['scenes'].append({'backend': backend, 'phase': phase, 'status': 'PASS',
                                                 'exit_code': child.returncode, 'cleanup': 'PASS',
                                                 'sentinel_unchanged': True})
                    finally:
                        if child.poll() is None:
                            child.terminate()
                            child.communicate(timeout=180)
            finally:
                sentinel.close()
        result['status'] = 'PASS'
    except Exception as error:
        result['error_type'] = type(error).__name__
    (output / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--backends', nargs='+', choices=('mysql', 'redis'), default=['mysql', 'redis'])
    parser.add_argument('--mysql-image', required=True)
    parser.add_argument('--redis-image', required=True)
    args = parser.parse_args()
    result = verify(safe_output(args.output_dir, ROOT), args.backends,
                    {'mysql': args.mysql_image, 'redis': args.redis_image})
    print(json.dumps(result))
    return 0 if result['status'] == 'PASS' else 2


if __name__ == '__main__':
    raise SystemExit(main())
