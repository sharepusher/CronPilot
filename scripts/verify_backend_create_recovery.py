#!/usr/bin/env python3
"""Owned real-Docker create/cleanup proof; existing images only, no DB startup."""
import argparse
import hashlib
import json
import select
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.acceptance_resources import safe_output
from scripts.backend_test_resources import OwnedDockerService, ResourceError
from scripts.verification_cancellation import VerificationCancellation


def verify(output, backends, images, cancellation=None):
    results = {'status': 'NOT_RUN', 'scenes': [], 'cleanup': 'NOT_RUN',
               'boundary': 'real Docker create/inspect/rm; no container start, DB connection or image pull'}
    owners = []
    sources = ('scripts/backend_test_resources.py', 'scripts/verify_backend_create_recovery.py',
               'scripts/verification_cancellation.py')
    before = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in sources}
    try:
        # Resolve every prerequisite before allocating any container.
        pinned = {}
        for backend in backends:
            probe = OwnedDockerService(backend, output, cancellation=cancellation)
            image = images.get(backend) or probe.IMAGES[backend]
            try:
                probe._docker('info', '--format', '{{.ID}}')
                pinned[backend] = probe._docker('image', 'inspect', image, '--format', '{{.Id}}')
            except (OSError, ResourceError, subprocess.TimeoutExpired):
                results['reason'] = 'existing_docker_or_image_required:' + backend
                return results

        def allocate(backend, slug):
            if cancellation is not None:
                cancellation.checkpoint('allocate')
            folder = output / slug
            folder.mkdir()
            owner = OwnedDockerService(backend, folder, cancellation=cancellation)
            owner.IMAGES = dict(owner.IMAGES, **{backend: pinned[backend]})
            owners.append(owner)  # cleanup registered before creation
            return owner

        for backend in backends:
            sentinel = allocate(backend, backend + '-sentinel')
            sentinel._create_container()
            sentinel_id = sentinel.container_id
            for lost in (False, True):
                slug = backend + ('-lost-response' if lost else '-normal')
                owner = allocate(backend, slug)
                original = owner._docker
                hidden = [lost]

                def transport(*args, **kwargs):
                    response = original(*args, **kwargs)
                    if lost and args[0] == 'create':
                        raise subprocess.TimeoutExpired('owned create response deliberately discarded', 30)
                    if hidden[0] and args[0] == 'ps' and args[-1].startswith('label='):
                        hidden[0] = False
                        return ''  # transient empty discovery must not produce PASS
                    return response

                with patch.object(owner, '_docker', side_effect=transport):
                    try:
                        owner._create_container()
                    except subprocess.TimeoutExpired as error:
                        if not lost:
                            raise
                        owner._close_after_error(error)
                    else:
                        if lost:
                            raise AssertionError('lost_response_not_exercised')
                        owner.close()
                if not owner.closed or owner._private.root.exists():
                    raise AssertionError('owned_cleanup_not_complete')
                info = sentinel.assert_identity()
                if info['Id'] != sentinel_id:
                    raise AssertionError('sentinel_changed')
                receipt = json.loads((owner.output / 'service-ownership.json').read_text())
                if receipt.get('cleanup') != 'PASS':
                    raise AssertionError('cleanup_receipt_not_pass')
                results['scenes'].append({'scene': slug, 'status': 'PASS', 'container_id': owner.container_id,
                                          'image_id': owner.image_id, 'volume': owner._volume_name,
                                          'sentinel_unchanged': True, 'cleanup': receipt['cleanup']})

            retry = allocate(backend, backend + '-remove-query-retry')
            retry._create_container()
            original = retry._docker
            removed = [False]
            injected = [False]

            def query_loss(*args, **kwargs):
                response = original(*args, **kwargs)
                if args[0] == 'rm':
                    removed[0] = True
                if removed[0] and not injected[0] and args[0] == 'ps':
                    injected[0] = True
                    raise subprocess.TimeoutExpired('owned absence response discarded', 30)
                return response

            with patch.object(retry, '_docker', side_effect=query_loss):
                try:
                    retry.close()
                except subprocess.TimeoutExpired:
                    if retry.closed or not retry._private.root.exists():
                        raise AssertionError('query_failure_did_not_retain_capability')
                else:
                    raise AssertionError('query_failure_not_exercised')
                retry.close()
            if not injected[0] or not retry.closed or retry._private.root.exists():
                raise AssertionError('query_retry_not_complete')
            sentinel.assert_identity()
            results['scenes'].append({'scene': backend + '-remove-query-retry', 'status': 'PASS',
                                      'first_cleanup': 'ERROR', 'cleanup': 'PASS',
                                      'container_id': retry.container_id, 'volume': retry._volume_name,
                                      'sentinel_unchanged': True})

            collision = allocate(backend, backend + '-collision')
            collision.name = sentinel.name
            try:
                collision._create_container()
            except ResourceError as error:
                if str(error) != 'backend_name_preexisting':
                    raise
                collision._close_after_error(error)
            else:
                raise AssertionError('name_collision_accepted')
            sentinel.assert_identity()
            results['scenes'].append({'scene': backend + '-collision', 'status': 'PASS',
                                      'sentinel_unchanged': True, 'cleanup': 'PASS'})
            sentinel.close()
        expected = {b + '-' + s for b in backends
                    for s in ('normal', 'lost-response', 'remove-query-retry', 'collision')}
        if {row['scene'] for row in results['scenes']} != expected:
            raise AssertionError('required_matrix_incomplete')
        results['status'] = 'PASS'
    except BaseException as error:
        results.update(status='FAIL' if isinstance(error, AssertionError) else 'ERROR',
                       reason=str(error) if isinstance(error, (AssertionError, ResourceError))
                       else type(error).__name__)
        results['primary_error'] = {'type': type(error).__name__}
    finally:
        errors = []
        for owner in reversed(owners):
            try:
                owner.close()
            except BaseException as error:
                errors.append({'run_id': owner.run_id, 'error_type': type(error).__name__,
                               'private_directory_retained': str(owner._private.root) if owner._private else None})
        results['cleanup'] = 'ERROR' if errors else 'PASS'
        if errors:
            results.update(status='ERROR', cleanup_errors=errors)
        results['source_sha256'] = before
        results['source_after'] = {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in sources}
        if results['source_after'] != before:
            results.update(status='ERROR', reason='source_changed_during_verification')
        if cancellation is not None:
            cancellation.apply(results)
        (output / 'result.json').write_text(json.dumps(results, indent=2) + '\n')
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True, type=Path)
    parser.add_argument('--backends', nargs='+', choices=('mysql', 'redis'), default=['mysql', 'redis'])
    parser.add_argument('--mysql-image', help='explicit already installed image ID; no tags modified')
    parser.add_argument('--redis-image', help='explicit already installed image ID; no tags modified')
    parser.add_argument('--cancel-at', choices=('create-response', 'cleanup'))
    args = parser.parse_args()
    output = safe_output(args.output_dir, ROOT)
    run = subprocess.run
    notified = [False]

    def observed_run(argv, **kwargs):
        response = run(argv, **kwargs)
        operation = 'create' if args.cancel_at == 'create-response' else 'rm'
        if args.cancel_at and not notified[0] and argv[:2] == ['docker', operation] and not response.returncode:
            notified[0] = True
            print('CANCEL_READY', flush=True)
            if not select.select([sys.stdin], [], [], 30)[0]:
                raise RuntimeError('cancellation_handshake_timeout')
            if sys.stdin.readline().strip() != 'SIGNALLED':
                raise RuntimeError('cancellation_handshake_failed')
        return response

    with VerificationCancellation() as cancellation:
        with patch.object(subprocess, 'run', side_effect=observed_run):
            result = verify(output, list(dict.fromkeys(args.backends)),
                            {'mysql': args.mysql_image, 'redis': args.redis_image}, cancellation)
        cancellation.apply(result)
        (output / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: result[k] for k in ('status', 'cleanup')}))
    if cancellation.signum is not None:
        cancellation.apply(result)
        (output / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        return 128 + cancellation.signum
    return 0 if result['status'] == 'PASS' else 1 if result['status'] == 'FAIL' else 2


if __name__ == '__main__':
    raise SystemExit(main())
