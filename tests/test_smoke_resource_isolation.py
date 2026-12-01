"""Real smoke factory isolation; file targets are owned sentinels, never opened."""
import io
import logging
import threading
from contextlib import contextmanager, nullcontext
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine

import app as project
from config import TestingConfig
from scripts import smoke_routes as smoke


class TestSmokeResourceIsolation(unittest.TestCase):
    def test_preimported_disk_config_uses_only_memory_and_restores_shared_objects(self):
        with tempfile.TemporaryDirectory() as directory:
            sentinel = Path(directory) / 'do-not-open.sqlite'
            sentinel.write_bytes(b'owned external sentinel')
            previous = BackgroundScheduler()
            previous.add_job(lambda: None, 'date', id='keep-pending')
            original_app = object()
            handlers = list(logging.getLogger().handlers)
            with patch.object(TestingConfig, 'SQLALCHEMY_DATABASE_URI', 'sqlite:///' + str(sentinel)), \
                    patch.object(TestingConfig, 'CRONPILOT_SCHEDULER_ENABLED', True), \
                    patch.object(project.scheduler, '_scheduler', previous), \
                    patch.object(project.scheduler, 'app', original_app):
                for _ in range(2):
                    with smoke._make_test_app() as (application, db):
                        with application.app_context():
                            self.assertEqual(str(db.engine.url), 'sqlite:///:memory:')
                        self.assertIsNot(project.scheduler.scheduler, previous)
                        ledger = application.extensions['smoke_resources']
                        self.assertTrue(ledger['connections'])
                        self.assertTrue(all(row == {'driver': 'sqlite', 'database': ':memory:'}
                                            for row in ledger['connections']))
                        self.assertEqual((ledger['scheduler_start'], ledger['outbound']), (0, 0))
                    self.assertIs(project.scheduler.scheduler, previous)
                    self.assertIs(project.scheduler.app, original_app)
                    self.assertEqual([job.id for job in previous.get_jobs()], ['keep-pending'])
                    self.assertEqual(TestingConfig.SQLALCHEMY_DATABASE_URI, 'sqlite:///' + str(sentinel))
                    self.assertTrue(TestingConfig.CRONPILOT_SCHEDULER_ENABLED)
            self.assertEqual(sentinel.read_bytes(), b'owned external sentinel')
            self.assertEqual(logging.getLogger().handlers, handlers)

    def test_nonmemory_guard_blocks_before_dispatch_even_if_caller_catches_error(self):
        with tempfile.TemporaryDirectory() as directory:
            engine = create_engine('sqlite:///' + str(Path(directory) / 'never-open.sqlite'))
            connect = Engine.connect
            forwarded = []

            def dispatch(target, *args, **kwargs):
                if target is engine:
                    forwarded.append(target)
                    return 'admitted-by-disabled-guard'
                return connect(target, *args, **kwargs)

            with patch.object(Engine, 'connect', dispatch):
                with self.assertRaisesRegex(smoke.SmokeResourceError, '^smoke_nonmemory_connection$'):
                    with smoke._make_test_app():
                        with self.assertRaisesRegex(smoke.SmokeResourceError, '^smoke_nonmemory_connection$'):
                            engine.connect()
                self.assertEqual(forwarded, [])
                with smoke._make_test_app():
                    with patch.object(smoke, '_require_memory'):
                        self.assertEqual(engine.connect(), 'admitted-by-disabled-guard')
                self.assertEqual(forwarded, [engine])
            self.assertFalse((Path(directory) / 'never-open.sqlite').exists())
            engine.dispose()

    def test_start_and_outbound_guards_and_independent_unrelated_error(self):
        import requests
        for kind in ('scheduler_start', 'outbound'):
            with self.subTest(kind=kind):
                with self.assertRaisesRegex(smoke.SmokeResourceError, '^smoke_forbidden_' + kind + '$'):
                    with smoke._make_test_app():
                        if kind == 'scheduler_start':
                            project.scheduler.start()
                        else:
                            requests.get('http://127.0.0.1:9/not-contacted')
        # Disable only the start guard, with an inert dispatcher: no real thread.
        with smoke._make_test_app():
            with patch.object(project.scheduler, 'start', Mock(return_value='admitted')):
                self.assertEqual(project.scheduler.start(), 'admitted')
            with self.assertRaisesRegex(RuntimeError, '^unrelated$'):
                with patch.object(project.scheduler, 'start', side_effect=RuntimeError('unrelated')):
                    project.scheduler.start()
        # The socket transport is replaced before disabling the HTTP guard.
        with smoke._make_test_app():
            with patch('requests.sessions.Session.request', return_value='admitted'):
                self.assertEqual(requests.get('http://127.0.0.1:9/not-contacted'), 'admitted')

    def test_factory_failure_after_db_init_disposes_engine_and_restores_wrapper(self):
        original = project.create_app
        engines = []
        prior = project.scheduler.scheduler

        def fail_after_init(name):
            application = original(name)
            with application.app_context():
                engine = project.db.engine
                engines.append(engine)
                self.disposed = patch.object(engine, 'dispose', wraps=engine.dispose)
                self.spy = self.disposed.start()
                self.addCleanup(self.disposed.stop)
            raise RuntimeError('factory-after-init')

        with patch.object(project, 'create_app', side_effect=fail_after_init):
            with self.assertRaisesRegex(RuntimeError, '^factory-after-init$'):
                with smoke._make_test_app():
                    self.fail('unreachable')
        self.assertEqual(len(engines), 1)
        self.spy.assert_called_once()
        self.assertIs(project.scheduler.scheduler, prior)

    def test_seed_and_request_failure_cleanup_and_original_state_restoration(self):
        prior = project.scheduler.scheduler
        for point in ('_seed_test_data', '_check_result'):
            with self.subTest(point=point), patch.object(smoke, point, side_effect=RuntimeError(point)):
                if point == '_seed_test_data':
                    with self.assertRaisesRegex(RuntimeError, '^_seed_test_data$'):
                        smoke._run_internal_smoke()
                else:
                    passed, failed, errors = smoke._run_internal_smoke()
                    self.assertEqual(passed, 0)
                    self.assertGreater(failed, 0)
                    self.assertEqual(len(errors), failed)
            self.assertIs(project.scheduler.scheduler, prior)

    def test_cleanup_failure_is_not_success_and_other_cleanups_still_restore(self):
        prior = project.scheduler.scheduler
        with patch('apscheduler.schedulers.background.BackgroundScheduler.remove_all_jobs',
                   side_effect=RuntimeError('cleanup-failed')):
            with self.assertRaisesRegex(RuntimeError, '^cleanup-failed$'):
                with smoke._make_test_app():
                    pass
        self.assertIs(project.scheduler.scheduler, prior)


