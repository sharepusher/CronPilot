# -*- coding:utf-8 -*-
"""Cron 任务写入与调度注册（Web / API 共用）。"""
import logging
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm.exc import StaleDataError

logger = logging.getLogger(__name__)

from apscheduler.jobstores.base import ConflictingIdError, JobLookupError
from apscheduler.schedulers.base import STATE_STOPPED

from app import db, scheduler
from app.services.cron_edit_apply import EditWriteError, apply_edit, check_version
from app.services.cron_edit_noop import cron_edit_is_noop
from app.services.cron_time import SCHEDULE_FIELDS, build_scheduler_kwargs, normalize_schedule, parse_run_date, utc_now
from app.services.cron_validator import normalize_cron_form, validate_cron_form, validate_retire_reason
from datas.model.cron_infos import CronInfos
from datas.utils.times import utc_now_hms

# 系统自动下线固定文案（LIFECYCLE-2）
_log = logging.getLogger(__name__)

RETIRE_REASON_ONE_SHOT = '一次性任务执行完成（系统）'
RETIRE_REASON_EXECUTOR = '调度执行器异常移除（系统）'
RETIRE_REASON_ORPHAN = 'JobStore 无对应任务，系统对账下线'


def toggle_status(cron_id, target_status=None):
    """切换或设定任务运行状态（0=暂停 / 1=运行）。

    Web 端和 API 端共用此函数，确保调度器操作、审计日志行为一致。

    Args:
        cron_id: 任务主键
        target_status: None 表示 toggle（0↔1），0 或 1 表示指定目标值

    Returns:
        (ok, msg, old_status, new_status)
        ok=False 时 msg 为错误信息；ok=True 且 old==new 时表示状态未变。
    """
    from app.services.cron_status_apply import save_status
    return save_status(cron_id, target_status)



def stamp_last_operator(cif, operator=None):
    """写入最近发布/编辑/下线操作人（列表「发布人」列）。"""
    from app.services.operation_log_service import resolve_operator_from_request

    op = operator if operator is not None else resolve_operator_from_request()
    cif.last_operator_name = (getattr(op, 'operator_name', None) or '')[:120]
    cif.last_operated_at = utc_now_hms()


def register_cron_job(cron_id, normalized, *, paused=False, replace_existing=True):
    from app.crons import cron_do
    from app.services.cron_schedule_display import schedule_configured_from_normalized

    run_date = normalized.get('run_date') or ''
    ds_ms = '1' if run_date else '2'
    if not schedule_configured_from_normalized(normalized, ds_ms):
        raise ValueError('未配置调度策略，无法注册任务')
    cron_datas = dict(build_scheduler_kwargs(normalized), timezone='UTC')
    if paused:
        cron_datas['next_run_time'] = None
    from contextlib import nullcontext

    from app.services.conditional_jobstore import ConditionalJobStore, current_store, generation, replacing

    job_id = 'cron_%s' % cron_id
    plan = normalized.get('schedule_generation')
    replacement = nullcontext()
    if replace_existing and isinstance(current_store(scheduler), ConditionalJobStore):
        previous = scheduler.get_job(job_id)
        if plan is not None:
            with db.engine.connect() as connection:
                current = connection.execute(select(CronInfos.status, CronInfos.schedule_generation)
                                             .where(CronInfos.id == cron_id)).first()
            if current is None or current.status == -1 or current.schedule_generation != plan:
                raise EditWriteError('调度计划已变化，未登记旧计划')
        if previous is not None:
            replacement = replacing(job_id, generation(previous))
        else:
            replace_existing = False
    with replacement:
        job = scheduler.add_job(
            job_id,
            func=cron_do,
            args=[cron_id],
            kwargs={'schedule_generation': plan} if plan else {},
            replace_existing=replace_existing,
            **cron_datas,
        )

    # GAP-1b: Scheduler 注册成功日志（含 trigger 类型和参数）
    _log.info(
        "scheduler registered: cron_%s trigger=%s %s",
        cron_id, cron_datas.get('trigger', '?'),
        {k: v for k, v in cron_datas.items() if k != 'trigger'},
        extra={
            "event": "cron.scheduler_registered",
            "cron_id": cron_id,
            "trigger": cron_datas.get('trigger'),
        },
    )

    return job


