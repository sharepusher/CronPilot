"""Bind a web schedule form to its input zone and optional server preview."""
from flask import current_app
from itsdangerous import BadData, URLSafeTimedSerializer
from zoneinfo import ZoneInfo

from app.rbac.display_timezone import display_preference
from app.services.cron_time import (
    SCHEDULE_FIELDS,
    _cron_trigger,
    normalize_schedule,
    parse_run_date,
    shift_cron,
    utc_now,
)
from app.services.cron_validator import parse_schedule_form


class ScheduleFormError(ValueError):
    def __init__(self, message, field='cron_div'):
        super().__init__(message)
        self.field = field


def _signed(salt):
    return URLSafeTimedSerializer(current_app.secret_key, salt=salt)


def _raw(values):
    return {key: (values.get(key) or '').strip() for key in ('ds_ms', *SCHEDULE_FIELDS)}


def _scope(values):
    return [(values.get(key) or '') for key in ('scope_type', 'group_id')]


def make_schedule_form(actor_id, task=None):
    zone = display_preference()[1]
    stored = {key: getattr(task, key, '') or '' for key in SCHEDULE_FIELDS}
    presented = dict(stored)
    hint = ''
    if task and stored['run_date']:
        try:
            presented['run_date'] = parse_run_date(stored['run_date']).astimezone(zone).strftime('%Y-%m-%d %H:%M:%S')
        except ValueError:
            hint = '原时点无法显示，请明确设置新时间后改期。'
    elif task and any(stored.values()):
        try:
            point = _cron_trigger(stored).get_next_fire_time(None, utc_now())
            if point is not None:
                offset = int(point.astimezone(zone).utcoffset().total_seconds())
                if offset % 60:
                    raise ValueError('non-minute offset')
                presented = shift_cron(stored, offset // 60)
        except ValueError:
            presented = dict.fromkeys(SCHEDULE_FIELDS, '')
            hint = '原周期规则仍有效。如需改期，请按当前输入时区填写新规则。'
    if str((current_app.config.get('CRON_CONFIG') or {}).get('is_dev', 0)) == '1':
        presented['second'] = ''
    presented['ds_ms'] = '1' if stored['run_date'] else '2'
    context = {
        'user': actor_id, 'task': task.id if task else None,
        'revision': task.edit_revision if task else None, 'zone': zone.key,
        'stored': stored if task else None, 'presented': presented,
    }
    return {
        'token': _signed('cron-schedule-form').dumps(context),
        'zone': zone.key, 'fields': presented, 'hint': hint,
    }


def prepare_schedule(values, actor_id, task, is_dev, *, preview=False):
    context_token = values.get('schedule_context')
    if not context_token:
        raise ScheduleFormError('请重新打开任务表单')
    try:
        context = _signed('cron-schedule-form').loads(context_token, max_age=3600)
    except BadData:
        raise ScheduleFormError('输入时区已失效，请重新打开任务表单') from None
    task_id = task.id if task else None
    if context['user'] != actor_id or context['task'] != task_id:
        raise ScheduleFormError('输入时区与本次任务不匹配，请重新打开任务表单')
    raw = _raw(values)
    if task and raw == context['presented']:
        return context['stored'], None
    preview_token = values.get('schedule_preview')
    if not preview and preview_token:
        try:
            confirmed = _signed('cron-schedule-preview').loads(preview_token, max_age=600)
        except BadData:
            raise ScheduleFormError('时间预览已过期，请重新预览') from None
        if (confirmed['context'] != context_token or confirmed['raw'] != raw
                or confirmed['scope'] != _scope(values)):
            raise ScheduleFormError('调度输入已改变，请重新预览')
        return confirmed['utc'], None
    error, schedule, field = parse_schedule_form(raw, is_dev, mode='edit' if task else 'add')
    if error:
        raise ScheduleFormError(error, field)
    if schedule['run_date'] and ('Z' in schedule['run_date'] or '+' in schedule['run_date'][10:]
                                 or '-' in schedule['run_date'][10:]):
        raise ScheduleFormError('请按表单显示的时区填写当地时间', 'run_date')
    try:
        normalized = normalize_schedule(schedule, ZoneInfo(context['zone']))
    except ValueError as exc:
        raise ScheduleFormError(str(exc), 'run_date' if schedule['run_date'] else 'cron_div') from None
    signature = _signed('cron-schedule-preview').dumps({
        'context': context_token, 'raw': raw, 'scope': _scope(values), 'utc': normalized,
    }) if preview else None
    return normalized, signature


def preview_instant(schedule):
    if schedule['run_date']:
        return parse_run_date(schedule['run_date'])
    return _cron_trigger(schedule).get_next_fire_time(None, utc_now())
