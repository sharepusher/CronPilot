"""Protect a stored APScheduler job from writes by earlier registrations."""
import pickle
from contextlib import contextmanager
from contextvars import ContextVar

from apscheduler.jobstores.base import JobLookupError
from apscheduler.jobstores.sqlalchemy import SQLAlchemyJobStore
from apscheduler.util import datetime_to_utc_timestamp
from sqlalchemy import select

_replacement = ContextVar('schedule_job_replacement', default=None)
_ANY = object()


def generation(job):
    return job.kwargs.get('schedule_generation')


@contextmanager
def replacing(job_id, previous_generation):
    token = _replacement.set((job_id, previous_generation))
    try:
        yield
    finally:
        _replacement.reset(token)


class ConditionalJobStore(SQLAlchemyJobStore):
    def _mutate(self, job_id, expected, statement):
        state = self.jobs_t.c.job_state
        with self.engine.begin() as connection:
            current = connection.scalar(select(state).where(self.jobs_t.c.id == job_id))
            if current is None:
                raise JobLookupError(job_id)
            if expected is not _ANY and pickle.loads(current).get('kwargs', {}).get('schedule_generation') != expected:
                raise JobLookupError(job_id)
            result = connection.execute(statement.where(self.jobs_t.c.id == job_id, state == current))
            if result.rowcount != 1:
                raise JobLookupError(job_id)

    def update_job(self, job):
        expected = generation(job)
        replacement = _replacement.get()
        if replacement and replacement[0] == job.id:
            expected = replacement[1]
        self._mutate(job.id, expected, self.jobs_t.update().values(
            next_run_time=datetime_to_utc_timestamp(job.next_run_time),
            job_state=pickle.dumps(job.__getstate__(), self.pickle_protocol),
        ))

    def remove_job(self, job_id):
        replacement = _replacement.get()
        expected = replacement[1] if replacement and replacement[0] == job_id else _ANY
        self._mutate(job_id, expected, self.jobs_t.delete())


def current_store(scheduler):
    return scheduler.scheduler._jobstores.get('default')


def remove_registration(scheduler, job_id, expected):
    store = current_store(scheduler)
    with replacing(job_id, expected):
        if isinstance(store, ConditionalJobStore):
            scheduler.remove_job(job_id)
            return
        with scheduler.scheduler._jobstores_lock:
            job = scheduler.get_job(job_id)
            if job is None or generation(job) != expected:
                raise JobLookupError(job_id)
            scheduler.remove_job(job_id)
