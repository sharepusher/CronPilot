"""L2 persistent-DB integration tests for cron CRUD lifecycle.

Tests run against a temporary SQLite file (not :memory:) so they
exercise committed state across independently reopened connections.
In-memory SQLite can also exercise ID allocation, constraints and ALTER logic.
"""
import unittest
from unittest.mock import patch

from sqlalchemy import select

from app import db
from tests.integration_base import PersistentDBTestCase


_MOCK_OPERATOR = type('Op', (), {
    'operator_name': 'tester',
    'operator_type': 'user',
    'operator_id': '0',
    'roles': [],
    'group_ids': [],
    'permissions': [],
})()


def _base_normalized(**overrides):
    """Return a minimal valid ``normalized`` dict for create_cron."""
    data = {
        'task_name': 'test_task',
        'task_keyword': 'kw',
        'run_date': '',
        'day_of_week': '*',
        'day': '*',
        'hour': '*',
        'minute': '*/5',
        'second': '0',
        'req_url': 'http://example.com/cb',
        'req_method': 'GET',
        'req_body': '',
    }
    data.update(overrides)
    return data


class TestCreateGroupTask(PersistentDBTestCase):
    """Scenario 1: create a GROUP-scoped task → verify scope_type + task_groups row."""

    @classmethod
    def _seed_data(cls):
        from datas.model.resource_group import ResourceGroup
        rg = ResourceGroup(name='group-alpha')
        db.session.add(rg)
        db.session.commit()
        cls.group_id = rg.id

    @patch('app.services.cron_service.scheduler')
    @patch('app.services.operation_log_service.resolve_operator_from_request',
           return_value=_MOCK_OPERATOR)
    def test_group_task_persisted(self, _op, _sched):
        from app.services.cron_service import create_cron
        from datas.model.cron_infos import CronInfos
        from datas.model.task_group import TaskGroup

        with self.app.app_context():
            norm = _base_normalized(
                task_name='group_task_1',
                scope_type='GROUP',
                group_id=str(self.group_id),
            )
            cif = create_cron(norm)

            self.assertEqual(cif.scope_type, 'GROUP')

            tg = db.session.scalars(
                select(TaskGroup).where(TaskGroup.task_id == cif.id)
            ).first()
            self.assertIsNotNone(tg, 'task_groups row must exist for GROUP task')
            self.assertEqual(tg.group_id, self.group_id)


class TestCreateGlobalTask(PersistentDBTestCase):
    """Scenario 2: create a GLOBAL task → no task_groups row."""

    @patch('app.services.cron_service.scheduler')
    @patch('app.services.operation_log_service.resolve_operator_from_request',
           return_value=_MOCK_OPERATOR)
    def test_global_task_no_task_groups(self, _op, _sched):
        from app.services.cron_service import create_cron
        from datas.model.task_group import TaskGroup

        with self.app.app_context():
            norm = _base_normalized(task_name='global_task_1', scope_type='GLOBAL')
            cif = create_cron(norm)

            self.assertEqual(cif.scope_type, 'GLOBAL')

            count = db.session.scalar(
                select(db.func.count()).select_from(TaskGroup)
                .where(TaskGroup.task_id == cif.id)
            )
            self.assertEqual(count, 0, 'GLOBAL task must have no task_groups row')


class TestUpdateGroupAffiliation(PersistentDBTestCase):
    """Scenario 3: update task group → old task_groups deleted, new row written."""

    @classmethod
    def _seed_data(cls):
        from datas.model.resource_group import ResourceGroup
        g1 = ResourceGroup(name='group-one')
        g2 = ResourceGroup(name='group-two')
        db.session.add_all([g1, g2])
        db.session.commit()
        cls.g1_id = g1.id
        cls.g2_id = g2.id

    @patch('app.services.cron_service.scheduler')
    @patch('app.services.operation_log_service.resolve_operator_from_request',
           return_value=_MOCK_OPERATOR)
    def test_group_switch(self, _op, _sched):
        from app.services.cron_service import create_cron, update_cron
        from datas.model.task_group import TaskGroup

        with self.app.app_context():
            norm = _base_normalized(
                task_name='switch_task',
                scope_type='GROUP',
                group_id=str(self.g1_id),
            )
            cif = create_cron(norm)

            tg = db.session.scalars(
                select(TaskGroup).where(TaskGroup.task_id == cif.id)
            ).first()
            self.assertEqual(tg.group_id, self.g1_id)

            update_norm = _base_normalized(
                task_name='switch_task',
                scope_type='GROUP',
                group_id=str(self.g2_id),
            )
            update_cron(cif, update_norm)

            tgs = db.session.scalars(
                select(TaskGroup).where(TaskGroup.task_id == cif.id)
            ).all()
            self.assertEqual(len(tgs), 1, 'must have exactly 1 task_groups row after update')
            self.assertEqual(tgs[0].group_id, self.g2_id)


