# -*- coding:utf-8 -*-
import json
import logging
import traceback
from types import SimpleNamespace

from flask import current_app, g, jsonify, redirect, render_template, request, session, url_for
from sqlalchemy import and_, desc, select

from app import db
from app.rbac.decorators import authorize_resource, require_permission, session_group_ids
from app.rbac.display_timezone import (
    display_day_bounds,
    display_now,
    display_preference,
    format_display_datetime,
    format_display_hms,
)
from app.rbac.policy import effective_permissions, role_bypasses_scope, user_bypasses_scope
from app.rbac.safe_redirect import safe_next_url
from app.rbac.scope import (
    SCOPE_GLOBAL,
    SCOPE_GROUP,
    build_scope_filter_clause,
    normalize_scope_fields,
    user_can_assign_group,
)
from app.rbac.services import list_resource_groups
from app.repositories.cron_repository import CronRepository
from app.repositories.job_log_repository import JobLogRepository
from app.repositories.operation_log_repository import OperationLogRepository
from app.request_trace_forms import form_result_url
from app.request_tracking_urls import business_args, business_values, trace_url
from app.security.csrf import csrf_protect
from app.services.cron_defaults import DEFAULT_REQUEST_METHOD, DEFAULT_TIMEOUT_SEC
from app.services.cron_edit_concurrency import (
    TaskEditError,
    build_task_edit_snapshot,
    save_task_edit,
)
from app.services.cron_form_schedule import (
    ScheduleFormError,
    make_schedule_form,
    prepare_schedule,
    preview_instant,
)
from app.services.cron_service import add_cron_web
from app.services.job_log_filter import KNOWN_OUTCOMES, job_log_outcome_clause
from app.services.pagination import PageQuery
from app.services.run_inspector_presenter import (
    build_event_timeline,
    build_run_inspector_view,
    normalize_viewer_role,
)
from datas.model.cron_infos import CronInfos
from datas.model.job_log import JobLog
from datas.model.task_group import TaskGroup
from datas.utils.json import json_response

from . import main

logger = logging.getLogger(__name__)

_OUTCOME_URL_VALUES = KNOWN_OUTCOMES - {'all'}


def _parse_log_outcome_param():
    """无 outcome 参数时默认 not_success（排障优先）；outcome=all 表示全部。"""
    if 'outcome' not in request.args:
        return 'not_success'
    raw = (request.args.get('outcome') or '').strip().lower()
    if raw in ('', 'all'):
        return 'all'
    if raw in _OUTCOME_URL_VALUES:
        return raw
    return 'not_success'

from ..common.functions import web_api_return, wechat_info_err


def _cron_repo():
    return CronRepository(db.session)


def _job_log_repo():
    return JobLogRepository(db.session)


def _operation_log_repo():
    return OperationLogRepository(db.session)


def _session_bypasses_scope():
    """当前登录用户是否绕过 Scope（种子 admin 或全局管理员 admin）。"""
    return user_bypasses_scope(
        session.get('role') or '',
        username=session.get('username') or '',
        group_ids=session.get('group_ids') or [],
    )


def _scope_groups_for_form():
    """bypass 用户见全部组；其它用户仅见所属组。"""
    try:
        all_groups = list_resource_groups()
    except Exception:
        logger.warning('_scope_groups_for_form: list_resource_groups failed', exc_info=True)
        return []
    if _session_bypasses_scope():
        return all_groups
    allowed = set(session_group_ids())
    return [g for g in all_groups if g.id in allowed]







def _parse_ui_scope_view(role, group_ids, scope_view, group_id_raw):
    """可视范围内的二次过滤；越权 group_id 回退 all。返回 (scope_view, group_id, clause|None)。"""
    sv = (scope_view or 'all').strip().lower()
    if sv not in ('all', 'global', 'group'):
        sv = 'all'
    gid = None
    if sv == 'group':
        try:
            gid = int(group_id_raw)
        except (TypeError, ValueError):
            return 'all', None, None
        if not _session_bypasses_scope() and gid not in set(group_ids or []):
            return 'all', None, None
        from sqlalchemy import select as sa_select
        task_ids_in_group = sa_select(TaskGroup.task_id).where(
            TaskGroup.group_id == gid
        ).correlate(None).scalar_subquery()
        return sv, gid, and_(
            CronInfos.scope_type == SCOPE_GROUP,
            CronInfos.id.in_(task_ids_in_group),
        )
    if sv == 'global':
        return sv, None, CronInfos.scope_type == SCOPE_GLOBAL
    return 'all', None, None


def _build_task_group_map(task_ids):
    """返回 {task_id: group_id} 映射（每任务最多一个组），批量查询 task_groups。"""
    if not task_ids:
        return {}
    from sqlalchemy import select as sa_select
    rows = db.session.execute(
        sa_select(TaskGroup.task_id, TaskGroup.group_id).where(
            TaskGroup.task_id.in_(task_ids)
        )
    ).all()
    result = {}
    for tid, gid in rows:
        result[tid] = gid  # 每任务只有一条记录
    return result


def _scope_form_context():
    """非 admin：任务强制落在所属业务组，不可选 GLOBAL。"""
    groups = _scope_groups_for_form()
    locked = not _session_bypasses_scope()
    return {
        'scope_groups': groups,
        'scope_locked': locked,
        'default_group_id': groups[0].id if locked and len(groups) == 1 else None,
    }


