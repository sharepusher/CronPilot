# -*- coding: utf-8 -*-
"""Dashboard 统计指标计算服务。

职责：
- 基于 scope_filters 计算全局统计（不含 UI 展示过滤）
- 计算当前页任务的运行详情（last_run, next_run, overdue_map）
- 计算当前请求权限范围内的逾期与调度异常

设计文档：doc/design/DashboardService提取重构设计.html
"""
from collections import namedtuple
from datetime import datetime, timezone

from sqlalchemy import select

from datas.model.cron_infos import CronInfos
from datas.model.job_health import JobHealth


def _format_relative_time(total_seconds):
    """格式化秒数为相对时间字符串。"""
    if total_seconds < 60:
        return 'in <1 min'
    elif total_seconds < 3600:
        return 'in {} min'.format(total_seconds // 60)
    elif total_seconds < 86400:
        return 'in {}h'.format(total_seconds // 3600)
    else:
        return 'in {}d'.format(total_seconds // 86400)


class DashboardService:
    """Dashboard 统计指标计算服务。

    Usage:
        svc = DashboardService(cron_repository)
        stats = svc.compute_stats(scope_filters, cron_config)
        page_ctx = svc.compute_page_context(page_items)
    """

    def __init__(self, repo, jobs=None):
        self.repo = repo
        self.jobs = dict(jobs or {})
        self.loaded_job_ids = set()
        self.load_jobs = jobs is None
        from app.rbac.display_timezone import display_now
        self.now = display_now()

    def _load_job_snapshot(self, task_ids):
        if not self.load_jobs:
            return
        from app.services.schedule_snapshot import read_registered_jobs
        missing = set(task_ids) - self.loaded_job_ids
        self.jobs.update(read_registered_jobs(missing))
        self.loaded_job_ids.update(missing)

    def compute_stats(self, scope_filters, cron_config=None):
        """返回 Dashboard 统计卡片数据。

        Args:
            scope_filters: 权限 + 组过滤条件（不含 UI 展示条件）
            cron_config: CRON_CONFIG 字典

        Returns:
            dict: {metrics, consecutive_failing, status_counts,
                   today_success_rate, overdue_count, overdue_ids, orphan_count, orphan_ids}
        """
        metrics = self.repo.metrics(list(scope_filters), cron_config=cron_config)
        from app.crons import get_orphan_cache
        orphan_snapshot = get_orphan_cache()['orphan_ids'].copy()
        orphan_ids = self.repo.visible_orphan_ids(orphan_snapshot, scope_filters)
        overdue_ids = self._overdue_ids(scope_filters)
        return {
            'metrics': metrics,
            'consecutive_failing': self.repo.count_consecutive_failing(scope_filters),
            'status_counts': self.repo.status_counts(
                scope_filters, running_count=metrics['running'],
            ),
            'today_success_rate': metrics['today_success_rate'],
            'overdue_count': len(overdue_ids),
            'overdue_ids': overdue_ids,
            'orphan_count': len(orphan_ids),
            'orphan_ids': orphan_ids,
        }

    def compute_page_context(self, page_items):
        """返回当前页任务的运行详情。

        Args:
            page_items: 当前页 CronInfos 对象列表

        Returns:
            dict: {last_run_map, next_run_map, overdue_map}
        """
        task_ids = [item.id for item in page_items]
        self._load_job_snapshot(task_ids)
        from datas.utils.times import datetime_to_hms

        page_last_exec = self.repo.last_exec_time_by_ids(task_ids)
        next_runs = {}
        for item in page_items:
            job = self.jobs.get(f'cron_{item.id}')
            instant = getattr(job, 'next_run_time', None)
            if item.status == 1 and instant is not None:
                next_runs[item.id] = datetime_to_hms(instant)
        return {
            'last_run_map': self.repo.last_run_details_by_ids(task_ids),
            'next_run_map': next_runs,
            'overdue_map': self.compute_overdue_map(page_items, page_last_exec),
        }

    def _overdue_ids(self, scope_filters):
        """一次读取本请求范围内的启用任务，供统计和列表共同使用。"""
        _OverdueRow = namedtuple(
            '_OverdueRow', 'id status run_date minute hour day day_of_week second last_run_at',
        )
        stmt = (
            select(
                CronInfos.id, CronInfos.status, CronInfos.run_date,
                CronInfos.minute, CronInfos.hour, CronInfos.day,
                CronInfos.day_of_week, CronInfos.second, JobHealth.last_run_at,
            )
            .outerjoin(JobHealth, JobHealth.cron_info_id == CronInfos.id)
            .where(CronInfos.status == 1)
        )
        if scope_filters:
            stmt = stmt.where(*scope_filters)
        rows = [_OverdueRow(*r) for r in self.repo.execute_all(stmt)]
        last_exec_map = {}
        for r in rows:
            val = r.last_run_at
            if val and val != '0' and val != 0:
                last_exec_map[r.id] = val
        return set(self.compute_overdue_map(rows, last_exec_map))

    def compute_next_runs(self, cron_items, now=None):
        """计算每个任务的下次执行相对时间。

        返回 {cron_id: '相对时间字符串'} 如 'in 3 min', 'in 2h'。
        周期任务与 APScheduler CronTrigger 默认值对齐（空 minute → 0）。
        status != 1 的任务返回对应状态文案。
        """
        from app.services.cron_schedule_display import next_fire_utc
        from app.services.cron_time import parse_run_date

        result = {}
        now = (now or self.now).astimezone(timezone.utc)
        for item in cron_items:
            if item.status == 0:
                result[item.id] = '已暂停'
            elif item.status == -1:
                result[item.id] = '已下线'
            else:
                run_date = (getattr(item, 'run_date', '') or '').strip()
                job = self.jobs.get(f'cron_{item.id}')
                if job is not None and hasattr(job, 'next_run_time'):
                    next_dt = job.next_run_time
                elif run_date:
                    try:
                        next_dt = parse_run_date(run_date)
                    except ValueError:
                        next_dt = None
                else:
                    next_dt = next_fire_utc(item, now=now)
                if next_dt is not None:
                    next_dt = next_dt.astimezone(timezone.utc)
                    if run_date and next_dt <= now:
                        result[item.id] = '已执行'
                        continue
                if next_dt is None:
                    result[item.id] = '—'
                    continue
                total_seconds = int((next_dt - now).total_seconds())
                if total_seconds < 0:
                    result[item.id] = '—'
                else:
                    result[item.id] = _format_relative_time(total_seconds)
        return result

    def compute_overdue_map(self, cron_items, last_exec_map):
        """计算逾期任务。返回 {cron_id: '逾期 Xh'} 字典（仅含逾期任务）。

        逾期 = (now - last_exec) > max(interval * 2, 600s)
        间隔与 APScheduler CronTrigger 对齐。
        排除：已暂停(0)、已下线(-1)、一次性任务(run_date非空)、无调度表达式
        """
        from app.services.cron_schedule_display import cron_fire_interval_seconds

        result = {}
        intervals = {}
        from apscheduler.triggers.cron import CronTrigger

        from datas.utils.times import hms_to_datetime, str_to_hms

        now = self.now
        for item in cron_items:
            if item.status != 1:
                continue
            run_date = getattr(item, 'run_date', '') or ''
            if run_date.strip():
                continue
            last_exec_val = last_exec_map.get(item.id)
            if not last_exec_val:
                continue
            schedule = (item.day_of_week, item.day, item.hour, item.minute, getattr(item, 'second', None))
            job = self.jobs.get(f'cron_{item.id}')
            trigger = getattr(job, 'trigger', None)
            if isinstance(trigger, CronTrigger):
                schedule = (str(trigger), str(trigger.timezone), trigger.start_date,
                            trigger.end_date, trigger.jitter)
            else:
                trigger = None
            if schedule not in intervals:
                intervals[schedule] = cron_fire_interval_seconds(item, now=now, trigger=trigger)
            interval_sec = intervals[schedule]
            if not interval_sec or interval_sec <= 0:
                continue
            threshold = max(interval_sec * 2, 600)
            try:
                if isinstance(last_exec_val, str):
                    last_exec = hms_to_datetime(str_to_hms(last_exec_val))
                elif isinstance(last_exec_val, (int, float)):
                    last_exec = hms_to_datetime(last_exec_val)
                else:
                    last_exec = last_exec_val
                if last_exec is None:
                    continue
                gap = (now - last_exec.astimezone(timezone.utc)).total_seconds()
            except (ValueError, TypeError):
                continue
            if gap > threshold:
                if gap < 3600:
                    label = '逾期 {}min'.format(int(gap // 60))
                elif gap < 86400:
                    label = '逾期 {}h'.format(int(gap // 3600))
                else:
                    label = '逾期 {}d'.format(int(gap // 86400))
                result[item.id] = label
        return result
