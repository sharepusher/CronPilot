"""Base class for persistent-DB integration tests (L2 layer).

Uses a temporary SQLite file per test class, deleted on teardown.
Compared to in-memory:
  - Tests real ID allocation / reuse behavior
  - Tests cross-table constraint persistence
  - Tests ensure_business_tables ALTER logic
Compared to connecting to dev DB:
  - Fully isolated — datas/job_log.sqlite is never touched
"""
import unittest

import flask

from app import db
from scripts.backend_test_resources import OwnedSQLiteDirectory, require_owned_sqlite


class PersistentDBTestCase(unittest.TestCase):
    """Integration test base that creates a temporary SQLite file.

    Subclasses override ``_seed_data()`` to insert fixture rows.
    The scheduler is NOT started; tests that call ``create_cron`` /
    ``update_cron`` should patch ``app.services.cron_service.scheduler``.
    """

    @classmethod
    def setUpClass(cls):
        cls.app = None
        cls._db_owner = None
        cls.addClassCleanup(cls._cleanup_persistent_resources)
        cls._db_owner = OwnedSQLiteDirectory()
        cls._db_path = str(cls._db_owner.path('business.sqlite'))
        database_url = require_owned_sqlite(cls._db_owner.url('business.sqlite'), cls._db_owner)
        app = flask.Flask(__name__)
        cls.app = app
        app.config['SQLALCHEMY_DATABASE_URI'] = database_url
        app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
        app.config['SECRET_KEY'] = 'integration-test'
        app.config['TESTING'] = True
        app.config['WTF_CSRF_ENABLED'] = False
        db.init_app(app)
        with app.app_context():
            from datas.model.cron_infos import CronInfos  # noqa: F401
            from datas.model.job_log import JobLog  # noqa: F401
            from datas.model.operation_log import OperationLog  # noqa: F401
            from datas.model.resource_group import ResourceGroup  # noqa: F401
            from datas.model.task_group import TaskGroup  # noqa: F401
            db.create_all()
            cls._seed_data()

    @classmethod
    def _cleanup_persistent_resources(cls):
        # Registered before allocation; unittest also invokes it on setup failure.
        try:
            if cls.app is not None and 'sqlalchemy' in cls.app.extensions:
                with cls.app.app_context():
                    try:
                        db.session.remove()
                    finally:
                        db.engine.dispose()
        finally:
            if cls._db_owner is not None:
                cls._db_owner.close()

    @classmethod
    def _seed_data(cls):
        """Override in subclass to insert test fixtures."""
        pass