def _apply_scope_from_form(datas):
    """从 POST 字段解析 scope，写入 datas；失败返回错误字符串。

    业务规则：一个任务属于恰好一个业务组（GROUP），或全局公开（GLOBAL）。
    """
    gids = session_group_ids()
    raw_group_id = request.form.get('group_id', '').strip()
    # 非 admin：强制 GROUP，单选
    if not _session_bypasses_scope():
        if not gids:
            return '当前账号未绑定业务组，无法创建/编辑任务'
        if not raw_group_id:
            if len(gids) == 1:
                raw_group_id = str(gids[0])
            else:
                return '请选择任务所属业务组'
        try:
            selected_gid = int(raw_group_id)
        except (TypeError, ValueError):
            return '业务组无效'
        if selected_gid not in set(int(x) for x in gids):
            return '只能将任务放在本人所属业务组内'
        datas['scope_type'] = 'GROUP'
        datas['group_id'] = selected_gid
        return None

    # admin：可选 GLOBAL 或 GROUP（单选）
    scope_type_raw = datas.get('scope_type', '').strip().upper()
    if scope_type_raw == 'GLOBAL' or not raw_group_id:
        datas['scope_type'] = 'GLOBAL'
        datas['group_id'] = None
        return None
    try:
        selected_gid = int(raw_group_id)
    except (TypeError, ValueError):
        return '业务组无效'
    datas['scope_type'] = 'GROUP'
    datas['group_id'] = selected_gid
    return None


@main.route('/cron_list', methods=['GET', 'POST'])
@main.route('/', methods=['GET', 'POST'])
@require_permission('cron:read')
def cron_list():
    keyword = business_args().to_dict()
    page_query = PageQuery.from_args(request.args)
    task_name = keyword.get('task_name')
    role = session.get('role') or ''
    group_ids = session_group_ids()
    username = session.get('username') or ''

    # scope_filters: permission + group (for global stats)
    scope_filters = []
    scope_clause = build_scope_filter_clause(role, group_ids, username=username)
    if scope_clause is not None:
        scope_filters.append(scope_clause)

    scope_view, scope_group_id, ui_scope_clause = _parse_ui_scope_view(
        role,
        group_ids,
        keyword.get('scope_view'),
        keyword.get('group_id'),
    )
    if ui_scope_clause is not None:
        scope_filters.append(ui_scope_clause)

    # filter_arr: scope + UI display filters (for list query)
    filter_arr = list(scope_filters)
    if task_name:
        filter_arr.append(CronInfos.task_name.like('%{}%'.format(task_name)))

    life_status = keyword.get('status')
    if life_status in ('0', '1', '-1'):
        filter_arr.append(CronInfos.status == int(life_status))

    # OPT-P1-11：标签筛选
    tag_filter = (keyword.get('tag') or '').strip()
    if tag_filter:
        from sqlalchemy import select as sa_select

        from datas.model.tag import Tag
        from datas.model.task_tag import TaskTag
        tag_task_ids = sa_select(TaskTag.task_id).join(
            Tag, Tag.id == TaskTag.tag_id
        ).where(Tag.name == tag_filter).correlate(None).scalar_subquery()
        filter_arr.append(CronInfos.id.in_(tag_task_ids))

    health = (keyword.get('health') or '').strip().lower()
    repo = _cron_repo()
    from app.services.dashboard_service import DashboardService
    dashboard_svc = DashboardService(repo)
    stats = dashboard_svc.compute_stats(scope_filters, cron_config=current_app.config.get('CRON_CONFIG'))
    metrics = stats['metrics']

    # 分页在当前权限范围内继续应用任务名、状态和标签条件。
    page_data = repo.paginate_list(
        page_query, filters=filter_arr, health=health,
        overdue_ids=stats['overdue_ids'],
        orphan_ids=stats['orphan_ids'],
    )

    health_by_id = repo.health_by_cron_ids([item.id for item in page_data.items])

    scope_groups = _scope_groups_for_form()
    group_name_by_id = {g.id: g.name for g in scope_groups}
    bypass = _session_bypasses_scope()
    if bypass:
        try:
            group_name_by_id = {g.id: g.name for g in list_resource_groups()}
            scope_groups = list_resource_groups()
        except Exception:
            logger.debug('cron_list: bypass scope_groups refresh failed', exc_info=True)
    show_group_column = len(scope_groups) > 1

    if 'page' in keyword:
        del keyword['page']
    keyword['scope_view'] = scope_view
    if scope_group_id is not None:
        keyword['group_id'] = str(scope_group_id)
    elif 'group_id' in keyword and scope_view != 'group':
        keyword.pop('group_id', None)

    failing_tasks = repo.top_failing(filter_arr, limit=5)

    # OPT-P1-11：构建 task_id -> [group_id, ...] 映射 + 标签映射
    task_ids = [item.id for item in page_data.items]
    task_group_map = _build_task_group_map(task_ids)
    from app.services.tag_service import build_task_tag_map
    task_tag_map = build_task_tag_map(task_ids)

    # OPT-P1-11：标签列表供筛选下拉（按用户可见组隔离）
    from app.services.tag_service import all_tags
    gids = session_group_ids()
    if _session_bypasses_scope():
        visible_tags = all_tags(group_id='__ALL__')
    elif gids:
        visible_tags = []
        seen_names = set()
        for gid in gids:
            for t in all_tags(group_id=gid):
                if t['name'] not in seen_names:
                    visible_tags.append(t)
                    seen_names.add(t['name'])
        for t in all_tags(group_id=None):
            if t['name'] not in seen_names:
                visible_tags.append(t)
                seen_names.add(t['name'])
    else:
        visible_tags = all_tags(group_id=None)
    all_tag_names = sorted(set(t['name'] for t in visible_tags))

    consecutive_failing = stats['consecutive_failing']
    status_counts = stats['status_counts']
    today_success_rate = stats['today_success_rate']
    overdue_count = stats['overdue_count']
    orphan_count = stats['orphan_count']
    orphan_ids = stats['orphan_ids']

    page_ctx_data = dashboard_svc.compute_page_context(page_data.items)
    last_run_map = page_ctx_data['last_run_map']
    next_run_map = page_ctx_data['next_run_map']
    overdue_map = page_ctx_data['overdue_map']

    # OPT-P1-17: AJAX partial refresh for v2 dashboard filters
    if request.args.get('partial') == '1':
        partial_ctx = dict(
            page_data=page_data,
            keyword=keyword,
            health_by_id=health_by_id,
            group_name_by_id=group_name_by_id,
            task_group_map=task_group_map,
            task_tag_map=task_tag_map,
            last_run_map=last_run_map,
            next_run_map=next_run_map,
            overdue_map=overdue_map,
            orphan_ids=orphan_ids,
            show_group_column=show_group_column,
        )
        rows_html = render_template('redesign/_dashboard_rows.html', **partial_ctx)
        pagination_html = render_template('redesign/_dashboard_pagination.html', **partial_ctx)
        return jsonify({
            'rows': rows_html,
            'pagination': pagination_html,
            'stats': {
                'failing': metrics['failing'],
                'consecutive_failing': consecutive_failing,
                'overdue_count': overdue_count,
                'today_total_runs': metrics['today_total_runs'],
                'statistics_timezone': display_preference()[2],
                'today_fail_runs': metrics['today_fail_runs'],
                'total': metrics['total'],
                'running': metrics['running'],
                'paused': status_counts['paused'],
                'today_success_rate': today_success_rate,
                'orphan_count': orphan_count,
            },
            'total': page_data.total,
        })
    return render_template(
        'redesign/dashboard.html',
        active_nav='dashboard',
        page_data=page_data,
        keyword=keyword,
        metrics=metrics,
        health_by_id=health_by_id,
        scope_groups=scope_groups,
        group_name_by_id=group_name_by_id,
        scope_view=scope_view,
        scope_group_id=scope_group_id,
        list_role=role,
        task_group_map=task_group_map,
        task_tag_map=task_tag_map,
        current_tag=tag_filter,
        failing_tasks=failing_tasks,
        consecutive_failing=consecutive_failing,
        status_counts=status_counts,
        all_tag_names=all_tag_names,
        today_success_rate=today_success_rate,
        last_run_map=last_run_map,
        next_run_map=next_run_map,
        overdue_map=overdue_map,
        overdue_count=overdue_count,
        orphan_count=orphan_count,
        orphan_ids=orphan_ids,
        show_group_column=show_group_column,
    )


