"""评估用 APScheduler 契约探针；仅创建临时 SQLite，不导入项目应用。"""
import json
import tempfile
from datetime import datetime, timezone
from pathlib import Path

import apscheduler
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.schedulers.background import BackgroundScheduler
from sqlalchemy import event


def noop():
    pass


def main():
    stopped = BackgroundScheduler(timezone='UTC')
    pending = stopped.add_job(noop, 'interval', minutes=1, id='pending')
    assert pending.pending
    with tempfile.TemporaryDirectory(prefix='cronpilot-assessment-') as directory:
        store = SQLAlchemyJobStore(url='sqlite:///' + str(Path(directory) / 'jobs.sqlite'))
        scheduler = BackgroundScheduler(jobstores={'default': store}, timezone='UTC')
        scheduler.start(paused=True)
        statements = []

        def capture(conn, cursor, statement, parameters, context, many):
            statements.append(statement.split()[0].upper())

        event.listen(store.engine, 'before_cursor_execute', capture)
        try:
            job = scheduler.add_job(noop, 'interval', minutes=1, id='live',
                                    next_run_time=datetime(2099, 1, 1, tzinfo=timezone.utc))
            assert not job.pending
            statements.clear()
            scheduler.pause_job('live')
            pause_sql = list(statements)
            assert pause_sql == ['SELECT', 'UPDATE']
            scheduler.resume_job('live')
            scheduler.modify_job('live', next_run_time=datetime(2099, 1, 1, tzinfo=timezone.utc))
            before = scheduler.get_job('live').next_run_time
            resumed = scheduler.resume_job('live')
            assert resumed.next_run_time != before
            print(json.dumps({
                'apscheduler': apscheduler.__version__,
                'stopped_add_pending': pending.pending,
                'started_paused_add_persisted': not job.pending,
                'pause_internal_sql': pause_sql,
                'resume_running_recalculates_next_run': resumed.next_run_time != before,
                'storage': 'temporary SQLite only',
            }, sort_keys=True))
        finally:
            scheduler.shutdown(wait=False)


if __name__ == '__main__':
    main()
