"""External rename/create, lifecycle ownership and failure isolation contracts."""
import io
import logging
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from flask import Flask

from app import logging_config as lc


class TestExternalRotation(unittest.TestCase):
    def test_rename_create_reopens_and_retains_both_records(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'active.log'
            handler = lc._SafeWatchedFileHandler(path, encoding='UTF-8')
            self.addCleanup(handler.close)
            handler.handle(logging.makeLogRecord({'msg': 'before 中文'}))
            inode = path.stat().st_ino
            path.rename(path.with_suffix('.old'))
            path.touch()
            handler.handle(logging.makeLogRecord({'msg': 'after 中文'}))
            self.assertNotEqual(path.stat().st_ino, inode)
            self.assertEqual(path.read_text(), 'after 中文\n')
            self.assertEqual(path.with_suffix('.old').read_text(), 'before 中文\n')
            self.assertFalse(hasattr(handler, 'doRollover'))

    def test_runtime_reopen_fault_is_bounded_and_nonrecursive(self):
        with tempfile.TemporaryDirectory() as directory:
            handler = lc._SafeWatchedFileHandler(Path(directory) / 'active.log')
            self.addCleanup(handler.close)
            with patch.object(handler, 'reopenIfNeeded', side_effect=PermissionError('secret')), \
                    patch.object(lc, '_last_logging_failure', float('-inf')), \
                    patch.object(lc.sys, 'stderr', new_callable=io.StringIO) as stream:
                for _ in range(2):
                    self.assertFalse(handler.handle(logging.makeLogRecord({'msg': 'secret'})))
                self.assertEqual(stream.getvalue(), 'CronPilot logging failure; log output may be incomplete.\n')

    def test_setup_closes_only_owned_handlers_and_preserves_levels(self):
        root = logging.getLogger()
        saved = root.handlers[:], root.level
        independent = logging.NullHandler()
        root.handlers = [independent]
        app = Flask('logrotate-owned-fixture')
        try:
            with tempfile.TemporaryDirectory() as directory:
                logs = Path(directory) / 'datas/logs'
                logs.mkdir(parents=True)
                with patch.object(lc, 'configs', side_effect=lambda key: {'log_level': 'INFO', 'log_json_enabled': '1'}[key]):
                    lc.setup_logging(app, directory)
                    previous = [h for h in root.handlers if isinstance(h, lc._SafeWatchedFileHandler)]
                    lc.setup_logging(app, directory)
                self.assertTrue(all(h.stream is None for h in previous))
                self.assertIn(independent, root.handlers)
                self.assertEqual(len(root.handlers), 3)
                root.info('info-once')
                root.error('error-once')
                self.assertEqual(len((logs / 'info.log').read_text().splitlines()), 1)
                self.assertEqual(len((logs / 'error.log').read_text().splitlines()), 1)
        finally:
            for handler in root.handlers[:]:
                if isinstance(handler, lc._SafeWatchedFileHandler):
                    handler.close()
            root.handlers, root.level = saved

    def test_invalid_startup_path_raises(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(IsADirectoryError):
                lc._SafeWatchedFileHandler(directory)

    def test_access_construction_error_is_isolated(self):
        from app.gunicorn_logger import CronPilotLogger
        logger = object.__new__(CronPilotLogger)
        with patch('app.gunicorn_logger.report_logging_failure') as fallback:
            logger.access(object(), None, {}, None)
        fallback.assert_called_once_with()

    def test_real_access_handler_reopens_and_fault_stays_isolated(self):
        from datetime import timedelta
        from types import SimpleNamespace

        from app import gunicorn_logger as gl
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'access.log'
            with patch.object(gl, '_ACCESS_LOG_PATH', str(path)), patch.object(gl, '_ensure_log_dir'):
                handler = gl._build_access_handler()
            self.addCleanup(handler.close)
            logger = object.__new__(gl.CronPilotLogger)
            logger._access_handler = handler
            response = SimpleNamespace(status='200 OK', sent=7)
            env = {'PATH_INFO': '/before'}
            logger.access(response, None, env, timedelta(milliseconds=2))
            path.rename(path.with_suffix('.old'))
            path.touch()
            logger.access(response, None, dict(env, PATH_INFO='/after'), timedelta(milliseconds=2))
            self.assertIn('/before', path.with_suffix('.old').read_text())
            self.assertNotIn('/before', path.read_text())
            self.assertIn('/after', path.read_text())
            with patch.object(handler, 'reopenIfNeeded', side_effect=PermissionError('secret')), \
                    patch.object(lc, 'report_logging_failure') as fallback:
                logger.access(response, None, env, timedelta())
            fallback.assert_called_once_with()