@main.route('/api_doc', methods=['GET', 'POST'])
@require_permission('cron:read')
def api_doc():
    from app.api.doc_catalog import list_readonly_docs

    role = session.get('role') or ''
    username = session.get('username') or ''
    permission_set = effective_permissions(role, username)
    docs = list_readonly_docs(permission_set)
    return render_template(
        'redesign/api_doc.html',
        docs=docs,
        current_role=role,
        active_nav='apidoc',
    )


@main.route('/task_detail', methods=['GET'])
@require_permission('cron:read')
def task_detail_v2():
    """B3: Task Detail page — aggregates health, schedule, recent runs, config."""
    task_id = request.args.get('id')
    if not task_id:
        return redirect(url_for('main.cron_list'))
    try:
        cif = db.session.get(CronInfos, int(task_id))
    except (TypeError, ValueError):
        cif = None
    if not cif:
        return redirect(url_for('main.cron_list'))
    denied = authorize_resource('cron:read', cif)
    if denied:
        return denied

    # ─── Aggregate data for detail cards ───
    from datas.model.job_health import JobHealth
    health = db.session.get(JobHealth, cif.id)

    # Tags
    from app.services.tag_service import get_task_tag_names
    tags = get_task_tag_names(cif.id)

    # Group name
    from datas.model.resource_group import ResourceGroup
    grp_row = db.session.execute(
        select(TaskGroup.group_id).where(TaskGroup.task_id == cif.id)
    ).first()
    group_name = ''
    if grp_row:
        rg = db.session.get(ResourceGroup, grp_row[0])
        if rg:
            group_name = rg.name

    from app.services.cron_schedule_display import format_cron_expression, format_run_date

    scheduled_at = format_run_date(cif.run_date) if cif.run_date else ''
    cron_human = ('一次性' if cif.run_date else
                  '周期调度' if format_cron_expression(cif) else '未配置调度')

    from app.services.schedule_snapshot import read_registered_jobs

    job = read_registered_jobs([cif.id]).get(f'cron_{cif.id}')
    next_run = (format_display_datetime(getattr(job, 'next_run_time', None))
                if cif.status == 1 else '')

    # 24h success rate
    from sqlalchemy import func as sa_func

    today_start, today_end = display_day_bounds()
    total_today = db.session.scalar(
        select(sa_func.count()).select_from(JobLog)
        .where(JobLog.cron_info_id == cif.id)
        .where(JobLog.create_time >= today_start, JobLog.create_time < today_end)
    ) or 0
    success_today = db.session.scalar(
        select(sa_func.count()).select_from(JobLog)
        .where(JobLog.cron_info_id == cif.id)
        .where(JobLog.create_time >= today_start, JobLog.create_time < today_end)
        .where(JobLog.status == 'success')
    ) or 0
    success_rate = round(success_today / total_today * 100, 1) if total_today > 0 else 100.0

    # P95 latency (approximate from last 20 runs)
    p95_latency = ''
    recent_logs = db.session.scalars(
        select(JobLog)
        .where(JobLog.cron_info_id == cif.id)
        .order_by(desc(JobLog.id))
        .limit(20)
    ).all()
    if recent_logs:
        times = []
        for rl in recent_logs:
            try:
                t = float(rl.take_time or 0)
                if t > 0:
                    times.append(t)
            except (TypeError, ValueError):
                pass
        if times:
            times.sort()
            idx = int(len(times) * 0.95)
            idx = min(idx, len(times) - 1)
            p95 = times[idx]
            if p95 >= 1:
                p95_latency = '{:.1f}s'.format(p95)
            else:
                p95_latency = '{}ms'.format(int(p95 * 1000))

    # Recent runs (last 5)
    recent_runs = []
    for rl in (recent_logs or [])[:5]:
        raw_time = 0
        try:
            raw_time = float(rl.take_time or 0)
        except (TypeError, ValueError):
            pass
        if raw_time >= 1:
            time_fmt = '{:.1f}s'.format(raw_time)
        elif raw_time > 0:
            time_fmt = '{}ms'.format(int(raw_time * 1000))
        else:
            time_fmt = '—'
        recent_runs.append({
            'create_time': rl.create_time or 0,
            'status': rl.status or '',
            'http_status': rl.http_status or '—',
            'take_time': time_fmt,
            'id': rl.id,
        })

    # Permissions for action buttons
    role = session.get('role') or ''
    username = session.get('username') or ''
    perms = effective_permissions(role, username)

    return render_template(
        'redesign/task_detail.html',
        active_nav='dashboard',
        cif=cif,
        health=health,
        tags=tags,
        group_name=group_name,
        scheduled_at=scheduled_at,
        default_timeout_sec=DEFAULT_TIMEOUT_SEC,
        default_request_method=DEFAULT_REQUEST_METHOD,
        cron_human=cron_human,
        next_run=next_run,
        page_loaded_at=format_display_datetime(display_now()),
        success_rate=success_rate,
        p95_latency=p95_latency,
        recent_runs=recent_runs,
        perms=perms,
    )


