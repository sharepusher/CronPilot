# -*- coding:utf-8 -*-
"""Cron 任务表单校验（Web / API 共用）。"""
import json
from urllib.parse import parse_qsl, urlsplit

from .cron_defaults import DEFAULT_REQUEST_METHOD
from .cron_schedule_display import schedule_configured_from_normalized
from .cron_time import normalize_schedule, parse_run_date, utc_now
from .url_security import validate_trigger_url

_WEEK_NAMES = frozenset(['mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'])
_TRIGGER_RESERVED_KEYS = frozenset(('cronpilot_trace_id', 'cronpilot_sign'))


def validate_trigger_parameters(req_url, req_method, req_body):
    """Pure input check, also used for the transaction's merged request candidate."""
    try:
        keys = {key for key, _value in parse_qsl(urlsplit(req_url).query, keep_blank_values=True)}
    except ValueError:
        return '触发 URL 格式有误', 'req_url'
    reserved = sorted(keys & _TRIGGER_RESERVED_KEYS)
    if reserved:
        return '触发 URL query 不可配置系统保留字段：' + '、'.join(reserved), 'req_url'
    if req_body:
        try:
            parsed = json.loads(req_body)
        except ValueError:
            return '请求 body 格式有误，须为合法的 JSON 字符串', 'req_body'
        if not isinstance(parsed, dict):
            return '请求 body 须为 JSON 对象（object）', 'req_body'
        if req_method == 'POST':
            reserved = sorted(set(parsed) & _TRIGGER_RESERVED_KEYS)
            if reserved:
                return '请求 JSON Body 不可配置系统保留字段：' + '、'.join(reserved), 'req_body'
    return None, None


def _validate_day_of_week(value):
    if not value:
        return True, '', value
    if value.isdigit():
        n = int(value)
        if n not in range(0, 7):
            return False, '【星期】 不在范围内，请检查！', value
        return True, '', value

    value = value.replace('，', ',')
    if ',' in value and '-' in value:
        return False, '【星期】格式有误，同时出现，-', value

    if '-' in value:
        ok, msg, value = _validate_part(value, '星期', (0, 6))
        return ok, msg, value

    if ',' in value:
        for item in value.split(','):
            if not item.isdigit():
                if item not in _WEEK_NAMES:
                    return False, '【星期】 不在范围内，请检查！', value
            elif int(item) not in range(0, 7):
                return False, '【星期】格式有误，数值不在范围内', value
        return True, '', value

    if '*' in value:
        if value.strip() == '*':
            return True, '', value
        if '*/' not in value:
            return False, '【星期】格式有误', value
        if not value.split('/')[-1].isdigit():
            return False, '【星期】格式有误', value
        return True, '', value

    if value not in _WEEK_NAMES:
        return False, '【星期】 不在范围内，请检查！', value
    return True, '', value


def _validate_part(value, label, value_range, out_of_range_msg=None):
    """
    校验日/星期/时/分/秒等 cron 字段。
    value_range: (min, max) 闭区间
    返回 (ok, msg, normalized_value)
    """
    if not value:
        return True, '', value

    lo, hi = value_range
    range_msg = out_of_range_msg or '%s 不在范围内，请检查！' % label

    if value.isdigit():
        n = int(value)
        if n < lo or n > hi:
            return False, range_msg, value
        return True, '', value

    value = value.replace('，', ',')
    if ',' in value and '-' in value:
        return False, '【%s】格式有误，同时出现，-' % label.strip('【】'), value

    if '-' in value:
        parts = value.split('-')
        if len(parts) != 2:
            return False, '【%s】格式有误哦' % label.strip('【】'), value
        p1, p2 = parts
        p2, slash, step = p2.partition('/')
        if slash and (not step.isdigit() or not 1 <= int(step) <= hi - lo + 1):
            return False, '【%s】步长无效' % label.strip('【】'), value
        if not p1.isdigit() or not p2.isdigit():
            return False, '【%s】必须是整数' % label.strip('【】'), value
        if int(p1) >= int(p2):
            return False, '【%s】前面不能大于后面' % label.strip('【】'), value
        if int(p1) < lo or int(p1) > hi or int(p2) < lo or int(p2) > hi:
            return False, '【%s】不在范围内' % label.strip('【】'), value
        return True, '', value

    if ',' in value:
        for item in value.split(','):
            if not item.isdigit():
                return False, '【%s】必须是整数' % label.strip('【】'), value
            if int(item) < lo or int(item) > hi:
                return False, '【%s】格式有误，数值不在范围内' % label.strip('【】'), value
        return True, '', value

    if '*' in value:
        if value.strip() == '*':
            return True, '', value
        if '*/' not in value:
            return False, '【%s】格式有误' % label.strip('【】'), value
        if not value.split('/')[-1].isdigit():
            return False, '【%s】格式有误' % label.strip('【】'), value
        return True, '', value

    return False, '【%s】必须是整数' % label.strip('【】'), value


