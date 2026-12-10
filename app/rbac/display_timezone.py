"""One effective display zone for the rendered page and its calendar filters."""
from datetime import date, datetime, time, timedelta, timezone

import pytz
from flask import g, has_request_context, session
from sqlalchemy import false
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app import db
from datas.model.rbac_user import RbacUser
from datas.utils.times import datetime_to_hms, hms_to_datetime

DEFAULT_ZONE = 'Asia/Shanghai'
DISPLAY_ZONES = tuple(sorted(set(pytz.common_timezones) - {'UTC', DEFAULT_ZONE}))
_VALID_ZONES = frozenset(DISPLAY_ZONES) | {'UTC', DEFAULT_ZONE}
def display_zone_city(key):
    return key.rsplit('/', 1)[-1].replace('_', ' ')


def display_zone_options():
    return [(key, display_zone_city(key)) for key in DISPLAY_ZONES]


def valid_display_timezone(value):
    if value == '':
        return True
    if not isinstance(value, str) or value not in _VALID_ZONES:
        return False
    try:
        ZoneInfo(value)
    except ZoneInfoNotFoundError:
        return False
    return True


def display_preference():
    if has_request_context() and hasattr(g, 'display_timezone_preference'):
        return g.display_timezone_preference
    user = None
    if has_request_context() and session.get('is_login') and session.get('user_id'):
        user = getattr(g, 'web_session_user', None) or db.session.get(RbacUser, session['user_id'])
    value = user.display_timezone if user else None
    selected = value if value and valid_display_timezone(value) else DEFAULT_ZONE
    source = 'account' if selected == value else 'fallback' if value else 'default'
    result = (value, ZoneInfo(selected), selected, source)
    if has_request_context():
        g.display_timezone_preference = result
    return result


def display_now():
    if not has_request_context():
        return datetime.now(timezone.utc)
    if 'display_now_utc' not in g:
        g.display_now_utc = datetime.now(timezone.utc)
    return g.display_now_utc


def display_day_bounds(now=None, *, day=None):
    cache = has_request_context() and day is None and now is None
    if cache and 'display_today_bounds' in g:
        return g.display_today_bounds
    zone = display_preference()[1]
    if day is None:
        day = (now or display_now()).astimezone(zone).date()
    start = datetime.combine(day, time.min, zone)
    end = datetime.combine(day + timedelta(days=1), time.min, zone)
    bounds = datetime_to_hms(start), datetime_to_hms(end)
    if cache:
        g.display_today_bounds = bounds
    return bounds


def display_date_filter(column, text, *, upper=False):
    try:
        start, end = display_day_bounds(day=date.fromisoformat(text))
    except (TypeError, ValueError, OverflowError):
        return false()
    return column < end if upper else column >= start


def _utc_offset(point):
    value = point.strftime('%z')
    seconds = ':' + value[5:] if value[5:] else ''
    return f'UTC{value[:3]}:{value[3:5]}{seconds}'


def display_clock_context():
    now = display_now()
    _, zone, name, _ = display_preference()
    point = now.astimezone(zone)
    return {
        'clock': point.strftime('%H:%M'),
        'city': display_zone_city(name),
        'default_city': display_zone_city(DEFAULT_ZONE),
        'zone': name,
        'offset': _utc_offset(point),
        'seconds': int(point.utcoffset().total_seconds()),
        'default_zone': DEFAULT_ZONE,
        'default_offset': _utc_offset(now.astimezone(ZoneInfo(DEFAULT_ZONE))),
    }


def format_display_datetime(instant, fmt='%Y-%m-%d %H:%M:%S', *, with_zone=False, with_offset=False):
    if instant is None:
        return ''
    _, zone, label, _ = display_preference()
    cache = g.setdefault('display_rendered_times', {}) if has_request_context() else {}
    key = (instant, fmt, with_zone, with_offset)
    if key not in cache:
        point = instant.astimezone(zone)
        rendered = point.strftime(fmt)
        if with_zone:
            rendered += f'（{label}，{_utc_offset(point)}）'
        elif with_offset:
            rendered += f'（{_utc_offset(point)}）'
        cache[key] = rendered
    return cache[key]


def format_display_hms(value, fmt='%Y-%m-%d %H:%M:%S', *, with_zone=False, with_offset=False):
    return format_display_datetime(hms_to_datetime(value), fmt, with_zone=with_zone, with_offset=with_offset)
