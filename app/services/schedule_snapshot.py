"""Read registered schedule state without APScheduler's repair-on-read path."""
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

from apscheduler.jobstores.memory import MemoryJobStore
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.schedulers.base import STATE_STOPPED
from flask import current_app, has_app_context
from sqlalchemy.exc import SQLAlchemyError


@lru_cache(maxsize=4096)
def _decode_schedule(store, job_state):
    # The persisted bytes include the trigger and next run time. A changed job
    # has a new cache key, and every read still selects only visible task IDs.
    job = store._reconstitute_job(job_state)
    return SimpleNamespace(trigger=job.trigger, next_run_time=job.next_run_time)


def read_registered_jobs(task_ids):
    from app import scheduler

    job_ids = {f'cron_{task_id}' for task_id in task_ids}
    if not job_ids:
        return {}
    if not has_app_context() or scheduler.app is not current_app._get_current_object():
        return {}
    engine_scheduler = scheduler.scheduler
    stopped = engine_scheduler.state == STATE_STOPPED
    jobs = ({job.id: job for job in engine_scheduler.get_jobs() if job.id in job_ids}
            if stopped else {})
    with engine_scheduler._jobstores_lock:
        stores = tuple(engine_scheduler._jobstores.values())
    for store in stores:
        if isinstance(store, MemoryJobStore):
            jobs.update((job.id, job) for job in store.get_all_jobs() if job.id in job_ids)
        elif isinstance(store, SQLAlchemyJobStore):
            if stopped and store.engine.url.get_backend_name() == 'sqlite':
                database = store.engine.url.database
                if database in (None, '', ':memory:'):
                    continue
                if not store.engine.url.normalized_query.get('uri'):
                    if not Path(database).is_file():
                        continue
            table = store.jobs_t
            job_keys = sorted(job_ids)
            try:
                with store.engine.connect() as connection:
                    for start in range(0, len(job_keys), 900):
                        chunk = job_keys[start:start + 900]
                        for row in connection.execute(table.select().with_only_columns(
                                table.c.id, table.c.job_state).where(table.c.id.in_(chunk))):
                            try:
                                jobs[row.id] = _decode_schedule(store, bytes(row.job_state))
                            except Exception:
                                engine_scheduler._logger.warning('Dashboard could not read job %s', row.id)
            except SQLAlchemyError:
                engine_scheduler._logger.warning('Dashboard could not read schedule snapshot', exc_info=True)
    return jobs