def parse_schedule_form(datas, is_dev, *, mode='add', api_mode=False):
    def _fail(msg, field):
        return msg, None, field

    run_date = datas.get('run_date') or ''
    ds_ms = (datas.get('ds_ms') or '').strip()
    if not api_mode:
        if ds_ms and ds_ms not in ('1', '2'):
            return _fail('请选择定时方式：「定时模式」或「具体时间」', 'ds_ms')
        if not ds_ms:
            # Web 表单通常必传；缺省时按是否有具体时间推断，兼容旧调用
            ds_ms = '1' if str(run_date).strip() else '2'

    if ds_ms == '2' and (mode == 'edit' or not api_mode):
        run_date = ''

    day = datas.get('day') or ''
    if day:
        if day.isdigit() and int(day) not in range(1, 32):
            return _fail('「日(号)」须在 1～31 之间', 'day')
        ok, msg, day = _validate_part(day, '日', (1, 31))
        if not ok:
            return _fail(msg, 'day')

    day_of_week = datas.get('day_of_week') or ''
    if day_of_week:
        ok, msg, day_of_week = _validate_day_of_week(day_of_week)
        if not ok:
            return _fail(msg, 'day_of_week')

    hour = datas.get('hour') or ''
    if hour:
        ok, msg, hour = _validate_part(hour, '小时', (0, 23))
        if not ok:
            return _fail(msg, 'hour')

    minute = datas.get('minute') or ''
    if minute:
        ok, msg, minute = _validate_part(minute, '分', (0, 59))
        if not ok:
            return _fail(msg, 'minute')

    second = datas.get('second') or ''
    if second:
        ok, msg, second = _validate_part(second, '秒', (0, 59))
        if not ok:
            return _fail(msg, 'second')

    schedule_incomplete_msg = (
        '定时模式需至少填写「小时」「分钟」「星期」或「日(号)」中的一项；'
        '或改选「具体时间」并填写执行时刻'
    )
    if api_mode:
        schedule_incomplete_msg = 'API：' + schedule_incomplete_msg

    if ds_ms == '1' and not run_date:
        return _fail('已选择「具体时间」，请填写下方的执行时刻', 'run_date')

    if int(is_dev) == 1:
        second = ''
    schedule = dict(run_date=run_date, day=day, day_of_week=day_of_week, hour=hour, minute=minute,
                    second=second)
    if not schedule_configured_from_normalized(schedule, ds_ms or ('1' if run_date else '2')):
        return _fail(schedule_incomplete_msg, 'cron_div')
    return None, schedule, None


def normalize_cron_form(datas, is_dev, *, mode='add', api_mode=False):
    """
    校验并规范化任务表单。
    成功返回 (None, normalized_dict, None)；失败返回 (error_message, None, field_key)。
    field_key 供前端定位表单项（如 task_name、hour、cron_div）。
    """
    def _fail(msg, field=None):
        return msg, None, field

    task_name = (datas.get('task_name') or '').strip()
    if not task_name:
        return _fail('请填写任务名称', 'task_name')

    task_keyword = (datas.get('task_keyword') or '').strip()
    if not task_keyword:
        return _fail('请填写任务说明（用途、需求链接或特殊情况）', 'task_keyword')
    if len(task_keyword) > 500:
        return _fail('任务说明不能超过 500 字', 'task_keyword')

    err, schedule, field = parse_schedule_form(datas, is_dev, mode=mode, api_mode=api_mode)
    if err:
        return _fail(err, field)

    req_url = (datas.get('req_url') or '').strip()
    if not req_url:
        return _fail('请填写触发 URL（到点由调度器发起 GET/POST 请求）', 'req_url')
    req_method = (datas.get('req_method') or DEFAULT_REQUEST_METHOD).upper().strip()
    if req_method not in ('GET', 'POST'):
        return _fail('请求方式只能为 GET 或 POST', 'req_method')

    req_body = (datas.get('req_body') or '').strip()
    err, field = validate_trigger_parameters(req_url, req_method, req_body)
    if err:
        return _fail(err, field)

    # Web/旧 API 提供字符串，Schema 反序列化后提供 int；统一输出 int/None。
    timeout_sec_raw = datas.get('timeout_sec')
    if isinstance(timeout_sec_raw, bool) or not isinstance(timeout_sec_raw, (str, int, type(None))):
        return _fail('超时（秒）必须是整数', 'timeout_sec')
    if isinstance(timeout_sec_raw, str):
        timeout_sec_raw = timeout_sec_raw.strip() or None
    timeout_sec = None
    if timeout_sec_raw is not None:
        try:
            timeout_sec = int(timeout_sec_raw)
        except (ValueError, TypeError):
            return _fail('超时（秒）必须是整数', 'timeout_sec')
        if timeout_sec < 1 or timeout_sec > 120:
            return _fail('超时（秒）须在 1～120 之间', 'timeout_sec')

    normalized = {
        **schedule,
        'task_name': task_name,
        'task_keyword': task_keyword,
        'req_url': req_url,
        'req_method': req_method,
        'req_body': req_body,
        'timeout_sec': timeout_sec,
    }

    return None, normalized, None


def validate_cron_form(datas, is_dev, cron_config, *, mode='add', cron_id=None, api_mode=False,
                       check_schedule=True):
    """完整写入校验；无变化探测仅复用上面的纯解析，不执行 DNS/时效检查。"""
    err, normalized, field = normalize_cron_form(datas, is_dev, mode=mode, api_mode=api_mode)
    if err:
        return err, None, field
    if check_schedule:
        try:
            normalized = normalize_schedule(normalized)
        except ValueError as exc:
            return str(exc), None, 'run_date' if normalized['run_date'] else 'cron_div'
        run_date = normalized['run_date']
        if run_date and parse_run_date(run_date) <= utc_now():
            return '具体时间已过期，请重新选择未来的执行时刻', None, 'run_date'
    url_ok, url_msg = validate_trigger_url(normalized['req_url'], cron_config)
    if not url_ok:
        return url_msg, None, 'req_url'
    return None, normalized, None


def validate_retire_reason(reason):
    """人工下线原因：trim 后 1～500 字。成功返回 (None, reason)。"""
    reason = (reason or '').strip()
    if not reason:
        return '请填写下线原因', None
    if len(reason) > 500:
        return '下线原因不能超过500字', None
    return None, reason
