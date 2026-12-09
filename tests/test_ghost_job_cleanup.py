# -*- coding:utf-8 -*-
"""Tests for OPT-P0-20: ghost job cleanup and retire flow hardening."""
import os
import sys
import unittest
from unittest.mock import MagicMock, patch, PropertyMock

from flask import Flask

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
sys.path.insert(0, ROOT)


def _make_app():
    app = Flask(__name__)
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['SECRET_KEY'] = 'test-secret'
    app.config['CRONPILOT_SCHEDULER_ENABLED'] = False
    app.config['CRON_DB_URL'] = ''
    return app


class _FakeCif:
    """Lightweight stand-in for CronInfos."""
    def __init__(self, id, task_name='', status=1, retire_reason=None, retired_at=None):
        self.id = id
        self.task_name = task_name
        self.status = status
        self.retire_reason = retire_reason
        self.retired_at = retired_at
        self.run_date = None


# ═══════════════════════════════════════════════════════════════════════
# Batch 1: retire flow hardening
# ═══════════════════════════════════════════════════════════════════════

class TestRetireFlowHardened(unittest.TestCase):
    """Retirement is committed before cleanup through both entry services."""

    def setUp(self):
        from app import db
        from datas.model.cron_infos import CronInfos

        self.app = _make_app()
        db.init_app(self.app)
        with self.app.app_context():
            CronInfos.__table__.create(db.engine)

    def assert_retirement(self, by_name, cleanup_error):
        from app import db
        from app.services.cron_service import retire_cron_by_id, retire_cron_by_task_name
        from datas.model.cron_infos import CronInfos

        with self.app.app_context():
            task = CronInfos(task_name='retire-test', status=1, schedule_generation='a' * 32)
            db.session.add(task)
            db.session.commit()
            ident = task.id

            def cleanup(scheduler, job_id, generation):
                with db.engine.connect() as other:
                    saved = other.execute(CronInfos.__table__.select().where(CronInfos.id == ident)).one()
                self.assertEqual(saved.status, -1)
                self.assertEqual(job_id, f'cron_{ident}')
                self.assertEqual(generation, 'a' * 32)
                if cleanup_error:
                    raise cleanup_error

            from unittest.mock import Mock
            observed = Mock(side_effect=cleanup)
            with patch('app.services.conditional_jobstore.remove_registration', observed), \
                    patch('app.services.cron_service._record_retire') as audit:
                if by_name:
                    error, result = retire_cron_by_task_name('retire-test', '手动下线')
                else:
                    error, result = retire_cron_by_id(ident, '手动下线')
            self.assertIsNone(error)
            self.assertEqual((result.status, result.retire_reason), (-1, '手动下线'))
            observed.assert_called_once()
            audit.assert_called_once_with(result)

    def test_retire_normal_success(self):
        self.assert_retirement(False, None)

    def test_retire_job_already_absent(self):
        from apscheduler.jobstores.base import JobLookupError
        self.assert_retirement(False, JobLookupError('cron_1'))

    def test_retire_remove_job_fails(self):
        self.assert_retirement(False, RuntimeError('cleanup failed'))

    def test_by_name_normal_success(self):
        self.assert_retirement(True, None)

    def test_by_name_job_lookup_error(self):
        from apscheduler.jobstores.base import JobLookupError
        self.assert_retirement(True, JobLookupError('cron_1'))

    def test_by_name_remove_job_fails(self):
        self.assert_retirement(True, RuntimeError('cleanup failed'))


# ═══════════════════════════════════════════════════════════════════════
# Batch 2: cron_check reverse scan
# ═══════════════════════════════════════════════════════════════════════

class TestCronCheckReverseScan(unittest.TestCase):
    """Tests for cron_check() reverse ghost job detection."""

    def setUp(self):
        self.app = _make_app()
        self.app_ctx = self.app.app_context()
        self.app_ctx.push()

    def tearDown(self):
        self.app_ctx.pop()

    @patch('app.crons.GHOST_TASKS')
    @patch('app.crons.ORPHAN_TASKS')
    @patch('app.crons.JOBS_ACTIVE')
    @patch('app.crons.scheduler')
    @patch('app.crons.db')
    @patch('app.crons.fetch_apscheduler_job_ids')
    def test_ghost_retired_cleaned(self, mock_fetch, mock_db, mock_sched, mock_active, mock_orphan, mock_ghost):
        """status=-1 task in scheduler should be removed."""
        mock_fetch.return_value = {'cron_1', 'cron_5'}
        mock_sched.app = self.app

        cif_active = _FakeCif(id=1, task_name='active_task', status=1)
        cif_retired = _FakeCif(id=5, task_name='retired_task', status=-1)
        mock_db.session.scalars.return_value.all.return_value = [cif_active, cif_retired]

        from app.crons import cron_check
        cron_check()

        mock_sched.remove_job.assert_called_once_with('cron_5')
        mock_ghost.set.assert_called_once_with(1)

    @patch('app.crons.GHOST_TASKS')
    @patch('app.crons.ORPHAN_TASKS')
    @patch('app.crons.JOBS_ACTIVE')
    @patch('app.crons.scheduler')
    @patch('app.crons.db')
    @patch('app.crons.fetch_apscheduler_job_ids')
    def test_stale_job_only_warns(self, mock_fetch, mock_db, mock_sched, mock_active, mock_orphan, mock_ghost):
        """Job in scheduler with no cron_infos record should only log, NOT remove."""
        mock_fetch.return_value = {'cron_1', 'cron_99'}
        mock_sched.app = self.app

        cif_active = _FakeCif(id=1, task_name='active_task', status=1)
        mock_db.session.scalars.return_value.all.return_value = [cif_active]

        from app.crons import cron_check
        cron_check()

        mock_sched.remove_job.assert_not_called()
        mock_ghost.set.assert_called_once_with(1)

    @patch('app.crons.GHOST_TASKS')
    @patch('app.crons.ORPHAN_TASKS')
    @patch('app.crons.JOBS_ACTIVE')
    @patch('app.crons.scheduler')
    @patch('app.crons.db')
    @patch('app.crons.fetch_apscheduler_job_ids')
    def test_active_job_untouched(self, mock_fetch, mock_db, mock_sched, mock_active, mock_orphan, mock_ghost):
        """Active job (status=1) should not be removed."""
        mock_fetch.return_value = {'cron_1'}
        mock_sched.app = self.app

        cif_active = _FakeCif(id=1, task_name='active_task', status=1)
        mock_db.session.scalars.return_value.all.return_value = [cif_active]

        from app.crons import cron_check
        cron_check()

        mock_sched.remove_job.assert_not_called()
        mock_ghost.set.assert_called_once_with(0)

    @patch('app.crons.GHOST_TASKS')
    @patch('app.crons.ORPHAN_TASKS')
    @patch('app.crons.JOBS_ACTIVE')
    @patch('app.crons.scheduler')
    @patch('app.crons.db')
    @patch('app.crons.fetch_apscheduler_job_ids')
    def test_paused_job_untouched(self, mock_fetch, mock_db, mock_sched, mock_active, mock_orphan, mock_ghost):
        """Paused job (status=0) should not be removed."""
        mock_fetch.return_value = {'cron_2'}
        mock_sched.app = self.app

        cif_paused = _FakeCif(id=2, task_name='paused_task', status=0)
        mock_db.session.scalars.return_value.all.return_value = [cif_paused]

        from app.crons import cron_check
        cron_check()

        mock_sched.remove_job.assert_not_called()
        mock_ghost.set.assert_called_once_with(0)


if __name__ == '__main__':
    unittest.main()