def _execution_log_time_filters(keywords):
    from sqlalchemy import false

    from app.rbac.display_timezone import display_date_filter
    from app.services.cron_time import parse_run_date
    from datas.utils.times import datetime_to_hms

    filters = []
    start = keywords.get('start_time') or keywords.get('beg_time')
    zone = display_preference()[1]
    for value, upper in ((start, False), (keywords.get('end_time'), True)):
        if not value:
            continue
        if len(value) == 10 and '-' in value:
            filters.append(display_date_filter(JobLog.create_time, value, upper=upper))
            continue
        try:
            bound = datetime_to_hms(parse_run_date(value, zone))
        except (ValueError, OverflowError):
            filters.append(false())
        else:
            filters.append(JobLog.create_time < bound + 10 if upper else JobLog.create_time >= bound)
    return filters


@main.route('/job_log_list', methods=['GET', 'POST'])
@require_permission('log:read')
def job_log_list():
    keywords = business_args().to_dict()

    page_query = PageQuery.from_args(request.args)
    id = request.args.get('id')
    repo = _job_log_repo()
    # Cast id to int for SA 2.0 Session.get() (primary key type match)
    cif = None
    if id:
        try:
            cif = db.session.get(CronInfos, int(id))
        except (TypeError, ValueError):
            cif = None
    if id:
        if not cif:
            page_data = repo.paginate_empty(page_query)
            if 'page' in keywords:
                del keywords['page']
            return render_template(
                'redesign/execution_logs.html',
                active_nav='logs',
                page_data=page_data,
                keywords=keywords,
                outcome='all',
                cron_info=None,
            )
        denied = authorize_resource('log:read', cif)
        if denied:
            return denied

    # 单任务 iframe：缺省全部；仅 URL 显式带 outcome 时筛选
    if 'outcome' not in request.args:
        outcome = 'all'
    else:
        raw = (request.args.get('outcome') or '').strip().lower()
        if raw in ('', 'all'):
            outcome = 'all'
        elif raw in _OUTCOME_URL_VALUES:
            outcome = raw
        else:
            outcome = 'all'
    content_keyword = (request.args.get('content') or '').strip()
    page_data = repo.paginate_for_cron(
        page_query, id, outcome=outcome, content_keyword=content_keyword or None,
        time_filters=_execution_log_time_filters(keywords),
    )
    if 'page' in keywords:
        del keywords['page']
    keywords['outcome'] = outcome
    keywords['id'] = id
    if content_keyword:
        keywords['content'] = content_keyword

    # OPT-P1-18: AJAX partial refresh for execution logs filters
    if request.args.get('partial') == '1':
        partial_ctx = dict(
            page_data=page_data,
            keywords=keywords,
            outcome=outcome,
            cron_info=cif,
        )
        rows_html = render_template('redesign/_exec_logs_rows.html', **partial_ctx)
        pagination_html = render_template('redesign/_exec_logs_pagination.html', **partial_ctx)
        return jsonify({
            'rows': rows_html,
            'pagination': pagination_html,
            'total': page_data.total,
        })
    return render_template(
        'redesign/execution_logs.html',
        active_nav='logs',
        page_data=page_data,
        keywords=keywords,
        outcome=outcome,
        cron_info=cif,
    )

@main.route('/job_log_item_list', methods=['GET', 'POST'])
@require_permission('log:read')
def job_log_item_list():
    trace_id = request.args.get('trace_id')
    repo = _job_log_repo()
    jl = repo.get_by_trace_id(trace_id)
    if not jl:
        return redirect(url_for('main.job_log_detail', id=0))
    cif = db.session.get(CronInfos, jl.cron_info_id)
    denied = authorize_resource('log:read', cif)
    if denied:
        return denied

    return redirect(url_for('main.job_log_detail', id=jl.id))