class TestRetireAndRecreateIdentity(PersistentDBTestCase):
    """The supported retire/create lifecycle preserves old identity and relationships.

    A raw model deletion is not a product lifecycle operation. The historical
    direct-delete conflict demonstration remains in the original audit evidence.
    """

    @classmethod
    def _seed_data(cls):
        from datas.model.resource_group import ResourceGroup
        group = ResourceGroup(name='group-lifecycle')
        db.session.add(group)
        db.session.commit()
        cls.group_id = group.id

    @patch('app.services.cron_service.scheduler')
    @patch('app.services.operation_log_service.resolve_operator_from_request',
           return_value=_MOCK_OPERATOR)
    def test_retire_then_create_keeps_distinct_persistent_identities(self, _op, _sched):
        from sqlalchemy import create_engine, text

        from app.services.cron_service import create_cron, retire_cron_by_id
        from datas.model.cron_infos import CronInfos
        from datas.model.task_group import TaskGroup

        with self.app.app_context():
            original = create_cron(_base_normalized(
                task_name='lifecycle-old', scope_type='GROUP', group_id=str(self.group_id),
            ))
            old_id = original.id
            error, retired = retire_cron_by_id(old_id, 'lifecycle verification')
            self.assertIsNone(error)
            self.assertEqual(retired.id, old_id)
            self.assertEqual(retired.status, -1)
            created = create_cron(_base_normalized(
                task_name='lifecycle-new', scope_type='GROUP', group_id=str(self.group_id),
            ))
            new_id = created.id
            self.assertNotEqual(new_id, old_id)
            self.assertEqual(db.session.get(CronInfos, old_id).status, -1)
            relationships = list(db.session.execute(
                select(TaskGroup.task_id, TaskGroup.group_id).order_by(TaskGroup.task_id),
            ))
            self.assertEqual(relationships, [(old_id, self.group_id), (new_id, self.group_id)])
            url = db.engine.url
            db.session.remove()

        # A separately opened engine proves the file/reopen contract this layer claims.
        engine = create_engine(url)
        try:
            with engine.connect() as connection:
                self.assertEqual(connection.execute(text(
                    'SELECT id, status FROM cron_infos ORDER BY id'
                )).all(), [(old_id, -1), (new_id, 1)])
                self.assertEqual(connection.execute(text(
                    'SELECT task_id, group_id FROM task_groups ORDER BY task_id'
                )).all(), relationships)
        finally:
            engine.dispose()


class TestRetirePersistence(PersistentDBTestCase):
    """Scenario 5: retire task → status=-1 + retire_reason persisted."""

    @classmethod
    def _seed_data(cls):
        from datas.model.resource_group import ResourceGroup
        rg = ResourceGroup(name='group-retire')
        db.session.add(rg)
        db.session.commit()
        cls.group_id = rg.id

    @patch('app.services.cron_service.scheduler')
    @patch('app.services.operation_log_service.resolve_operator_from_request',
           return_value=_MOCK_OPERATOR)
    def test_retire_persists(self, _op, _sched):
        from app.services.cron_service import create_cron, retire_cron_by_id
        from datas.model.cron_infos import CronInfos

        with self.app.app_context():
            norm = _base_normalized(
                task_name='retire_me',
                scope_type='GROUP',
                group_id=str(self.group_id),
            )
            cif = create_cron(norm)
            cif_id = cif.id

            err, result = retire_cron_by_id(cif_id, '不再需要')
            self.assertIsNone(err, f'retire should succeed but got: {err}')

            reloaded = db.session.get(CronInfos, cif_id)
            self.assertEqual(reloaded.status, -1)
            self.assertEqual(reloaded.retire_reason, '不再需要')
            self.assertIsNotNone(reloaded.retired_at)


if __name__ == '__main__':
    unittest.main()
