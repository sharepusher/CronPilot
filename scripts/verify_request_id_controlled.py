#!/usr/bin/env python3
"""Historical unsafe rollover negative control + WSGI compatibility controls.

The repaired external-logrotate implementation has its own Linux proof.
"""
import argparse
import hashlib
import json
import multiprocessing
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def worker(folder, name, isolated, own_turn, next_turn, ready):
    import logging

    # Historical negative control, deliberately NOT the repaired production handler.
    # Preserve this unsafe stdlib mechanism so the oracle continues to detect loss.
    from logging.handlers import TimedRotatingFileHandler

    target = Path(folder) / (name + '.log' if isolated else 'shared.log')
    handler = TimedRotatingFileHandler(str(target), when='H', backupCount=7, utc=True)
    handler.setFormatter(logging.Formatter('%(message)s'))
    handler.rolloverAt = 4102444800  # Identical, deterministic destination; no wall-clock sleep.
    handler.emit(logging.makeLogRecord({'msg': name + '-before'}))
    ready.put(name)
    if not own_turn.wait(10):
        raise RuntimeError('worker_turn_timeout')
    handler.doRollover()
    handler.emit(logging.makeLogRecord({'msg': name + '-after'}))
    handler.close()
    next_turn.set()


def rollover_probe(folder, isolated):
    context = multiprocessing.get_context('spawn')
    a, b, end = context.Event(), context.Event(), context.Event()
    ready = context.Queue()
    processes = [context.Process(target=worker, args=(str(folder), 'A', isolated, a, b, ready)),
                 context.Process(target=worker, args=(str(folder), 'B', isolated, b, end, ready))]
    started = []
    try:
        for process in processes:
            process.start()
            started.append(process)
        if {ready.get(timeout=10), ready.get(timeout=10)} != {'A', 'B'}:
            raise AssertionError('workers_not_ready')
        a.set()
        if not end.wait(10):
            raise AssertionError('rollover_not_complete')
        for process in started:
            process.join(timeout=5)
            if process.exitcode != 0:
                raise AssertionError('worker_failed')
        observed = set()
        files = {}
        for path in folder.iterdir():
            content = path.read_text()
            files[path.name] = content
            observed.update(content.splitlines())
        expected = {'A-before', 'B-before', 'A-after', 'B-after'}
        return {'observed': sorted(observed), 'missing': sorted(expected - observed), 'files': files,
                'mode': 'process-exclusive-control' if isolated else 'historical-unsafe-stdlib-control',
                'owned_workers_stopped': all(not process.is_alive() for process in started)}
    finally:
        for process in started:
            if process.is_alive():
                process.terminate()
                process.join(timeout=5)
        ready.close()
        ready.join_thread()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    output = args.output_dir.resolve()
    if output.exists() and any(output.iterdir()):
        raise ValueError('output_not_empty')
    output.mkdir(parents=True, exist_ok=True)
    from scripts.test_preflight import inspect_environment
    before = inspect_environment(ROOT)
    result = {'status': 'ERROR', 'deployment_rollback': 'NOT_RUN', 'production': 'NOT_RUN'}
    try:
        # ExitStack-equivalent ownership: TemporaryDirectory cleanup installed before worker creation.
        with tempfile.TemporaryDirectory(prefix='cronpilot-b8-rollover-') as directory:
            root = Path(directory)
            shared, isolated = root / 'shared', root / 'isolated'
            shared.mkdir()
            isolated.mkdir()
            result['shared_rollover'] = rollover_probe(shared, False)
            result['isolated_control'] = rollover_probe(isolated, True)
            if not result['shared_rollover']['missing'] or result['isolated_control']['missing']:
                raise AssertionError('rollover_risk_or_positive_control_not_observed')
        import unittest

        from tests.test_request_id_acceptance import TestCacheAndProtocolRollback
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(TestCacheAndProtocolRollback)
        tests = unittest.TextTestRunner(verbosity=2).run(suite)
        if not tests.wasSuccessful() or tests.testsRun != 3 or tests.skipped:
            raise AssertionError('cache_or_protocol_control_failed')
        if before['source_sha256'] != inspect_environment(ROOT)['source_sha256']:
            raise AssertionError('source_changed_during_run')
        result.update(status='PASS', cache_comparison='PASS', protocol_rollback='PASS',
                      source_sha256=before['source_sha256'],
                      shared_rotation_risk='REPRODUCED',
                      deployment_readiness='NOT_ASSESSED_BY_HISTORICAL_CONTROL',
                      boundary='historical unsafe stdlib handler in two owned OS processes; forced rollover; '
                               'does not assess repaired production logrotate; see verify_logrotate_linux.py')
        return 0
    finally:
        (output / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
        inventory = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in output.iterdir() if path.is_file()}
        (output / 'sha256.json').write_text(json.dumps(inventory, indent=2) + '\n')
        print(json.dumps({key: value for key, value in result.items() if key != 'source_sha256'}))


if __name__ == '__main__':
    sys.exit(main())
