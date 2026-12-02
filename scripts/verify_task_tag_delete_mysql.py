"""Isolated MySQL bulk tag deletion and lock-wait verification."""
import sys
import time
from pathlib import Path

from flask import Flask
from sqlalchemy import select, text
from sqlalchemy.exc import OperationalError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import db
from app.services.tag_service import delete_tag
from datas.model.cron_infos import CronInfos
from datas.model.tag import Tag
from datas.model.task_tag import TaskTag
from scripts.backend_test_resources import require_owned_mysql


def verify(database_url, resource=None):
    url = require_owned_mysql(database_url, resource)
    result = {}
    app = Flask(__name__)
    app.config.update(SQLALCHEMY_DATABASE_URI=url, SQLALCHEMY_TRACK_MODIFICATIONS=False)
    db.init_app(app)
    with app.app_context():
        try:
            db.metadata.create_all(db.engine, tables=[CronInfos.__table__, Tag.__table__, TaskTag.__table__])
            tasks = [CronInfos(task_name='verify-%04d' % i, task_keyword='verify', status=0,
                               scope_type='GLOBAL', created_at=1, updated_at=1,
                               last_operator_name='', last_operated_at=0) for i in range(1000)]
            tag = Tag(name='verify', group_id=None)
            db.session.add_all(tasks + [tag])
            db.session.flush()
            task_ids = [task.id for task in tasks]
            tag_id = tag.id
            db.session.execute(TaskTag.__table__.insert(), [{'task_id': i, 'tag_id': tag_id} for i in task_ids])
            db.session.commit()
            with db.engine.connect() as connection:
                plan = connection.execute(text('EXPLAIN SELECT task_id FROM task_tags WHERE tag_id=:tag'),
                                          {'tag': tag_id}).mappings().all()
                result['plan'] = [dict(row) for row in plan]
            with db.engine.connect() as locker:
                locker.execute(text('SELECT id FROM cron_infos WHERE id=:id FOR UPDATE'), {'id': task_ids[0]})
                db.session.execute(text('SET SESSION innodb_lock_wait_timeout=1'))
                start = time.perf_counter()
                try:
                    delete_tag(tag_id, force=True)
                    raise AssertionError('expected a lock timeout')
                except OperationalError as exc:
                    assert exc.orig.args[0] == 1205
                    db.session.rollback()
                result['blocked_ms'] = round((time.perf_counter() - start) * 1000, 2)
                locker.rollback()
            assert db.session.scalar(select(db.func.count()).select_from(TaskTag)) == len(task_ids)
            assert db.session.scalar(select(db.func.count()).select_from(CronInfos).where(
                CronInfos.edit_revision != 0)) == 0
            start = time.perf_counter()
            assert delete_tag(tag_id, force=True)[0]
            result['delete_ms'] = round((time.perf_counter() - start) * 1000, 2)
            assert db.session.scalar(select(db.func.count()).select_from(TaskTag)) == 0
            assert db.session.scalar(select(db.func.count()).select_from(CronInfos).where(
                CronInfos.edit_revision == 1)) == len(task_ids)
            result.update(tasks=len(task_ids), lock_timeout_rollback=True, all_revisions_incremented=True)
        finally:
            db.session.remove()
            db.engine.dispose()
    return result


def main():
    raise SystemExit('Use scripts/verify_backend_contracts.py --backend mysql with owned resources')


if __name__ == '__main__':
    main()
