"""Business-db decisions for retiring tasks and admitting an individual HTTP trigger."""
import logging
from contextlib import contextmanager

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import db
from datas.model.cron_infos import CronInfos

logger = logging.getLogger(__name__)


class ExecutionDenied(RuntimeError):
    """The current attempt has no permission to send."""


@contextmanager
def locked_task(task_id):
    """Read current state independently of any route or worker's earlier reads."""
    with db.engine.connect() as connection:
        if connection.dialect.name == 'sqlite':
            connection.exec_driver_sql('BEGIN IMMEDIATE')
        with Session(bind=connection, expire_on_commit=False,
                     join_transaction_mode='control_fully') as session:
            try:
                task = session.scalar(
                    select(CronInfos).where(CronInfos.id == task_id).with_for_update()
                )
                yield session, task
                session.commit()
            except BaseException:
                session.rollback()
                raise


def acquire_execution_permission(task_id, trigger_source, generation):
    """The transaction's completion is the boundary with a concurrent retire."""
    try:
        with locked_task(task_id) as (_, task):
            if task is None or task.status != 1:
                raise ExecutionDenied('任务已下线或暂停，未发送触发请求')
            if trigger_source != 'manual' and task.schedule_generation != generation:
                raise ExecutionDenied('调度计划已失效，未发送触发请求')
            if trigger_source == 'one_shot':
                claim = generation or ''
                if task.one_shot_claim == claim:
                    raise ExecutionDenied('一次性计划已有执行许可，未重复发送')
                task.one_shot_claim = claim
    except ExecutionDenied:
        raise
    except Exception:
        logger.exception('execution admission unavailable task_id=%s', task_id)
        raise ExecutionDenied('执行许可待核实，未发送触发请求') from None


def finish_schedule(task_id, generation, reason, *, trace_id, unexecuted=False):
    """Preserve manual retirement and a replacement plan's state."""
    from app.services.cron_service import apply_retire
    from datas.model.job_log import JobLog

    try:
        with locked_task(task_id) as (session, task):
            if task and task.status != -1 and task.schedule_generation == generation:
                if unexecuted and task.run_date and task.one_shot_claim == (generation or ''):
                    return
                outcome = session.scalar(select(JobLog.status).where(JobLog.trace_id == trace_id))
                if outcome in ('success', 'fail', 'timeout', 'error'):
                    apply_retire(task, reason, session=session)
    except Exception:
        logger.exception('schedule completion write failed task_id=%s', task_id)


def record_unexecuted_schedule(job, reason):
    """Write an actual skip/failure before ending the registered schedule."""
    from app import scheduler
    from app.crons import _save_job_log
    from app.services.conditional_jobstore import generation
    from datas.utils.times import utc_now_hms

    if not job.id.startswith('cron_') or not job.args or not isinstance(job.args[0], int):
        return
    task_id = job.args[0]
    try:
        with scheduler.app.app_context():
            record = _save_job_log(task_id, reason, utc_now_hms(), 0, status='error',
                                   fail_reason='scheduler', trigger_source='schedule')
            finish_schedule(task_id, generation(job), reason, trace_id=record.trace_id, unexecuted=True)
    except Exception:
        logger.exception('unexecuted schedule outcome write failed task_id=%s', task_id)