def reschedule_orphan_task(cron_id):
    """Re-register an orphan task into APScheduler from its existing CronInfos record.

    Returns (success: bool, message: str).
    """
    from app.crons import _orphan_cache

    cif = db.session.get(CronInfos, cron_id)
    if not cif:
        return False, '任务不存在'
    cron_id = cif.id
    if cif.status == -1:
        return False, '任务已下线，无法重新调度'
    if not cif.schedule_is_utc:
        return False, '任务没有已确认的 UTC 调度定义'
    if scheduler.state == STATE_STOPPED:
        return False, '调度器未启动，无法重新调度'
    job_id = 'cron_%s' % cif.id
    try:
        if scheduler.get_job(job_id):
            return False, '任务已在调度器中，无需重新调度'
    except Exception:
        logger.exception('JobStore read failed for %s', job_id)
        return False, '暂时无法确认调度任务是否缺失'
    normalized = {key: getattr(cif, key) or '' for key in SCHEDULE_FIELDS}
    # 一次性任务可能已经提交给执行器；缺少触发器本身不证明尚未消费。
    if normalized['run_date']:
        try:
            if parse_run_date(normalized['run_date']) <= utc_now():
                return False, '一次性任务已过期，无法重新调度'
        except ValueError:
            return False, '一次性调度时间无效'
        from datas.model.job_log import JobLog
        observed = db.session.scalar(select(JobLog.id).where(
            JobLog.cron_info_id == cif.id,
            JobLog.trigger_source.in_(('schedule', 'one_shot')),
        ).limit(1))
        if observed is not None:
            return False, '一次性任务已有调度执行记录，无法重新调度'
    from app.services.conditional_jobstore import generation, remove_registration, replacing
    from app.services.schedule_lifecycle import locked_task

    plan = uuid4().hex
    status, revision, previous = cif.status, cif.edit_revision, cif.schedule_generation
    db.session.rollback()
    try:
        job = register_cron_job(
            cron_id, dict(normalized, schedule_generation=plan), paused=True, replace_existing=False,
        )
        if getattr(job, 'pending', False) is True:
            scheduler.remove_job(job_id)
            return False, '调度任务仅暂存，尚未持久化'
        with locked_task(cron_id) as (_, current):
            eligible = current is not None and (current.status, current.edit_revision, current.schedule_generation) == (
                status, revision, previous,
            )
            if eligible:
                current.schedule_generation = plan
        if eligible and status == 1:
            observed = scheduler.get_job(job_id)
            if observed is None or generation(observed) != plan:
                return False, '调度登记已变化，请刷新核实'
            with replacing(job_id, plan):
                activated = scheduler.scheduler.resume_job(job_id, jobstore='default')
            eligible = activated is not None
        with locked_task(cron_id) as (_, current):
            eligible = (eligible and current is not None and current.status == status
                        and current.schedule_generation == plan)
        if not eligible:
            try:
                remove_registration(scheduler, job_id, plan)
            except JobLookupError:
                pass
            return False, '任务状态已变化，未重新调度'
    except (ConflictingIdError, JobLookupError):
        return False, '调度登记已变化，请刷新核实'
    except Exception:
        logger.exception('orphan registration uncertain for %s', job_id)
        return False, '调度登记结果待核实，请勿重复提交'
    _orphan_cache['orphan_ids'].discard(cron_id)
    _orphan_cache['orphan_count'] = len(_orphan_cache['orphan_ids'])
    logger.info("orphan task rescheduled: cron_%s", cron_id)
    return True, '已重新注册到调度器'


def apply_normalized_to_model(cif, normalized):
    cif.task_name = normalized['task_name']
    cif.task_keyword = normalized['task_keyword']
    cif.run_date = normalized['run_date']
    cif.day_of_week = normalized['day_of_week']
    cif.day = normalized['day']
    cif.hour = normalized['hour']
    cif.minute = normalized['minute']
    cif.second = normalized['second']
    cif.req_url = normalized['req_url']
    cif.req_method = normalized.get('req_method', 'GET')
    cif.req_body = normalized.get('req_body', '')
    cif.timeout_sec = normalized.get('timeout_sec')
    cif.updated_at = utc_now_hms()
    if 'scope_type' in normalized:
        cif.scope_type = normalized['scope_type'] or 'GLOBAL'


