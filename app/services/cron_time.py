"""Normalize task schedules at the input boundary, then use UTC throughout."""
import re
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

from apscheduler.triggers.cron import CronTrigger

UTC = timezone.utc
SCHEDULE_FIELDS = ('run_date', 'day', 'day_of_week', 'hour', 'minute', 'second')
CRON_FIELDS = SCHEDULE_FIELDS[1:]
DATE_TIME = re.compile(r'\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?(?:Z|[+-]\d{2}:\d{2})?\Z')


def utc_now():
    return datetime.now(UTC)


def _interpret_wall(wall, zone):
    candidates = set()
    for fold in (0, 1):
        utc = wall.replace(tzinfo=zone, fold=fold).astimezone(UTC)
        if utc.astimezone(zone).replace(tzinfo=None) == wall:
            candidates.add(utc)
    if not candidates:
        raise ValueError('该当地时刻不存在，请另选时间')
    if len(candidates) != 1:
        raise ValueError('该当地时刻出现两次，请另选时间')
    return candidates.pop()


def parse_run_date(value, zone=UTC):
    if not isinstance(value, str) or not DATE_TIME.fullmatch(value):
        raise ValueError('执行时间格式无效，请填写日期和时间')
    if value.endswith('Z'):
        value = value[:-1] + '+00:00'
    try:
        point = datetime.fromisoformat(value)
    except ValueError:
        raise ValueError('执行时间无效，请检查日期和时间') from None
    return _interpret_wall(point, zone) if point.tzinfo is None else point.astimezone(UTC)


def build_scheduler_kwargs(normalized):
    run_date = normalized.get('run_date')
    if run_date:
        return {'trigger': 'date', 'run_date': parse_run_date(run_date)}
    fields = {key: normalized[key] for key in CRON_FIELDS
              if normalized.get(key) and (key != 'second' or normalized[key] != '*')}
    return {'trigger': 'cron', **fields}


def _cron_trigger(schedule):
    fields = build_scheduler_kwargs(schedule)
    fields.pop('trigger')
    return CronTrigger(timezone=UTC, **fields)


def _values(field, name, limit):
    return {value for value in range(limit)
            if field.get_next_value(SimpleNamespace(**{name: value})) == value}


def _expression(values, limit, names=None):
    if len(values) == limit:
        return '*'
    ordered = sorted(values)
    if names:
        return ','.join(names[n] for n in ordered)
    if len(ordered) > 2:
        stride = ordered[1] - ordered[0]
        if ordered == list(range(ordered[0], ordered[-1] + 1, stride)):
            if stride == 1:
                return f'{ordered[0]}-{ordered[-1]}'
            if ordered == list(range(0, limit, stride)):
                return f'*/{stride}'
            return f'{ordered[0]}-{ordered[-1]}/{stride}'
    return ','.join(map(str, ordered))


def _shift_month_days(field, day_offsets):
    if str(field) == '*' or day_offsets == {0}:
        return str(field)
    days = {day for day in range(1, 32)
            if field.get_next_value(SimpleNamespace(year=2024, month=1, day=day)) == day}
    if len(days) == 31:
        return '*'
    if len(day_offsets) != 1:
        raise ValueError('该周期规则跨日后无法等价保存，请调整日（号）或钟点')
    offset = next(iter(day_offsets))
    shifted = {day + offset for day in days}
    for length in (28, 29, 30, 31):
        expected = {day + offset for day in days if day <= length}
        actual = {day for day in shifted if 1 <= day <= length}
        if expected != actual:
            raise ValueError('该周期规则跨月后无法等价保存，请调整日（号）或钟点')
    result = _expression(shifted, 31)
    if len(result) > 10:
        raise ValueError('换算后的日（号）超出可保存范围，请简化规则')
    return result


def shift_cron(schedule, minutes):
    """Shift a local rule by a fixed number of minutes, if a single cron is equivalent."""
    trigger = _cron_trigger(schedule)
    if not minutes:
        return dict(schedule)
    fields = {field.name: field for field in trigger.fields}
    hours = _values(fields['hour'], 'hour', 24)
    minute_values = _values(fields['minute'], 'minute', 60)
    # DayOfWeekField reads .weekday() rather than an integer attribute.
    weekdays = {day for day in range(7)
                if fields['day_of_week'].get_next_value(SimpleNamespace(weekday=lambda: day)) == day}
    offsets = {divmod(hour * 60 + minute + minutes, 1440)
               for hour in hours for minute in minute_values}
    days = {delta for delta, _ in offsets}
    times = {minute for _, minute in offsets}
    converted_hours = {minute // 60 for minute in times}
    converted_minutes = {minute % 60 for minute in times}
    if (not times or len(times) != len(converted_hours) * len(converted_minutes)
            or (len(days) != 1 and len(weekdays) != 7)):
        raise ValueError('该周期规则跨日后无法等价保存，请调整日期、星期或钟点')
    day_rule = _shift_month_days(fields['day'], days)
    weekday_rule = str(fields['day_of_week'])
    if len(weekdays) != 7:
        weekday_rule = _expression({(day + next(iter(days))) % 7 for day in weekdays}, 7,
                                   ('mon', 'tue', 'wed', 'thu', 'fri', 'sat', 'sun'))
        if len(weekday_rule) > 10:
            weekday_rule = _expression({(day + next(iter(days))) % 7 for day in weekdays}, 7)
    hour_rule = _expression(converted_hours, 24)
    minute_rule = _expression(converted_minutes, 60)
    if any(len(rule) > 10 for rule in (hour_rule, minute_rule, weekday_rule)):
        raise ValueError('该周期规则换算后超出可保存范围，请简化规则')
    # Save effective second and day values so supplying additional UTC fields
    # cannot change APScheduler's treatment of omitted fields.
    return dict(schedule, day=day_rule, day_of_week=weekday_rule,
                hour=hour_rule, minute=minute_rule, second=str(fields['second']))


def normalize_schedule(schedule, zone=UTC, now=None):
    """Return a copy of schedule fields, ready for UTC storage and registration."""
    if schedule.get('run_date'):
        point = parse_run_date(schedule['run_date'], zone)
        return dict(schedule, run_date=point.isoformat(timespec='seconds').replace('+00:00', 'Z'))
    anchor = now or utc_now()
    if zone == UTC or getattr(zone, 'key', None) == 'UTC':
        _cron_trigger(schedule)
        return dict(schedule)
    wall_now = anchor.astimezone(zone).replace(tzinfo=UTC)
    first = _cron_trigger(schedule).get_next_fire_time(None, wall_now)
    if first is None:
        raise ValueError('调度规则没有可执行时点')
    wall = first.replace(tzinfo=None)
    point = _interpret_wall(wall, zone)
    seconds = (wall.replace(tzinfo=UTC) - point).total_seconds()
    if seconds % 60:
        raise ValueError('该时区偏移无法用于周期规则')
    return shift_cron(schedule, -int(seconds // 60))