@main.route('/job_log_detail', methods=['GET'])
@require_permission('log:read')
def job_log_detail():
    job_log_id = request.args.get('id')
    repo = _job_log_repo()
    jl = repo.get(JobLog, job_log_id)
    if not jl:
        return render_template("redesign/run_inspector.html",
                               active_nav='logs',
                               run=build_run_inspector_view(None, None))
    cif = db.session.get(CronInfos, jl.cron_info_id)
    denied = authorize_resource('log:read', cif)
    if denied:
        return denied
    items = repo.items_for_trace_id(jl.trace_id) if jl.trace_id else []
    viewer_role = normalize_viewer_role(session.get('role'))
    timeline = build_event_timeline(
        repo.events_for_run_id(jl.id, jl.trace_id),
        viewer_role=viewer_role,
    )

    # Build schedule display (cron expression) for context
    schedule_display = ''
    if cif:
        from app.services.cron_schedule_display import format_cron_expression, format_run_date
        if cif.run_date:
            schedule_display = format_run_date(cif.run_date) or '—'
        elif format_cron_expression(cif):
            schedule_display = '周期调度'
    # Get group name and health for context
    group_name = ''
    if cif:
        from datas.model.resource_group import ResourceGroup
        grp_row = db.session.execute(
            select(TaskGroup.group_id).where(TaskGroup.task_id == cif.id)
        ).first()
        if grp_row:
            rg = db.session.get(ResourceGroup, grp_row[0])
            if rg:
                group_name = rg.name
    run = build_run_inspector_view(
        jl,
        cif,
        group_name=group_name,
        schedule_display=schedule_display,
        timeline=timeline,
        business_items=items,
        viewer_role=viewer_role,
        format_timestamp=lambda value: format_display_hms(value) or '—',
    )
    return render_template(
        "redesign/run_inspector.html",
        active_nav='logs',
        run=run,
    )


@main.route('/job_log_all_list', methods=['GET', 'POST'])
@require_permission('log:read')
def job_log_all_list():
    keywords = business_args().to_dict()

    page_query = PageQuery.from_args(request.args)
    outcome = _parse_log_outcome_param()

    # Mockup default: "非成功"（排障优先）— _parse_log_outcome_param() already handles this

    filter_arr = []
    task_name = keywords.get('task_name')
    if task_name:
        filter_arr.append(CronInfos.task_name.like('%{}%'.format(task_name)))
    filter_arr.extend(_execution_log_time_filters(keywords))
    # B1: group_id filter for execution logs
    group_id_filter = keywords.get('group_id')
    if group_id_filter:
        try:
            from datas.model.task_group import TaskGroup
            filter_arr.append(CronInfos.id.in_(
                select(TaskGroup.task_id).where(TaskGroup.group_id == int(group_id_filter))
            ))
        except (ValueError, ImportError):
            pass
    scope_clause = build_scope_filter_clause(
        session.get('role') or '',
        session_group_ids(),
        username=session.get('username') or '',
    )
    if scope_clause is not None:
        filter_arr.append(scope_clause)
    outcome_clause = job_log_outcome_clause(outcome)
    if outcome_clause is not None:
        filter_arr.append(outcome_clause)

    page_data = _job_log_repo().paginate_all(page_query, filters=filter_arr)

    if 'page' in keywords:
        del keywords['page']
    keywords['outcome'] = outcome

    # OPT-P1-18: AJAX partial refresh for execution logs filters
    if request.args.get('partial') == '1':
        partial_ctx = dict(
            page_data=page_data,
            keywords=keywords,
            outcome=outcome,
            cron_info=None,
        )
        rows_html = render_template('redesign/_exec_logs_rows.html', **partial_ctx)
        pagination_html = render_template('redesign/_exec_logs_pagination.html', **partial_ctx)
        return jsonify({
            'rows': rows_html,
            'pagination': pagination_html,
            'total': page_data.total,
        })
    return render_template(
        'redesign/execution_logs.html',
        active_nav='logs',
        page_data=page_data,
        keywords=keywords,
        outcome=outcome,
        cron_info=None,
        scope_groups=_scope_groups_for_form(),
    )


@main.route('/job_log_delete', methods=['GET', 'POST'])
@require_permission('log:read')
def job_log_delete():
    return json_response(errcode=1, errmsg='已禁止删除执行记录', status=410)


@main.route('/job_batch_delete', methods=['GET', 'POST'])
@require_permission('log:read')
def job_batch_delete():
    return json_response(errcode=1, errmsg='已禁止删除执行记录', status=410)


@main.route('/cron_add', methods=['GET', 'POST'])
@require_permission('cron:write')
@csrf_protect
def cron_add():
    CRON_CONFIG = current_app.config.get('CRON_CONFIG')
    is_dev = int(CRON_CONFIG.get('is_dev'))
    scope_ctx = _scope_form_context()
    if request.method == 'POST':
        try:
            datas = business_values().to_dict()
            scope_target = dict(datas)
            scope_err = _apply_scope_from_form(scope_target)
            if scope_err:
                return web_api_return(code=1, msg=scope_err)
            try:
                schedule, _ = prepare_schedule(datas, session.get('user_id'), None, is_dev)
            except ScheduleFormError as exc:
                return web_api_return(code=1, msg=str(exc), data={'field': exc.field})
            datas.update(schedule, ds_ms='1' if schedule['run_date'] else '2')
            datas.update(scope_type=scope_target['scope_type'], group_id=scope_target['group_id'])
            # OPT-P1-11：标签
            raw_tags = request.form.get('tags', '').strip()
            datas['tag_names'] = [t.strip() for t in raw_tags.split(',') if t.strip()] if raw_tags else []
            err, field = add_cron_web(datas, is_dev, CRON_CONFIG)
            if err:
                payload = {'field': field} if field else None
                return web_api_return(code=1, msg=err, data=payload)
            return web_api_return(code=0, msg='添加成功', url=trace_url('/cron_list', getattr(g, 'request_id', None)))
        except Exception as e:
            trace_info = traceback.format_exc()
            wechat_info_err(str(e), trace_info)
            current_app.logger.error('cron_add exception: %s\n%s', e, trace_info)
            db.session.rollback()
            err_type = type(e).__name__
            if 'IntegrityError' in err_type:
                user_msg = '数据冲突，任务名可能已存在或组关联异常，请检查后重试'
            elif 'OperationalError' in err_type:
                user_msg = '数据库操作失败（可能磁盘空间不足），请联系管理员'
            else:
                user_msg = '服务器内部错误（%s），请稍后重试' % err_type
            return web_api_return(code=1, msg=user_msg)

    return render_template(
        "redesign/task_form.html",
        default_timeout_sec=DEFAULT_TIMEOUT_SEC,
        active_nav='tasks',
        cif=None,
        is_edit=False,
        is_dev=is_dev,
        current_group_id=None,
        current_tags=[],
        schedule_form=make_schedule_form(session.get('user_id')),
        **scope_ctx,
    )


