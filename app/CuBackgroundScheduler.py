#!/usr/bin/python3
# -*- coding:utf-8 -*-
import os
from datetime import datetime, timedelta
from threading import TIMEOUT_MAX

import portalocker
import six
from apscheduler.events import EVENT_JOB_MAX_INSTANCES, EVENT_JOB_SUBMITTED, JobSubmissionEvent
from apscheduler.executors.base import MaxInstancesReachedError
from apscheduler.jobstores.base import JobLookupError
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.schedulers.base import STATE_PAUSED
from apscheduler.util import timedelta_seconds
from sqlalchemy.orm.exc import StaleDataError

from app.services.conditional_jobstore import generation, replacing


class CuBackgroundScheduler(BackgroundScheduler):

    def update_cron_info(self, cron_id, reason=''):
        """一次性任务结束 / 执行器异常移除时，将业务库 cron_infos 标为下线。"""
        try:
            cron_pk = int(str(cron_id).split('_')[-1])
        except (TypeError, ValueError):
            return
        try:
            from app import db, scheduler
            from app.services.cron_service import RETIRE_REASON_ONE_SHOT, apply_retire
            from datas.model.cron_infos import CronInfos

            reason = reason or RETIRE_REASON_ONE_SHOT
            with scheduler.app.app_context():
                original_revision = None
                try:
                    cif = db.session.get(CronInfos, cron_pk)
                    if cif and cif.status != -1:
                        original_revision = cif.edit_revision
                        apply_retire(cif, reason)
                        db.session.commit()
                except StaleDataError:
                    db.session.rollback()
                    self._logger.warning('concurrent task update, not retiring cron_pk=%s', cron_pk)
                    return
                except Exception:
                    db.session.rollback()
                    try:
                        cif = db.session.get(CronInfos, cron_pk)
                        if (cif and original_revision is not None
                                and cif.edit_revision == original_revision and cif.status != -1):
                            cif.status = -1
                            db.session.commit()
                    except Exception:
                        self._logger.warning('update_cron_info fallback failed for cron_pk=%s', cron_pk, exc_info=True)
                        db.session.rollback()
        except Exception:
            self._logger.warning('update_cron_info abandoned for cron_pk=%s', cron_pk, exc_info=True)

    def _process_jobs(self):
        """
        Iterates through jobs in every jobstore, starts jobs that are due and figures out how long
        to wait for the next round.

        If the ``get_due_jobs()`` call raises an exception, a new wakeup is scheduled in at least
        ``jobstore_retry_interval`` seconds.

        """
        _lock_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scheduler.lock")
        f = open(_lock_path, "wb")
        wait_seconds = None
        try:
            portalocker.lock(f, portalocker.LOCK_EX | portalocker.LOCK_NB)
        except Exception:
            f.close()
        else:
            if self.state == STATE_PAUSED:
                portalocker.unlock(f)
                f.close()
                self._logger.debug('Scheduler is paused -- not processing jobs')
                return None

            self._logger.debug('Looking for jobs to run and os.pid is {%s}' % os.getpid())
            now = datetime.now(self.timezone)
            next_wakeup_time = None
            events = []
            unexecuted = []

            with self._jobstores_lock:
                for jobstore_alias, jobstore in six.iteritems(self._jobstores):
                    try:
                        due_jobs = jobstore.get_due_jobs(now)
                        self._logger.info("due_jobs:%s     os.pid: %s\n" % (len(due_jobs), os.getpid()))
                    except Exception as e:
                        # Schedule a wakeup at least in jobstore_retry_interval seconds
                        self._logger.warning('Error getting due jobs from job store %r: %s',
                                             jobstore_alias, e)
                        retry_wakeup_time = now + timedelta(seconds=self.jobstore_retry_interval)
                        if not next_wakeup_time or next_wakeup_time > retry_wakeup_time:
                            next_wakeup_time = retry_wakeup_time

                        continue

                    for job in due_jobs:
                        # Look up the job's executor
                        try:
                            executor = self._lookup_executor(job.executor)
                        except BaseException:
                            self._logger.error(
                                'Executor lookup ("%s") failed for job "%s" -- removing it from the '
                                'job store', job.executor, job)
                            from app.services.cron_service import RETIRE_REASON_EXECUTOR
                            unexecuted.append((job, RETIRE_REASON_EXECUTOR))
                            try:
                                with replacing(job.id, generation(job)):
                                    self.remove_job(job.id, jobstore_alias)
                            except JobLookupError:
                                self._logger.info('Schedule registration changed before cleanup: %s', job.id)
                            except Exception:
                                self._logger.exception('Schedule cleanup failed: %s', job.id)
                            continue

                        run_times = job._get_run_times(now)
                        run_times = run_times[-1:] if run_times and job.coalesce else run_times
                        if run_times:
                            submission_failed = False
                            try:
                                executor.submit_job(job, run_times)
                            except MaxInstancesReachedError:
                                submission_failed = True
                                from app.metrics import EXECUTION_SUPPRESSED
                                EXECUTION_SUPPRESSED.labels(reason='max_instances').inc()
                                self._logger.warning(
                                    'Execution of job "%s" skipped: maximum number of running '
                                    'instances reached (%d)', job, job.max_instances)
                                event = JobSubmissionEvent(EVENT_JOB_MAX_INSTANCES, job.id,
                                                           jobstore_alias, run_times)
                                events.append(event)
                            except BaseException:
                                submission_failed = True
                                self._logger.exception('Error submitting job "%s" to executor "%s"',
                                                       job, job.executor)
                            else:
                                event = JobSubmissionEvent(EVENT_JOB_SUBMITTED, job.id, jobstore_alias,
                                                           run_times)
                                events.append(event)

                            # Update the job if it has a next execution time.
                            # Otherwise remove it from the job store.
                            job_next_run = job.trigger.get_next_fire_time(run_times[-1], now)
                            try:
                                if job_next_run:
                                    job._modify(next_run_time=job_next_run)
                                    jobstore.update_job(job)
                                else:
                                    if submission_failed:
                                        from app.services.cron_service import RETIRE_REASON_EXECUTOR

                                        unexecuted.append((job, RETIRE_REASON_EXECUTOR))
                                    with replacing(job.id, generation(job)):
                                        self.remove_job(job.id, jobstore_alias)
                            except JobLookupError:
                                self._logger.info('Schedule registration changed before write: %s', job.id)
                            except Exception:
                                self._logger.exception('Schedule advancement or removal failed: %s', job.id)

                    # Set a new next wakeup time if there isn't one yet or
                    # the jobstore has an even earlier one
                    jobstore_next_run_time = jobstore.get_next_run_time()
                    if jobstore_next_run_time and (next_wakeup_time is None or
                                                   jobstore_next_run_time < next_wakeup_time):
                        next_wakeup_time = jobstore_next_run_time.astimezone(self.timezone)

            from app.services.schedule_lifecycle import record_unexecuted_schedule

            for unexecuted_job, reason in unexecuted:
                record_unexecuted_schedule(unexecuted_job, reason)
            # Dispatch collected events
            for event in events:
                self._dispatch_event(event)

            # Determine the delay until this method should be called again
            if self.state == STATE_PAUSED:
                self._logger.debug('Scheduler is paused; waiting until resume() is called')
            elif next_wakeup_time is None:
                self._logger.debug('No jobs; waiting until a job is added')
            else:
                wait_seconds = min(max(timedelta_seconds(next_wakeup_time - now), 0), TIMEOUT_MAX)
                self._logger.debug('Next wakeup is due at %s (in %f seconds)', next_wakeup_time,
                                   wait_seconds)

            portalocker.unlock(f)
            f.close()

        return wait_seconds
