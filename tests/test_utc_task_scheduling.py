"""Regression coverage for the UTC scheduling and display-day boundaries."""
import unittest
from datetime import date, datetime, timezone
from unittest.mock import patch
from zoneinfo import ZoneInfo

from app.rbac.display_timezone import display_day_bounds
from app.services.cron_time import _cron_trigger, normalize_schedule, parse_run_date

NOW = datetime(2030, 1, 1, tzinfo=timezone.utc)
SHANGHAI = ZoneInfo('Asia/Shanghai')


class TestUtcSchedule(unittest.TestCase):
    def test_weekly_crosses_into_the_previous_utc_weekday(self):
        utc = normalize_schedule({'day_of_week': 'mon', 'hour': '2', 'minute': '0'}, SHANGHAI, NOW)
        self.assertEqual((utc['day_of_week'], utc['hour'], utc['minute']), ('sun', '18', '0'))
        first = _cron_trigger(utc).get_next_fire_time(None, NOW)
        self.assertEqual(first.isoformat(), '2030-01-06T18:00:00+00:00')
        self.assertEqual(first.astimezone(ZoneInfo('Asia/Tokyo')).isoformat(),
                         '2030-01-07T03:00:00+09:00')

    def test_leap_day_with_45_minute_offset(self):
        kathmandu = ZoneInfo('Asia/Kathmandu')
        utc = normalize_schedule({'run_date': '2028-02-29 00:15:00'}, kathmandu)
        self.assertEqual(utc['run_date'], '2028-02-28T18:30:00Z')
        cron = normalize_schedule({'hour': '9', 'minute': '10', 'second': '20'}, kathmandu, NOW)
        self.assertEqual((cron['hour'], cron['minute'], cron['second']), ('3', '25', '20'))

    def test_local_day_in_middle_of_month_shifts_with_the_hour(self):
        utc = normalize_schedule({'day': '15', 'hour': '2', 'minute': '0'}, SHANGHAI, NOW)
        self.assertEqual((utc['day'], utc['hour']), ('14', '18'))

    def test_unrepresentable_local_month_start_is_rejected(self):
        with self.assertRaisesRegex(ValueError, '跨月'):
            normalize_schedule({'day': '1', 'hour': '2', 'minute': '0'}, SHANGHAI, NOW)

    def test_month_day_that_disappears_in_a_short_month_is_rejected(self):
        with self.assertRaisesRegex(ValueError, '跨月'):
            normalize_schedule({'day': '31', 'hour': '2', 'minute': '0'}, SHANGHAI, NOW)

    def test_dst_gap_and_fold_are_rejected_for_local_input(self):
        new_york = ZoneInfo('America/New_York')
        with self.assertRaisesRegex(ValueError, '不存在'):
            parse_run_date('2026-03-08 02:30:00', new_york)
        with self.assertRaisesRegex(ValueError, '两次'):
            parse_run_date('2026-11-01 01:30:00', new_york)
        first = parse_run_date('2026-11-01T01:30:00-04:00')
        second = parse_run_date('2026-11-01T01:30:00-05:00')
        self.assertEqual((second - first).total_seconds(), 3600)


class TestDisplayDay(unittest.TestCase):
    def test_selected_zone_determines_calendar_day(self):
        instant = datetime(2026, 12, 4, 15, 45, tzinfo=timezone.utc)
        shanghai = display_day_bounds(instant)
        with patch('app.rbac.display_timezone.display_preference',
                   return_value=(None, ZoneInfo('Asia/Tokyo'), 'Asia/Tokyo', 'account')):
            tokyo = display_day_bounds(instant)
        self.assertEqual(shanghai[0], int(datetime(2026, 12, 3, 16, tzinfo=timezone.utc).timestamp() * 10))
        self.assertEqual(tokyo[0], int(datetime(2026, 12, 4, 15, tzinfo=timezone.utc).timestamp() * 10))

    def test_uses_both_local_midnights_across_summer_time_changes(self):
        new_york = ZoneInfo('America/New_York')
        with patch('app.rbac.display_timezone.display_preference',
                   return_value=(None, new_york, new_york.key, 'account')):
            spring = display_day_bounds(day=date(2026, 3, 8))
            fall = display_day_bounds(day=date(2026, 11, 1))
        self.assertEqual(spring[1] - spring[0], 23 * 3600 * 10)
        self.assertEqual(fall[1] - fall[0], 25 * 3600 * 10)