@main.route('/cron_schedule_preview', methods=['POST'])
@require_permission('cron:write')
@csrf_protect
def cron_schedule_preview():
    task = None
    raw_task_id = request.form.get('id')
    if raw_task_id:
        task_id = request.form.get('id', type=int)
        task = db.session.get(CronInfos, task_id) if task_id else None
        if task is None or task.status == -1:
            return web_api_return(code=1, msg='任务不可编辑')
        denied = authorize_resource('cron:write', task)
        if denied:
            return denied
    values = request.form.to_dict()
    scope_target = dict(values)
    scope_error = _apply_scope_from_form(scope_target)
    if scope_error:
        return web_api_return(code=1, msg=scope_error, data={'field': 'scope_type'})
    if scope_target.get('group_id'):
        from datas.model.resource_group import ResourceGroup

        if db.session.get(ResourceGroup, scope_target['group_id']) is None:
            return web_api_return(code=1, msg='业务组不存在', data={'field': 'group_id'})
    try:
        config = current_app.config['CRON_CONFIG']
        schedule, token = prepare_schedule(values, session.get('user_id'), task, int(config['is_dev']), preview=True)
        instant = None
        label = '预计执行'
        if task is not None and not token:
            from app.services.schedule_snapshot import read_registered_jobs

            job = read_registered_jobs([task.id]).get(f'cron_{task.id}')
            instant = getattr(job, 'next_run_time', None)
            label = '当前下次执行'
            if task.status == 0:
                instant = preview_instant(schedule)
                label = '恢复后预计'
        else:
            instant = preview_instant(schedule)
            from app.services.cron_time import utc_now

            if instant is None or (schedule['run_date'] and instant <= utc_now()):
                raise ScheduleFormError('该调度没有未来执行时间', 'run_date' if schedule['run_date'] else 'cron_div')
    except ScheduleFormError as exc:
        return web_api_return(code=1, msg=str(exc), data={'field': exc.field})
    except ValueError:
        return web_api_return(code=1, msg='该调度时间无法预览', data={'field': 'cron_div'})
    return web_api_return(code=0, msg='', data={
        'instant': instant.isoformat().replace('+00:00', 'Z') if instant else None,
        'label': label, 'preview_token': token,
    })


@main.route('/cron_edit', methods=['GET', 'POST'])
@require_permission('cron:write')
@csrf_protect
def cron_edit():
    CRON_CONFIG = current_app.config.get('CRON_CONFIG')
    is_dev = int(CRON_CONFIG.get('is_dev'))
    id = request.values.get('id')
    cif = db.session.get(CronInfos, id)
    if not cif:
        return web_api_return(code=1, msg='任务不存在', url=form_result_url('/cron_list'))
    denied = authorize_resource('cron:write', cif)
    if denied:
        return denied
    if cif.status == -1:
        return web_api_return(code=1, msg='任务已下线，不能编辑；请新建任务', url=form_result_url('/cron_list'))
    edit_message = None
    original_task = cif
    token = request.form.get('edit_snapshot', '')
    if request.method == 'POST':
        datas = business_values().to_dict()
        # OPT-P1-11：标签
        raw_tags = request.form.get('tags', '').strip()
        datas['tag_names'] = [t.strip() for t in raw_tags.split(',') if t.strip()] if raw_tags else []
        try:
            schedule, _ = prepare_schedule(datas, session.get('user_id'), cif, is_dev)
        except ScheduleFormError as exc:
            result = dict(outcome='failed', msg=str(exc), field=exc.field, reload_required=False)
        else:
            prepared = dict(datas)
            prepared.update(schedule, ds_ms='1' if schedule['run_date'] else '2')
            result = save_task_edit(session.get('user_id'), cif.id, token, prepared, is_dev, CRON_CONFIG)
        outcome = result['outcome']
        if outcome in ('no_change', 'already_applied'):
            if request.headers.get('X-Requested-With') != 'XMLHttpRequest':
                return redirect(form_result_url(url_for('main.cron_edit', id=cif.id, outcome=outcome)))
            return web_api_return(
                code=0, msg=result['msg'], data={'outcome': outcome},
            )
        if outcome == 'updated':
            return web_api_return(code=0, msg=result['msg'], url=form_result_url('/cron_list'))
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return web_api_return(code=1, msg=result['msg'], data={
                'outcome': outcome, 'field': result['field'],
                'reload_required': result['reload_required'],
            })
        if outcome != 'conflict' and not result['field']:
            title = '调度操作结果' if outcome == 'saved_scheduler_error' else '保存结果'
            return render_template('redesign/error.html', title=title,
                                   description=result['msg'], show_nav=False,
                                   home_url=url_for('main.cron_edit', id=cif.id), home_text='重新加载')
        edit_message = result['msg']

    scope_ctx = _scope_form_context()
    # OPT-P1-11：编辑时回显当前 task_groups + tags
    from app.rbac.scope import get_task_group_id
    from app.services.tag_service import get_task_tag_names
    current_group_id = get_task_group_id(cif.id)
    current_tags = get_task_tag_names(cif.id)
    if request.method == 'GET':
        try:
            token, display_values = build_task_edit_snapshot(session.get('user_id'), cif, return_values=True)
            # 展示与签名必须使用同一份投影，不能随后重新读取关系拼出另一基线。
            current_group_id = display_values['group_id']
            current_tags = display_values['tag_names']
        except (TaskEditError, ValueError) as exc:
            return web_api_return(code=1, msg=str(exc))
        except Exception:
            current_app.logger.exception('task edit snapshot failed task_id=%s', cif.id)
            return web_api_return(code=1, msg='编辑页面加载失败，请稍后重试')
    elif edit_message:
        values = {column.key: getattr(cif, column.key) for column in CronInfos.__table__.columns}
        for field in ('task_keyword', 'run_date', 'day_of_week', 'day', 'hour', 'minute',
                      'second', 'req_url', 'req_method', 'req_body', 'timeout_sec', 'scope_type'):
            if field in request.form:
                values[field] = request.form[field]
        values['ds_ms'] = request.form.get('ds_ms', '2')
        cif = SimpleNamespace(**values)
        current_group_id = request.form.get('group_id', type=int)
        current_tags = datas['tag_names']

    return render_template(
        "redesign/task_form.html",
        default_timeout_sec=DEFAULT_TIMEOUT_SEC,
        active_nav='tasks',
        cif=cif,
        is_edit=True,
        is_dev=is_dev,
        current_group_id=current_group_id,
        current_tags=current_tags,
        edit_snapshot_token=token,
        edit_message=edit_message,
        schedule_form=make_schedule_form(session.get('user_id'), original_task),
        **scope_ctx,
    )