class TestSmokeLoggingIsolation(unittest.TestCase):
    @contextmanager
    def owned_logging(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'external.log'
            handler = logging.FileHandler(path)
            formatter = logging.Formatter('%(message)s')
            handler.setFormatter(formatter)
            child = logging.getLogger('owned-smoke-independent')
            fallback = io.StringIO()
            last = logging.StreamHandler(fallback)
            try:
                with patch.object(logging.getLogger(), 'handlers', [handler]), \
                        patch.object(logging.getLogger(), 'level', logging.INFO), \
                        patch.object(child, 'handlers', [handler]), \
                        patch.object(child, 'propagate', False), \
                        patch.object(child, 'level', logging.INFO), \
                        patch.object(logging, 'lastResort', last):
                    yield path, handler, child, fallback
                    self.assertIs(handler.formatter, formatter)
                    self.assertFalse(handler._closed)
            finally:
                handler.close()
                last.close()

    def test_complete_smoke_zero_external_records_and_handlers_remain_usable(self):
        original = logging.Logger.callHandlers
        with self.owned_logging() as (path, handler, child, fallback):
            logging.getLogger().warning('outside-before')
            before = path.read_bytes()
            with smoke._make_test_app() as (app, db):
                logging.getLogger().warning('internal-root')
                child.warning('internal-child')
                with patch.object(logging.getLogger(), 'handlers', []):
                    logging.getLogger().warning('internal-fallback')
                passed, failed, errors = smoke._exercise_internal_smoke(app, db, False)
                self.assertGreater(passed, 0)
                self.assertEqual((failed, errors), (0, []))
            self.assertEqual(path.read_bytes(), before)
            self.assertEqual(fallback.getvalue(), '')
            self.assertIs(logging.Logger.callHandlers, original)
            child.warning('outside-after')
            self.assertEqual(path.read_text().splitlines(), ['outside-before', 'outside-after'])

    def test_all_failure_phases_restore_dispatch_and_keep_exact_failure(self):
        original = smoke._make_test_app
        for phase in ('factory', 'seed', 'request', 'cleanup'):
            with self.subTest(phase=phase), self.owned_logging() as (path, handler, child, fallback):
                def fail(*args, **kwargs):
                    logging.getLogger().warning('internal-' + phase)
                    raise RuntimeError('owned-' + phase)
                target = {'factory': 'create_app', 'seed': '_seed_test_data',
                          'request': '_check_result', 'cleanup': 'remove_all_jobs'}[phase]
                obj = project if phase == 'factory' else smoke
                if phase == 'cleanup':
                    obj = BackgroundScheduler
                with patch.object(obj, target, side_effect=fail):
                    if phase == 'request':
                        passed, failed, errors = smoke._run_internal_smoke()
                        self.assertEqual(passed, 0)
                        self.assertGreater(failed, 0)
                        self.assertTrue(all('owned-request' in e for e in errors))
                    else:
                        with self.assertRaisesRegex(RuntimeError, '^owned-' + phase + '$'):
                            smoke._run_internal_smoke()
                self.assertEqual(path.read_bytes(), b'')
                logging.getLogger().warning('outside-recovered')
                self.assertEqual(path.read_text().strip(), 'outside-recovered')
        self.assertIs(smoke._make_test_app, original)

    def test_partial_factory_failure_suppresses_records_through_cleanup(self):
        factory = project.create_app
        with self.owned_logging() as (path, handler, child, fallback):
            def fail(name):
                factory(name)
                logging.getLogger().warning('internal-after-db-init')
                raise RuntimeError('partial-factory')
            with patch.object(project, 'create_app', side_effect=fail):
                with self.assertRaisesRegex(RuntimeError, '^partial-factory$'):
                    with smoke._make_test_app():
                        self.fail('unreachable')
            self.assertEqual(path.read_bytes(), b'')

    def test_unrelated_thread_logs_and_reentrant_smoke_fails_before_factory(self):
        with self.owned_logging() as (path, handler, child, fallback):
            for _ in range(2):
                with smoke._make_test_app():
                    observed = []
                    ready = threading.Event()
                    def other_thread():
                        logging.getLogger().warning('outside-thread')
                        try:
                            with smoke._make_test_app():
                                observed.append('wrongly-admitted')
                        except smoke.SmokeResourceError as error:
                            observed.append(str(error))
                        finally:
                            ready.set()
                    worker = threading.Thread(target=other_thread)
                    worker.start()
                    self.assertTrue(ready.wait(5))
                    worker.join(5)
                    self.assertFalse(worker.is_alive())
                    self.assertEqual(observed, ['smoke_scope_busy'])
                    with self.assertRaisesRegex(smoke.SmokeResourceError, '^smoke_scope_busy$'):
                        with smoke._make_test_app():
                            self.fail('unreachable')
                    logging.getLogger().warning('internal-current')
            self.assertEqual(path.read_text().splitlines(), ['outside-thread', 'outside-thread'])

    def test_log_guard_disabled_mutant_is_detected_without_hiding_unrelated_error(self):
        with self.owned_logging() as (path, handler, child, fallback):
            with patch.object(smoke, '_isolated_logging', nullcontext):
                with smoke._make_test_app():
                    logging.getLogger().warning('internal-mutant')
            self.assertIn('internal-mutant', path.read_text())
            with self.assertRaisesRegex(RuntimeError, '^unrelated$'):
                with smoke._make_test_app():
                    raise RuntimeError('unrelated')


if __name__ == '__main__':
    unittest.main()