def create_cron(normalized):
    from app.services.operation_log_service import record_operation, snapshot_cron

    normalized = normalize_schedule(normalized)
    now = utc_now_hms()
    plan = uuid4().hex
    cif = CronInfos(
        task_name=normalized['task_name'],
        schedule_generation=plan,
        task_keyword=normalized['task_keyword'],
        run_date=normalized['run_date'],
        day_of_week=normalized['day_of_week'],
        day=normalized['day'],
        hour=normalized['hour'],
        minute=normalized['minute'],
        second=normalized['second'],
        req_url=normalized['req_url'],
        req_method=normalized.get('req_method', 'GET'),
        req_body=normalized.get('req_body', ''),
        timeout_sec=normalized.get('timeout_sec'),
        status=1,
        created_at=now,
        updated_at=now,
        scope_type=normalized.get('scope_type') or 'GLOBAL',
    )
    stamp_last_operator(cif)
    db.session.add(cif)
    db.session.flush()  # 获取 cif.id，用于写入 task_groups
    # OPT-P1-11：任务归属单个业务组（GROUP 时恰好一条 task_groups 记录）
    group_id = normalized.get('group_id')
    if group_id:
        from datas.model.task_group import TaskGroup
        db.session.add(TaskGroup(task_id=cif.id, group_id=int(group_id)))
    # OPT-P1-11：标签 — 同步 task_tags（标签隔离：传递 group_id）
    tag_names = normalized.get('tag_names')
    if tag_names is not None:
        from flask import session as flask_session

        from app.services.tag_service import sync_task_tags
        sync_task_tags(cif.id, tag_names,
                       created_by=flask_session.get('username') or '',
                       group_id=group_id, bump_revision=False)
    db.session.commit()
    try:
        job = register_cron_job(cif.id, dict(normalized, schedule_generation=plan), replace_existing=False)
        if getattr(job, 'pending', False) is True:
            raise EditWriteError('任务已保存，调度登记待核实')
    except Exception:
        logger.exception('task creation registration uncertain task_id=%s', cif.id)
        raise EditWriteError('任务已保存，调度登记待核实，请勿重复提交') from None
    # GAP-1a: 任务创建成功应用日志（operation_log 仅写 DB，此处写日志文件/ELK）
    _log.info(
        "task created: cron_%s (%s)",
        cif.id, cif.task_name,
        extra={"event": "cron.created", "cron_id": cif.id, "task_name": cif.task_name},
    )
    record_operation(
        action='create_cron',
        target_id=cif.id,
        task_name=cif.task_name or '',
        detail=snapshot_cron(cif),
    )
    return cif


def update_cron(cif, normalized, resume_after_save=False):
    # 保留返回模型的旧约定；直接服务调用与 Web/API 共用同一只读防线。
    return update_cron_with_outcome(cif, normalized, resume_after_save)[0]


def update_cron_with_outcome(cif, normalized, resume_after_save=False):
    try:
        return _update_cron_with_outcome(cif, normalized, resume_after_save)
    except StaleDataError:
        db.session.rollback()
        raise EditWriteError('任务已被修改，本次未保存，请重新加载后确认') from None