@main.route('/update_status', methods=['POST'])
@main.route('/cron_status_apply', methods=['POST'])
@main.route('/cron_status_check', methods=['GET'])
@require_permission('cron:write')
@csrf_protect
def update_status():
    from itsdangerous import BadData, URLSafeSerializer

    from app.rbac.authorize import AuthorizationError, authorize
    from app.services.cron_edit_concurrency import TaskEditError, _actor
    from app.services.cron_status_apply import save_status, status_config

    task_id = request.values.get('id', type=int)
    cif = db.session.get(CronInfos, task_id) if task_id else None
    if cif is None:
        return web_api_return(code=1, msg='任务不存在')
    try:
        actor, scope = _actor(session.get('user_id'))
        authorize(actor.role, 'cron:write', cif, group_ids=scope['groups'], username=actor.username)
    except (AuthorizationError, TaskEditError):
        return web_api_return(code=1, msg='当前权限不允许此操作'), 403
    serializer = URLSafeSerializer(current_app.secret_key, salt='cron-status-retry-v1')
    if request.method == 'GET':
        if cif.status not in (0, 1):
            return web_api_return(code=1, msg='任务已下线')
        payload = dict(actor=actor.id, task=cif.id, revision=cif.edit_revision, target=cif.status, config=status_config(cif))
        return web_api_return(code=0, msg='已读取当前目标，请按明确目标操作',
                              data=dict(retry_token=serializer.dumps(payload), target=cif.status))
    actor_id = actor.id  # commit expires ORM objects; retry signing needs the original identity.
    expected = None
    expected_config = None
    target = request.form.get('status')
    if request.path == '/cron_status_apply':
        try:
            payload = serializer.loads(request.form.get('retry_token', ''))
            if (not isinstance(payload, dict) or set(payload) != {'actor', 'task', 'revision', 'target', 'config'}
                    or payload['actor'] != actor_id or payload['task'] != cif.id
                    or type(payload['revision']) is not int or payload['revision'] < 0
                    or type(payload['target']) is not int or payload['target'] not in (0, 1)
                    or str(payload['target']) != target):
                raise BadData('invalid retry')
            expected = payload['revision']
            expected_config = payload['config']
        except BadData:
            return web_api_return(code=1, msg='重试基线无效，请刷新确认')
    context = {}
    ok, msg, _old, _new = save_status(cif.id, target, expected_revision=expected, context=context, actor_id=actor_id, expected_config=expected_config)
    data = None
    if not ok and context:
        data = dict(retry_token=serializer.dumps(dict(context, actor=actor_id)), target=context['target'])
    return web_api_return(code=0 if ok else 1, msg=msg, data=data)


@main.route('/cron_run_now', methods=['POST'])
@require_permission('cron:write')
@csrf_protect
def cron_run_now():
    from app.crons import cron_do

    id = request.values.get('id') or request.args.get('id')
    cif = db.session.get(CronInfos, id)
    if not cif:
        return web_api_return(code=1, msg='任务不存在', url='/cron_list')
    denied = authorize_resource('cron:write', cif)
    if denied:
        return denied
    if cif.status == -1:
        return web_api_return(code=1, msg='任务已下线，不能执行')
    if cif.status != 1:
        return web_api_return(code=1, msg='任务未在运行中，不能立即执行')
    if not cif.req_url:
        return web_api_return(code=1, msg='未配置触发 URL，不能执行')
    # The worker commits its log in a separate app context. End the route's
    # preflight read transaction before opening a snapshot for the outcome.
    db.session.rollback()
    job_log_id = cron_do(int(id), trigger_source='manual')
    if not job_log_id:
        return web_api_return(code=1, msg='任务正在执行中，请稍后再试')
    outcome = db.session.get(JobLog, job_log_id)
    url = url_for('main.job_log_detail', id=job_log_id)
    if outcome is not None and outcome.fail_reason == 'execution_denied':
        return web_api_return(code=1, msg=outcome.content, url=url)
    return web_api_return(code=0, msg='执行完成', url=url)


@main.route('/cron_retire', methods=['GET', 'POST'])
@require_permission('cron:retire')
@csrf_protect
def cron_retire():
    from app.services.cron_service import retire_cron_by_id

    id = request.args.get('id') or request.values.get('id')
    cif = db.session.get(CronInfos, id)
    if not cif:
        return web_api_return(code=1, msg='项目不存在', url=form_result_url('/cron_list'))
    denied = authorize_resource('cron:retire', cif)
    if denied:
        return denied
    tpl = 'redesign/cron_retire.html'
    if cif.status == -1:
        if request.method == 'GET' and not request.values.get('reason'):
            return render_template(tpl, cif=cif, already=True)
        return web_api_return(code=0, msg='任务已下线', url=form_result_url('/cron_list'))
    if request.method == 'GET':
        return render_template(tpl, cif=cif, already=False)
    err, _ = retire_cron_by_id(id, request.values.get('reason'))
    if err:
        return web_api_return(code=1, msg=err, data={'field': 'reason'})
    return web_api_return(code=0, msg='任务已下线', url=form_result_url('/cron_list'))