def _update_cron_with_outcome(cif, normalized, resume_after_save=False):
    if cron_edit_is_noop(cif, normalized, resume_after_save):
        return cif, 'no_change'
    from app.rbac.scope import get_task_group_id, normalize_scope_fields
    from app.services.operation_log_service import (
        build_cron_diff,
        record_operation,
        snapshot_cron,
    )
    from app.services.tag_service import get_task_tag_names, sync_task_tags
    from datas.model.resource_group import ResourceGroup
    from datas.model.task_group import TaskGroup

    before = snapshot_cron(cif)
    scope_requested = 'scope_type' in normalized or normalized.get('group_id') is not None
    tag_names = normalized.get('tag_names')
    scope_changed = False
    if scope_requested or tag_names is not None:
        current_group_id = get_task_group_id(cif.id)
        target_group_id = current_group_id
        if scope_requested:
            error, target_scope, target_group_id = normalize_scope_fields(
                normalized.get('scope_type', cif.scope_type), normalized.get('group_id')
            )
            if error:
                raise EditWriteError(error)
            scope_changed = (target_scope, target_group_id) != (cif.scope_type, current_group_id)
            if scope_changed and target_group_id is not None and db.session.get(ResourceGroup, target_group_id) is None:
                raise EditWriteError('业务组不存在')
            normalized = dict(normalized, scope_type=target_scope)
        if scope_changed and tag_names is None:
            tag_names = get_task_tag_names(cif.id)
        if scope_changed:
            before['group_id'] = current_group_id

    was_paused = cif.status == 0
    schedule_changed = any((getattr(cif, field) or '') != normalized.get(field, '')
                           for field in SCHEDULE_FIELDS)
    if schedule_changed:
        normalized = normalize_schedule(normalized)
    needs_scheduler = schedule_changed or (resume_after_save and was_paused) or cif.status not in (0, 1)
    task_id = cif.id
    try:
        if schedule_changed:
            cif.schedule_is_utc = True
        if needs_scheduler:
            cif.schedule_generation = uuid4().hex
            normalized = dict(normalized, schedule_generation=cif.schedule_generation)
        apply_normalized_to_model(cif, normalized)
        if resume_after_save and was_paused:
            cif.status = 1
        stamp_last_operator(cif)
        # Compare the persisted edit revision before mutating group or tag links.
        cif.edit_revision += 1
        db.session.add(cif)
        db.session.flush()
        if scope_changed:
            db.session.execute(
                TaskGroup.__table__.delete().where(TaskGroup.task_id == cif.id)
            )
            if target_group_id is not None:
                db.session.add(TaskGroup(task_id=cif.id, group_id=target_group_id))
        if tag_names is not None:
            from flask import has_request_context
            from flask import session as flask_session

            username = flask_session.get('username', '') if has_request_context() else ''
            sync_task_tags(cif.id, tag_names,
                           created_by=username or '',
                           group_id=target_group_id, bump_revision=False)
        revision, status = cif.edit_revision, cif.status
        after = snapshot_cron(cif)
        if scope_changed:
            db.session.flush()
            after['group_id'] = get_task_group_id(task_id)
            expected_tags = {name.strip().lower() for name in tag_names if name.strip()}
            saved_tags = {name.strip().lower() for name in get_task_tag_names(task_id)}
            if saved_tags != expected_tags:
                raise EditWriteError('任务标签同步失败，本次未保存')
    except StaleDataError:
        raise
    except EditWriteError:
        db.session.rollback()
        raise
    except SQLAlchemyError as error:
        logger.error('edit write failed task_id=%s type=%s', task_id, type(error).__name__)
        db.session.rollback()
        raise EditWriteError('任务保存失败，请稍后重试') from None
    try:
        db.session.commit()
    except Exception:
        logger.exception('edit commit uncertain task_id=%s', task_id)
        db.session.rollback()
        raise EditWriteError('保存结果待核实，请勿重复提交') from None
    if needs_scheduler:
        apply_edit(task_id, revision, dict(normalized, status=status))
    record_operation(
        action='update_cron',
        target_id=cif.id,
        task_name=cif.task_name or '',
        detail=build_cron_diff(before, after),
    )
    return cif, 'changed'


def apply_retire(cif, reason, operator=None, *, session=None):
    """将任务标为下线并写原因/时间；调用方负责 remove_job 与 commit。"""
    cif.status = -1
    cif.retire_reason = reason
    cif.retired_at = utc_now_hms()
    stamp_last_operator(cif, operator=operator)
    (session if session is not None else db.session).add(cif)


def _record_retire(cif):
    from app.services.operation_log_service import record_operation, snapshot_cron

    record_operation(
        action='retire_cron',
        target_id=cif.id,
        task_name=cif.task_name or '',
        detail={
            'reason': cif.retire_reason or '',
            'retired_at': cif.retired_at or '',
            'snapshot': snapshot_cron(cif),
        },
    )


def retire_cron_by_id(cron_id, reason):
    """
    Web 下线。返回 (error_msg, cif)；error_msg 为 None 表示成功。
    """
    err, reason = validate_retire_reason(reason)
    if err:
        return err, None
    cif = db.session.get(CronInfos, cron_id)
    if not cif:
        return '项目不存在', None
    return _retire(cif.id, reason)


def retire_cron_by_task_name(task_name, reason):
    err, reason = validate_retire_reason(reason)
    if err:
        return err, None
    task_id = db.session.scalar(select(CronInfos.id).where(CronInfos.task_name == task_name))
    if task_id is None:
        return '任务不存在', None
    return _retire(task_id, reason)


def _retire(task_id, reason):
    from app.services.conditional_jobstore import remove_registration
    from app.services.schedule_lifecycle import locked_task

    db.session.rollback()
    try:
        with locked_task(task_id) as (session, task):
            if task is None:
                return '任务不存在', None
            changed = task.status != -1
            if changed:
                apply_retire(task, reason, session=session)
            plan = task.schedule_generation
    except Exception:
        logger.exception('manual retirement uncertain task_id=%s', task_id)
        persisted = db.session.get(CronInfos, task_id)
        if persisted is None or persisted.status != -1:
            return '任务下线结果待核实，请刷新后确认', None
        changed = False
        plan = persisted.schedule_generation
    try:
        remove_registration(scheduler, f'cron_{task_id}', plan)
    except JobLookupError:
        pass
    except Exception:
        logger.exception('retired schedule cleanup pending task_id=%s', task_id)
    task = db.session.get(CronInfos, task_id)
    if changed and task is not None:
        _record_retire(task)
    return None, task