@main.route('/cron_reschedule', methods=['POST'])
@require_permission('cron:write')
@csrf_protect
def cron_reschedule():
    """Re-register an orphan task into APScheduler (Phase 2: reconciliation safety)."""
    from app.services.cron_service import reschedule_orphan_task

    cron_id = request.values.get('id')
    if not cron_id:
        return web_api_return(code=1, msg='缺少任务 ID')
    try:
        cron_id = int(cron_id)
    except (TypeError, ValueError):
        return web_api_return(code=1, msg='无效的任务 ID')
    cif = db.session.get(CronInfos, cron_id)
    if not cif:
        return web_api_return(code=1, msg='任务不存在')
    denied = authorize_resource('cron:write', cif)
    if denied:
        return denied
    ok, msg = reschedule_orphan_task(cron_id)
    return web_api_return(code=0 if ok else 1, msg=msg)


@main.route('/operation_log_list', methods=['GET', 'POST'])
@require_permission('operation:read')
def operation_log_list():
    from app.services.operation_log_service import (
        format_detail_summary,
        operation_action_label,
        operation_result_label,
    )

    keywords = business_args().to_dict()
    page_query = PageQuery.from_args(request.args)
    role = session.get('role') or ''
    group_ids = session_group_ids()
    search_keyword = (keywords.get('keyword') or '').strip()
    task_name = (keywords.get('task_name') or '').strip()
    operator_name = (keywords.get('operator_name') or '').strip()
    list_keyword = search_keyword if search_keyword and not task_name and not operator_name else None
    action = (keywords.get('action') or '').strip()
    beg_time = (keywords.get('beg_time') or '').strip()
    end_time = (keywords.get('end_time') or '').strip()

    scope_view, scope_group_id, ui_scope_clause = _parse_ui_scope_view(
        role,
        group_ids,
        keywords.get('scope_view'),
        keywords.get('group_id'),
    )

    bypass = _session_bypasses_scope()
    scope_clause = None
    if not bypass:
        username = session.get('username') or ''
        scope_clause = build_scope_filter_clause(role, group_ids, username=username)

    page_data = _operation_log_repo().paginate_list(
        page_query,
        task_name=task_name or None,
        operator_name=operator_name or None,
        keyword=list_keyword,
        action=action or None,
        beg_time=beg_time or None,
        end_time=end_time or None,
        scope_clause=scope_clause,
        ui_scope_clause=ui_scope_clause,
        bypass_scope=bypass,
    )

    cron_by_id = _cron_repo().map_by_ids([
        r.target_id for r in page_data.items
        if r.target_type == 'cron' and r.target_id
    ])

    scope_groups = _scope_groups_for_form()
    group_name_by_id = {g.id: g.name for g in scope_groups}
    if bypass:
        try:
            scope_groups = list_resource_groups()
            group_name_by_id = {g.id: g.name for g in scope_groups}
        except Exception:
            logger.debug('execution_logs: bypass scope_groups refresh failed', exc_info=True)

    if 'page' in keywords:
        del keywords['page']
    keywords['scope_view'] = scope_view
    if scope_group_id is not None:
        keywords['group_id'] = str(scope_group_id)
    elif 'group_id' in keywords and scope_view != 'group':
        keywords.pop('group_id', None)

    # OPT-P1-11：操作记录中的任务组映射
    oplog_task_ids = [cif.id for cif in cron_by_id.values()]
    task_group_map = _build_task_group_map(oplog_task_ids)

    # OPT-P1-19: AJAX partial refresh for operation log filters
    if request.args.get('partial') == '1':
        partial_ctx = dict(
            page_data=page_data,
            keywords=keywords,
            search_keyword=search_keyword,
            operation_action_label=operation_action_label,
            format_detail_summary=format_detail_summary,
            operation_result_label=operation_result_label,
            cron_by_id=cron_by_id,
            group_name_by_id=group_name_by_id,
            task_group_map=task_group_map,
        )
        rows_html = render_template('redesign/_oplog_rows.html', **partial_ctx)
        pagination_html = render_template('redesign/_oplog_pagination.html', **partial_ctx)
        return jsonify({
            'rows': rows_html,
            'pagination': pagination_html,
            'total': page_data.total,
        })
    return render_template(
        'redesign/operation_log.html',
        active_nav='optlog',
        page_data=page_data,
        keywords=keywords,
        search_keyword=search_keyword,
        operation_action_label=operation_action_label,
        format_detail_summary=format_detail_summary,
        operation_result_label=operation_result_label,
        cron_by_id=cron_by_id,
        group_name_by_id=group_name_by_id,
        task_group_map=task_group_map,
    )


@main.route('/api/tags/suggest')
@require_permission('cron:read')
def tag_suggest():
    """OPT-P1-11：标签自动补全接口（按业务组隔离）。"""
    from app.services.tag_service import suggest_tags
    prefix = (request.args.get('q') or '').strip()
    raw_gid = request.args.get('group_id', '').strip()
    group_id = int(raw_gid) if raw_gid and raw_gid.isdigit() else None

    if group_id is not None and not _session_bypasses_scope():
        user_gids = session_group_ids()
        if group_id not in user_gids:
            return jsonify([])

    tags = suggest_tags(prefix=prefix, limit=20, group_id=group_id)
    return jsonify(tags)


@main.route('/cron_del', methods=['GET', 'POST'])
@require_permission('cron:read')
def cron_del():
    return json_response(errcode=1, errmsg='已禁止删除任务，请使用下线', status=410)


@main.route('/cron_batch_del', methods=['GET', 'POST'])
@require_permission('cron:read')
def cron_batch_del():
    return json_response(errcode=1, errmsg='已禁止删除任务，请使用下线', status=410)