def upsert_cron_by_task_name(datas, is_dev, cron_config):
    """
    API /cron 添加或更新：按 task_name 查找。
    返回 (error_msg, cif)；error_msg 为 None 表示成功。
    """
    err, normalized, _field = normalize_cron_form(datas, is_dev, mode='add', api_mode=True)
    if err:
        return err, None

    # B-15: validate_cron_form strips scope fields; merge them back
    # from the raw datas dict (populated by _apply_api_scope).
    if 'scope_type' in datas:
        normalized['scope_type'] = datas.get('scope_type') or 'GLOBAL'
        normalized['group_id'] = datas.get('group_id') or None

    task_name = normalized['task_name']
    cif = db.session.scalars(
        select(CronInfos).where(CronInfos.task_name == task_name)
    ).first()
    if cif and cif.status == -1:
        return '任务已下线，不能更新；请使用新的任务名称新建', None
    try:
        if cif and cron_edit_is_noop(cif, normalized):
            return None, cif
    except ValueError as exc:
        return str(exc), None
    err, validated, _field = validate_cron_form(
        datas, is_dev, cron_config, mode='add', api_mode=True
    )
    if err:
        return err, None
    normalized.update({key: validated[key] for key in SCHEDULE_FIELDS})
    try:
        if not cif:
            cif = create_cron(normalized)
        else:
            update_cron(cif, normalized)
    except EditWriteError as exc:
        return str(exc), None
    return None, cif


def add_cron_web(datas, is_dev, cron_config):
    err, normalized, field = validate_cron_form(datas, is_dev, cron_config, mode='add')
    if err:
        return err, field
    if 'scope_type' in datas:
        normalized['scope_type'] = datas.get('scope_type') or 'GLOBAL'
        normalized['group_id'] = datas.get('group_id') or None
    # OPT-P1-11：标签
    if 'tag_names' in datas:
        normalized['tag_names'] = datas['tag_names']
    exists = db.session.scalars(
        select(CronInfos).where(CronInfos.task_name == normalized['task_name'])
    ).first()
    if exists:
        return '任务名称「%s」已被占用，请更换名称' % normalized['task_name'], 'task_name'
    try:
        create_cron(normalized)
    except EditWriteError as exc:
        return str(exc), None
    return None, None


def edit_cron_web(datas, is_dev, cron_config, cron_id, *, return_outcome=False):
    result = _edit_cron_web_result(datas, is_dev, cron_config, cron_id)
    return result if return_outcome else result[:2]


def _edit_cron_web_result(datas, is_dev, cron_config, cron_id):
    err, normalized, field = normalize_cron_form(datas, is_dev, mode='edit')
    if err:
        return err, field, None
    if 'scope_type' in datas:
        normalized['scope_type'] = datas.get('scope_type') or 'GLOBAL'
        normalized['group_id'] = datas.get('group_id') or None
    # OPT-P1-11：标签
    if 'tag_names' in datas:
        normalized['tag_names'] = datas['tag_names']
    dup = db.session.scalars(
        select(CronInfos).where(
            CronInfos.task_name == normalized['task_name'],
            CronInfos.id != cron_id,
        )
    ).first()
    if dup:
        return '任务名称「%s」已被占用，请更换名称' % normalized['task_name'], 'task_name', None
    cif = db.session.get(CronInfos, cron_id)
    if not cif:
        return '任务不存在', None, None
    if cif.status == -1:
        return '任务已下线，不能编辑；请新建任务', None, None
    resume = (datas.get('resume_after_save') or '').strip() in ('1', 'on', 'true', 'True')
    try:
        if cron_edit_is_noop(cif, normalized, resume):
            return None, None, 'no_change'
    except ValueError as exc:
        return str(exc), None, None
    err, validated, field = validate_cron_form(
        datas, is_dev, cron_config, mode='edit', cron_id=cron_id
    )
    if err:
        return err, field, None
    normalized.update({key: validated[key] for key in SCHEDULE_FIELDS})
    try:
        _task, outcome = update_cron_with_outcome(cif, normalized, resume)
    except EditWriteError as exc:
        return str(exc), None, None
    return None, None, outcome

