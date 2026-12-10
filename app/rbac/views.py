import json
import uuid
from urllib.parse import quote

from flask import abort, current_app, g, jsonify, redirect, render_template, request, session
from sqlalchemy import select

from app import db
from app.common.functions import web_api_return
from app.repositories.rbac_audit_log_repository import RbacAuditLogRepository
from app.repositories.rbac_user_repository import RbacUserRepository
from app.request_trace_forms import auth_result_url, form_result_url
from app.security.csrf import csrf_protect, ensure_csrf_token
from app.services.pagination import PageQuery

from . import rbac
from .decorators import (
    _forbidden_response,
    require_login,
    require_permission,
    require_user_management_actor,
)
from .login_limiter import check_login_limit, record_login_failure, record_login_success
from .policy import is_seed_admin_username, user_bypasses_scope
from .registration_scope import current_registration_actor_scope
from .safe_redirect import clean_next_url, login_redirect_url
from .services import (
    AUDIT_ACTION_LABELS,
    DEFAULT_USER_PASSWORD,
    JOB_TITLE_CHOICES,
    REGISTRATION_ROLES,
    ROLE_ORDER,
    VALID_ROLES,
    approve_registration,
    audit_action_label,
    audit_resource_label,
    audit_status_label,
    authenticate_user,
    build_user_edit_intent,
    build_user_edit_snapshot,
    change_own_password,
    check_registration_status,
    create_resource_group,
    create_user,
    format_user_update_audit_detail,
    get_resource_group,
    get_user_by_id,
    get_user_group_ids_for_user,
    list_resource_groups,
    normalize_user_edit_values,
    project_user_edit_values,
    reject_registration,
    save_profile_completion,
    set_user_active,
    sign_user_edit_snapshot,
    submit_registration,
    trigger_password_reset,
    update_own_profile,
    update_resource_group,
    update_user_management,
    user_edit_editor_scope,
    user_in_management_scope,
    user_must_reset_password,
    user_needs_profile_completion,
    validate_user_edit_confirmation,
    validate_user_scope_assignment,
    verify_user_edit_snapshot,
    web_session_user_is_valid,
    write_audit_log,
)
from .user_management_scope import current_user_management_actor_scope


def _actor_bypasses_scope():
    """当前登录管理员是否绕过 Scope（供既有非用户管理入口使用）。"""
    return user_bypasses_scope(
        session.get('role') or '',
        username=session.get('username') or '',
        group_ids=session.get('group_ids') or [],
    )


def _user_management_actor_bypasses_scope():
    """用户管理入口使用数据库当前 actor 的 bypass 判定。"""
    return bool(current_user_management_actor_scope().get('bypass'))


def _current_user_management_group_ids():
    return list(current_user_management_actor_scope().get('group_ids') or [])


def _get_locked_group(bypass, groups):
    """R2: 非全局权限用户只属于一个业务组时，返回该组对象（锁定）；否则返回 None。"""
    if bypass:
        return None
    if len(groups) == 1:
        return groups[0]
    return None


def _form_group_ids_for_user(user):
    """将持久化的全局 Scope（零关联行）转换为表单回显 marker。"""
    group_ids = get_user_group_ids_for_user(user.id)
    if user_bypasses_scope(
        user.role,
        username=user.username,
        group_ids=group_ids,
    ):
        return ['__ALL__']
    return group_ids


def _user_edit_snapshot_token(user, snapshot=None):
    """基于 GET 当前展示事实生成无状态签名快照。"""
    snapshot = snapshot or build_user_edit_snapshot(
        session.get('user_id'), user, get_user_group_ids_for_user(user.id),
        actor_scope=current_user_management_actor_scope(),
    )
    return sign_user_edit_snapshot(current_app.secret_key, snapshot)


def _can_current_actor_assign_global(target_user=None):
    """使用 S2 数据库实时授权边界派生页面能力；读取失败时隐藏全局选项。"""
    result = validate_user_scope_assignment(
        session.get('user_id'),
        'admin',
        ['__ALL__'],
        target_username=target_user.username if target_user else None,
        target_user_id=target_user.id if target_user else None,
    )
    return bool(result['ok'])


def _check_management_scope(target_user_id):
    """按组管理员是否可操作目标用户。返回 None 可操作；返回 Response 表示被拦截。"""
    if _user_management_actor_bypasses_scope():
        return None
    target = get_user_by_id(target_user_id)
    if target and is_seed_admin_username(target.username):
        return _users_form_response(False, '按组管理员不可操作系统管理员账号', url='/rbac/users')
    actor_gids = _current_user_management_group_ids()
    if not user_in_management_scope(actor_gids, target_user_id):
        return _users_form_response(False, '该用户不在您的管理范围内', url='/rbac/users')
    return None


def _build_user_groups_map(user_ids):
    """批量获取用户 → 业务组名列表映射，避免 N+1。"""
    from datas.model.resource_group import ResourceGroup
    from datas.model.user_group import UserGroup

    rows = db.session.execute(
        select(UserGroup.user_id, ResourceGroup.name)
        .join(ResourceGroup, ResourceGroup.id == UserGroup.group_id)
        .where(UserGroup.user_id.in_(user_ids))
    ).all()
    result = {}
    for uid, gname in rows:
        result.setdefault(uid, []).append(gname)
    return result


def _wants_ajax_json():
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return True
    accept = request.headers.get('Accept') or ''
    return 'application/json' in accept


def _users_form_response(ok, msg, url='/rbac/users', template=None, data=None, **ctx):
    """Ajax → JSON（含 url 跳转）；普通 POST → 成功重定向 / 失败回渲染表单。"""
    url = form_result_url(url)
    if _wants_ajax_json():
        if data is None and not ok and template:
            if 'user_form' in template:
                data = _user_field_data(msg)
            elif 'group_form' in template:
                data = _group_field_data({'ok': ok, 'msg': msg})
        return web_api_return(code=0 if ok else 1, msg=msg, url=url if ok else '', data=data)
    if ok:
        return redirect(url)
    if template:
        return render_template(template, form_msg=msg, roles=ROLE_ORDER, **ctx)
    return redirect(url)


def _write_user_scope_denial_audit(entry, reason, target_user_id=None):
    """best-effort 记录用户 Scope 授予拒绝；失败不得改变拒绝结果。"""
    detail = {
        'entry': entry,
        'reason': reason,
        'target_user_id': target_user_id,
    }
    try:
        write_audit_log(
            action='scope:deny',
            resource=entry,
            status='deny',
            detail=json.dumps(
                detail,
                ensure_ascii=False,
                separators=(',', ':'),
            ),
        )
    except Exception:
        current_app.logger.error(
            'user scope denial audit failed entry=%s reason=%s target_user_id=%s',
            entry,
            reason,
            target_user_id,
            exc_info=True,
        )


def _group_field_data(result):
    if result['ok']:
        return None
    msg = result.get('msg', '')
    if '名称' in msg:
        return {'field': 'gf-name'}
    if '描述' in msg:
        return {'field': 'gf-desc'}
    return None


def _user_field_data(msg):
    if not msg:
        return None
    if '用户名' in msg or '已存在' in msg:
        return {'field': 'uf-username'}
    if '岗位' in msg:
        return {'field': 'uf-job-title-select'}
    if '业务组' in msg or '全局权限' in msg or '全部' in msg:
        return {'field': 'uf-group-select'}
    if '角色' in msg:
        return {'field': 'uf-role-select'}
    if '邮箱' in msg:
        return {'field': 'uf-email'}
    return None


def _password_field_data(msg):
    if '不一致' in msg:
        return {'field': 'pwd-confirm'}
    if '新密码' in msg:
        return {'field': 'pwd-new'}
    if '当前密码' in msg:
        return {'field': 'pwd-old'}
    return None


def _profile_field_data(msg):
    if not msg:
        return None
    first = msg.split('；')[0] if '；' in msg else msg
    if '邮箱' in first:
        return {'field': 'pf-email'}
    if '花名' in first:
        return {'field': 'pf-nickname'}
    if '岗位' in first:
        return {'field': 'pf-job-title'}
    return None


def _password_force_reset(user_id=None):
    return user_must_reset_password(
        user_id if user_id is not None else session.get('user_id')
    )


def _force_reset_allowed_path(path):
    if path.startswith('/static/'):
        return True
    if path in ('/rbac/password', '/rbac/logout', '/rbac/login'):
        return True
    return False


def _profile_completion_allowed_path(path):
    if path.startswith('/static/'):
        return True
    if path in ('/rbac/complete_profile', '/rbac/logout', '/rbac/login', '/rbac/password'):
        return True
    return False


@rbac.before_app_request
def enforce_password_reset():
    """待重置用户访问受保护页时强制改密；改密后若缺个人信息则强制补全。"""
    if 'is_login' not in session:
        return None
    path = request.path or ''
    if not web_session_user_is_valid():
        session.clear()
        login_url = auth_result_url('/rbac/login?msg=%s' % quote('登录状态已失效，请重新登录'))
        if _wants_ajax_json():
            return web_api_return(code=1, msg='登录状态已失效，请重新登录', url=login_url)
        return redirect(login_url)
    # 第一优先级：强制改密
    if _force_reset_allowed_path(path):
        return None
    if _password_force_reset():
        reset_url = auth_result_url('/rbac/password')
        msg = '请先修改密码后再继续使用'
        if _wants_ajax_json():
            return web_api_return(code=1, msg=msg, url=reset_url)
        return redirect(reset_url)
    # 第二优先级：个人信息补全（测试模式跳过；通过 TestProfileCompletionGate 专项测试）
    if not current_app.config.get('TESTING'):
        if _profile_completion_allowed_path(path):
            return None
        if user_needs_profile_completion(session.get('user_id')):
            complete_url = auth_result_url('/rbac/complete_profile')
            msg = '请先补全个人信息后再继续使用'
            if _wants_ajax_json():
                return web_api_return(code=1, msg=msg, url=complete_url)
            return redirect(complete_url)


@rbac.route('/login', methods=['GET', 'POST'])
@csrf_protect
def login():
    if request.method == 'GET':
        # 检查注册状态提示
        reg_status = None
        msg = request.args.get('msg', '')
        reg_username = request.args.get('reg_username', '')
        if reg_username:
            reg_status = check_registration_status(reg_username)
        return render_template(
            'redesign/login.html',
            next_url=clean_next_url(request.args.get('next', '')),
            msg=msg,
            reg_status=reg_status,
        )
    username = request.values.get('username', '').strip()
    next_url = clean_next_url(request.values.get('next', ''))
    # 前置检查：pending/rejected 注册申请直接回显状态，不触发认证和限流计数
    reg_status = check_registration_status(username) if username else None
    if reg_status:
        return redirect(
            login_redirect_url(next_url, reg_username=username)
        )
    # OPT-P0-13: 登录防暴破 — 先检查是否被锁定
    client_ip = request.remote_addr or '0.0.0.0'
    locked, lock_msg, _retry = check_login_limit(client_ip, username)
    if locked:
        return redirect(
            login_redirect_url(next_url, msg=lock_msg)
        )
    result = authenticate_user(
        username,
        request.values.get('password', ''),
    )
    if not result['ok']:
        record_login_failure(client_ip, username)
        return redirect(
            login_redirect_url(next_url, msg=result['msg'])
        )
    session['is_login'] = True
    record_login_success(client_ip, username)
    session['username'] = result['username']
    session['role'] = result['role']
    session['auth_version'] = int(result.get('auth_version') or 0)
    if result.get('user_id') is not None:
        session['user_id'] = result['user_id']
        from .scope import get_user_group_ids
        session['group_ids'] = get_user_group_ids(result['user_id'])
        # B3: update last_login_at
        try:
            from datas.model.rbac_user import RbacUser
            from datas.utils.times import utc_now_hms
            _u = db.session.get(RbacUser, result['user_id'])
            if _u is not None:
                _u.last_login_at = utc_now_hms()
                db.session.commit()
        except Exception:
            current_app.logger.warning('last_login_at update failed for user_id=%s', result.get('user_id'), exc_info=True)
            db.session.rollback()
    else:
        session.pop('user_id', None)
        session['group_ids'] = []
    # Rotate CSRF after privilege change
    session.pop('csrf_token', None)
    ensure_csrf_token()
    write_audit_log(action='user:login', resource=result['username'])
    if result.get('must_reset_password'):
        return redirect(auth_result_url('/rbac/password'))
    return redirect(auth_result_url(next_url))


@rbac.route('/logout', methods=['POST'])
@csrf_protect
def logout():
    if session.get('is_login'):
        write_audit_log(action='user:logout', resource=session.get('username', ''))
    session.clear()
    return redirect(auth_result_url('/rbac/login', completed=True))


@rbac.route('/register', methods=['GET', 'POST'])
@csrf_protect
def register():
    """用户注册申请页面（OPT-P1-10）。"""
    groups = list_resource_groups()
    if request.method == 'GET':
        return render_template(
            'redesign/register.html',
            roles=REGISTRATION_ROLES,
            groups=groups,
            job_title_choices=JOB_TITLE_CHOICES,
        )
    # 岗位类型：如果选了 "other"，拼接自定义内容
    raw_job_title = request.values.get('job_title', '')
    if raw_job_title == 'other':
        custom = request.values.get('job_title_other', '').strip()
        raw_job_title = 'other:' + custom
    result = submit_registration(
        email=request.values.get('email', ''),
        password=request.values.get('password', ''),
        confirm_password=request.values.get('confirm_password', ''),
        role=request.values.get('role', 'viewer'),
        group_ids=request.values.getlist('group_ids'),
        reason=request.values.get('reason', ''),
        job_title=raw_job_title,
        nickname=request.values.get('nickname', ''),
    )
    if result['ok']:
        return redirect(auth_result_url('/rbac/login?msg=%s' % quote(result['msg']), completed=True))
    return render_template(
        'redesign/register.html',
        roles=REGISTRATION_ROLES,
        groups=groups,
        job_title_choices=JOB_TITLE_CHOICES,
        form_msg=result['msg'],
        form_data=request.values,
    )


@rbac.route('/forgot_password', methods=['GET'])
def forgot_password():
    """忘记密码提示页面（OPT-P1-10）。"""
    return render_template('redesign/forgot_password.html')


@rbac.route('/password', methods=['GET', 'POST'])
@require_login
@csrf_protect
def change_password():
    """任意已登录用户修改自己的密码；成功后清空会话并要求重新登录。"""
    force_reset = _password_force_reset()
    if request.method == 'GET':
        return render_template('redesign/change_password.html', force_reset=force_reset, active_nav='password')
    result = change_own_password(
        session.get('user_id'),
        request.values.get('old_password', ''),
        request.values.get('new_password', ''),
        request.values.get('confirm_password', ''),
    )
    login_url = auth_result_url('/rbac/login?msg=%s' % quote('密码已修改，请重新登录'), completed=True)
    if result['ok']:
        session.clear()
    if _wants_ajax_json():
        pw_field = None
        if not result['ok']:
            pw_field = _password_field_data(result['msg'])
        return web_api_return(
            code=0 if result['ok'] else 1,
            msg=result['msg'] if not result['ok'] else '密码已修改，请重新登录',
            url=login_url if result['ok'] else '',
            data=pw_field,
        )
    if result['ok']:
        return redirect(login_url)
    return render_template('redesign/change_password.html', form_msg=result['msg'], force_reset=force_reset, active_nav='password')


@rbac.route('/display-timezone', methods=['POST'])
@require_login
@csrf_protect
def save_display_timezone():
    from sqlalchemy.exc import SQLAlchemyError

    from datas.model.rbac_user import RbacUser

    from .display_timezone import display_preference, valid_display_timezone

    values = request.form.getlist('display_timezone')
    if len(values) != 1 or not valid_display_timezone(values[0]):
        message = '请选择有效的显示时区'
        return jsonify(errcode=1, errmsg=message, fields={'display_timezone': message}), 400
    user_id = session.get('user_id')
    user = db.session.get(RbacUser, user_id) if user_id is not None else None
    if user is None or not user.is_active:
        return jsonify(errcode=1, errmsg='登录状态已失效，请重新登录'), 401
    user.display_timezone = values[0] or None
    try:
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        current_app.logger.exception('display timezone preference could not be saved')
        return jsonify(errcode=1, errmsg='保存失败，请重试'), 503
    g.pop('display_timezone_preference', None)
    value, _, effective, source = display_preference()
    return jsonify(errcode=0, display_timezone=value, effective=effective, source=source)


@rbac.route('/profile', methods=['GET', 'POST'])
@require_login
@csrf_protect
def edit_profile():
    """当前登录用户自助修改花名、邮箱、岗位类型（Y1）。"""
    from datas.model.rbac_user import RbacUser
    from datas.model.resource_group import ResourceGroup
    user = db.session.get(RbacUser, session.get('user_id'))
    if not user:
        return redirect(auth_result_url('/rbac/login'))

    def _user_groups_display():
        from app.rbac.policy import user_bypasses_scope
        gids = get_user_group_ids_for_user(user.id)
        if not gids:
            if user_bypasses_scope(user.role, user.username, group_ids=gids):
                return '全局（不受组限制）'
            return '未分配'
        groups = db.session.scalars(
            select(ResourceGroup).where(ResourceGroup.id.in_(gids))
        ).all()
        names = [g.name for g in groups if g.name]
        return ', '.join(names) if names else '未分配'

    if request.method == 'GET':
        return render_template(
            'redesign/user_profile.html',
            user=user,
            job_title_choices=JOB_TITLE_CHOICES,
            active_nav='profile',
            user_groups_display=_user_groups_display(),
        )
    raw_job_title = request.values.get('job_title', '')
    if raw_job_title == 'other':
        custom = request.values.get('job_title_other', '').strip()
        raw_job_title = 'other:' + custom
    result = update_own_profile(
        user.id,
        email=request.values.get('email', ''),
        nickname=request.values.get('nickname', ''),
        job_title=raw_job_title,
    )
    if _wants_ajax_json():
        pf_field = None
        if not result['ok']:
            pf_field = _profile_field_data(result['msg'])
        return web_api_return(
            code=0 if result['ok'] else 1,
            msg=result['msg'],
            url=auth_result_url('/rbac/profile', completed=True) if result['ok'] else '',
            data=pf_field,
        )
    db.session.refresh(user)
    request.environ['cronpilot.form_completed'] = result['ok'] is True
    return render_template(
        'redesign/user_profile.html',
        user=user,
        job_title_choices=JOB_TITLE_CHOICES,
        active_nav='profile',
        form_msg=result['msg'],
        form_ok=result['ok'],
        user_groups_display=_user_groups_display(),
    )


@rbac.route('/complete_profile', methods=['GET', 'POST'])
@require_login
@csrf_protect
def complete_profile():
    """首次登录后强制补全个人信息（一次性门禁）。"""
    from datas.model.rbac_user import RbacUser
    user = db.session.get(RbacUser, session.get('user_id'))
    if not user or not user_needs_profile_completion(user.id):
        return redirect(auth_result_url('/'))
    msg = ''
    if request.method == 'POST':
        raw_jt = request.values.get('job_title', '')
        if raw_jt == 'other':
            raw_jt = 'other:' + request.values.get('job_title_other', '').strip()
        result = save_profile_completion(
            user.id,
            email=request.values.get('email', ''),
            nickname=request.values.get('nickname', ''),
            job_title=raw_jt,
        )
        if result['ok']:
            if _wants_ajax_json():
                return web_api_return(code=0, msg='个人信息已补全', url=auth_result_url('/'))
            return redirect(auth_result_url('/'))
        msg = result['msg']
        if _wants_ajax_json():
            return web_api_return(code=1, msg=msg)
        db.session.refresh(user)
    return render_template(
        'redesign/complete_profile.html',
        user=user,
        job_title_choices=JOB_TITLE_CHOICES,
        form_msg=msg,
    )


@rbac.route('/api_token', methods=['GET'])
@require_login
def api_token_page():
    """展示当前用户的 API Token（独立页面）。"""
    from datas.model.rbac_user import RbacUser
    me = db.session.get(RbacUser, session.get('user_id'))
    return render_template(
        'redesign/api_token.html',
        api_token=me.api_token if me else '',
        api_token_expires_at=me.api_token_expires_at if me else '',
        active_nav='api-token',
    )


@rbac.route('/api_token/reset', methods=['POST'])
@require_login
@csrf_protect
def api_token_reset():
    """当前登录用户自助重置 API Token。"""
    from .services import issue_user_api_token
    result = issue_user_api_token(session.get('user_id'))
    return _users_form_response(
        result['ok'],
        result['msg'],
        url='/rbac/api_token',
    )


@rbac.route('/users', methods=['GET'])
@require_user_management_actor
def users_list():
    page_query = PageQuery.from_args(request.args)
    search_username = (request.args.get('username') or '').strip()
    chip = (request.args.get('chip') or '').strip()

    # Translate chip preset into is_active filter.
    is_active = None
    if chip == 'active':
        is_active = 1
    elif chip == 'inactive':
        is_active = 0

    repo = RbacUserRepository(db.session)
    if _user_management_actor_bypasses_scope():
        page_data = repo.paginate_all(
            page_query, username=search_username or None, is_active=is_active)
        cnt_total, cnt_active, cnt_inactive = repo.count_by_status()
    else:
        actor_gids = _current_user_management_group_ids()
        page_data = repo.paginate_by_groups(
            page_query, actor_gids, username=search_username or None, is_active=is_active)
        cnt_total, cnt_active, cnt_inactive = repo.count_by_status(group_ids=actor_gids)
    user_ids = [u.id for u in page_data.items]
    user_groups_map = _build_user_groups_map(user_ids) if user_ids else {}
    job_title_map = dict(JOB_TITLE_CHOICES)

    # OPT-P1-19: AJAX partial refresh for user management filters
    if request.args.get('partial') == '1':
        partial_ctx = dict(
            page_data=page_data,
            user_groups_map=user_groups_map,
            search_username=search_username,
            job_title_map=job_title_map,
            chip=chip,
            cnt_total=cnt_total,
            cnt_active=cnt_active,
            cnt_inactive=cnt_inactive,
        )
        rows_html = render_template('redesign/_users_rows.html', **partial_ctx)
        pagination_html = render_template('redesign/_users_pagination.html', **partial_ctx)
        return jsonify({
            'rows': rows_html,
            'pagination': pagination_html,
            'total': page_data.total,
            'counts': {
                'total': cnt_total,
                'active': cnt_active,
                'inactive': cnt_inactive,
            },
        })
    return render_template(
        'redesign/users.html',
        active_nav='users',
        page_data=page_data,
        user_groups_map=user_groups_map,
        search_username=search_username,
        job_title_map=job_title_map,
        chip=chip,
        cnt_total=cnt_total,
        cnt_active=cnt_active,
        cnt_inactive=cnt_inactive,
    )


@rbac.route('/users/add', methods=['GET', 'POST'])
@require_user_management_actor
@csrf_protect
def users_add():
    bypass = _user_management_actor_bypasses_scope()
    if bypass:
        groups = list_resource_groups()
    else:
        actor_gids = set(_current_user_management_group_ids())
        groups = [g for g in list_resource_groups() if g.id in actor_gids]
    locked_group = _get_locked_group(bypass, groups)
    add_ctx = dict(
        groups=groups,
        locked_group=locked_group,
        can_assign_global=_can_current_actor_assign_global(),
        default_password=DEFAULT_USER_PASSWORD,
        job_title_choices=JOB_TITLE_CHOICES,
    )
    if request.method == 'GET':
        return render_template(
            'redesign/user_form.html',
            roles=ROLE_ORDER,
            **add_ctx,
        )
    role = request.values.get('role', 'viewer')
    target_username = request.values.get('username', '').strip()
    raw_group_ids = request.values.getlist('group_ids')
    scope_result = validate_user_scope_assignment(
        session.get('user_id'),
        role,
        raw_group_ids,
        target_username=target_username,
    )
    if not scope_result['ok']:
        _write_user_scope_denial_audit(
            'users:add',
            scope_result['reason'],
        )
        return _users_form_response(
            False,
            scope_result['msg'],
            template='redesign/user_form.html',
            **add_ctx,
        )
    group_ids = (
        ['__ALL__']
        if scope_result['is_global']
        else [str(group_id) for group_id in scope_result['group_ids']]
    )
    if not groups and role != 'admin':
        return _users_form_response(
            False,
            '请先创建业务组，再添加非管理员用户',
            template='redesign/user_form.html',
            **add_ctx,
        )
    # 岗位类型：必填验证
    add_job_title = request.values.get('job_title', '').strip()
    if not add_job_title:
        return _users_form_response(
            False,
            '岗位类型为必填项，请选择岗位',
            template='redesign/user_form.html',
            **add_ctx,
        )
    if add_job_title == 'other':
        custom = request.values.get('job_title_other', '').strip()
        if custom:
            add_job_title = 'other:' + custom[:20]
        else:
            return _users_form_response(
                False,
                '选择「其他」时须填写自定义岗位名称',
                template='redesign/user_form.html',
                **add_ctx,
            )
    result = create_user(
        target_username,
        role,
        email=request.values.get('email', '').strip(),
        nickname=request.values.get('nickname', '').strip(),
        job_title=add_job_title,
        group_ids=group_ids,
        confirm_reactivation=request.values.get('confirm_reactivation') == '1',
    )
    response_data = None
    if result.get('confirm_reactivation'):
        response_data = {
            'confirm_reactivation': True,
            'username': target_username,
            'user_id': result.get('user_id'),
        }
    return _users_form_response(
        result['ok'],
        result['msg'],
        template='redesign/user_form.html',
        data=response_data,
        **add_ctx,
    )


@rbac.route('/users/edit', methods=['GET', 'POST'])
@require_user_management_actor
@csrf_protect
def users_edit():
    user_id = request.values.get('id')
    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        return _users_form_response(False, '参数错误', url='/rbac/users')
    user = get_user_by_id(user_id)
    if not user:
        return _users_form_response(False, '用户不存在', url='/rbac/users')
    if not user.is_active:
        msg = '已停用用户不可编辑；如需重新使用，请通过同名覆盖启用流程'
        detail_url = '/rbac/users/view?id=%s' % user.id
        if request.method == 'POST' and _wants_ajax_json():
            return web_api_return(code=1, msg=msg, url=detail_url)
        return redirect(detail_url)
    session_uid = session.get('user_id')
    if session_uid is not None and int(session_uid) == int(user.id):
        msg = '不能在用户管理中编辑自己的账号；请使用「修改密码」调整密码'
        if _wants_ajax_json():
            return web_api_return(code=1, msg=msg, url='/rbac/password')
        return redirect('/rbac/password')
    denied = _check_management_scope(user_id)
    if denied:
        return denied
    bypass = _user_management_actor_bypasses_scope()
    groups = list_resource_groups() if bypass else [
        g for g in list_resource_groups()
        if g.id in set(_current_user_management_group_ids())
    ]
    locked_group = _get_locked_group(bypass, groups)
    edit_ctx = dict(
        groups=groups,
        locked_group=locked_group,
        can_assign_global=_can_current_actor_assign_global(user),
        default_password=DEFAULT_USER_PASSWORD,
        job_title_choices=JOB_TITLE_CHOICES,
    )
    if request.method == 'GET':
        edit_snapshot = build_user_edit_snapshot(
            session.get('user_id'), user, get_user_group_ids_for_user(user.id),
            actor_scope=current_user_management_actor_scope(),
        )
        edit_ctx.update(
            user_group_ids=_form_group_ids_for_user(user),
            edit_snapshot_token=_user_edit_snapshot_token(user, edit_snapshot),
            user_edit_original=project_user_edit_values(edit_snapshot),
        )
        outcome_messages = {
            'no_change': ('ok', '未检测到变更，无需保存'),
            'already_applied': ('ok', '目标状态已存在，无需重复保存'),
            'conflict': ('error', '该用户信息已变更，未覆盖新数据，请刷新后重新确认'),
            'commit_unknown': ('error', '保存结果无法确认，请刷新核实当前信息'),
        }
        outcome_notice = outcome_messages.get(request.args.get('outcome') or '')
        return render_template(
            'redesign/user_form.html',
            user=user,
            roles=ROLE_ORDER,
            outcome_notice=outcome_notice,
            **edit_ctx,
        )
    incoming_token = request.values.get('edit_snapshot_token', '')
    snapshot_result = verify_user_edit_snapshot(
        current_app.secret_key, incoming_token, session.get('user_id'), user.id,
    )
    if not snapshot_result['ok']:
        return _users_form_response(
            False, snapshot_result['msg'], template='redesign/user_form.html',
            data={'outcome': 'failed', 'field': 'uf-submit'},
            user=user, edit_unavailable=True, **edit_ctx,
        )
    original = snapshot_result['snapshot']
    if original['editor_scope'] != user_edit_editor_scope(current_user_management_actor_scope()):
        return _users_form_response(
            False, '管理范围已变更，请刷新后重试', template='redesign/user_form.html',
            user=user, edit_unavailable=True, **edit_ctx,
        )
    # Only GET may establish a baseline. Every recoverable POST echoes T0,
    # even when current database facts have changed since the page was opened.
    edit_ctx.update(
        edit_snapshot_token=incoming_token,
        user_edit_original=project_user_edit_values(original),
        user_group_ids=original['group_ids'],
    )
    new_role = request.values.get('role', original['role'])
    raw_group_ids = request.values.getlist('group_ids')
    scope_result = validate_user_scope_assignment(
        session.get('user_id'),
        new_role,
        raw_group_ids,
        target_username=user.username,
        target_user_id=user.id,
    )
    if not scope_result['ok']:
        _write_user_scope_denial_audit(
            'users:edit',
            scope_result['reason'],
            target_user_id=user.id,
        )
        if scope_result['reason'] == 'actor_target_management_denied':
            return _users_form_response(
                False,
                scope_result['msg'],
                url='/rbac/users',
            )
        return _users_form_response(
            False,
            scope_result['msg'],
            template='redesign/user_form.html',
            user=user,
            edit_unavailable=True,
            **edit_ctx,
        )
    form_groups = ['__ALL__'] if scope_result['is_global'] else scope_result['group_ids']
    raw_job_title = request.values.get('job_title', '')
    if raw_job_title == 'other':
        raw_job_title = 'other:' + request.values.get('job_title_other', '')
    edit_ctx['form_values'] = {
        'role': new_role,
        'group_ids': form_groups,
        'email': request.values.get('email', ''),
        'nickname': request.values.get('nickname', ''),
        'job_title': raw_job_title,
    }
    normalized = normalize_user_edit_values(
        new_role,
        scope_result['group_ids'],
        email_present='email' in request.values,
        email=request.values.get('email'),
        nickname=request.values.get('nickname'),
        job_title=request.values.get('job_title'),
        job_title_other=request.values.get('job_title_other'),
    )
    if not normalized['ok']:
        return _users_form_response(
            False,
            normalized['msg'],
            template='redesign/user_form.html',
            data={'outcome': 'failed', 'field': normalized.get('field')},
            user=user,
            **edit_ctx,
        )
    requested_values = normalized['values']
    edit_ctx['form_values'] = dict(requested_values, group_ids=form_groups)
    intent_change_set = build_user_edit_intent(
        snapshot_result['snapshot'],
        requested_values,
    )
    confirmation = validate_user_edit_confirmation(
        snapshot_result['snapshot'],
        requested_values,
        request.values.get('confirm_clear_email'),
        request.values.get('email_clear_reason'),
    )
    if not confirmation['ok']:
        return _users_form_response(
            False,
            confirmation['msg'],
            template='redesign/user_form.html',
            data={
                'outcome': confirmation['outcome'],
                'field': 'uf-email',
                'confirm_clear_email': confirmation['outcome'] == 'confirm_required',
            },
            user=user,
            server_confirm_clear_email=True,
            email_clear_reason=request.values.get('email_clear_reason', ''),
            **edit_ctx,
        )
    if not intent_change_set:
        msg = '未检测到变更，无需保存'
        if _wants_ajax_json():
            return web_api_return(
                code=0,
                msg=msg,
                data={'outcome': 'no_change'},
            )
        return redirect(form_result_url('/rbac/users/edit?id=%s&outcome=no_change' % user_id))
    result = update_user_management(
        session.get('user_id'),
        user_id,
        snapshot_result['snapshot'],
        requested_values,
        intent_change_set,
        reason=confirmation['reason'],
    )
    outcome = result.get('outcome') or ('updated' if result['ok'] else 'failed')
    if outcome == 'already_applied':
        if _wants_ajax_json():
            return web_api_return(
                code=0,
                msg=result['msg'],
                data={'outcome': outcome},
            )
        return redirect(
            form_result_url('/rbac/users/edit?id=%s&outcome=already_applied' % user_id)
        )
    if outcome in ('conflict', 'commit_unknown'):
        if _wants_ajax_json():
            return web_api_return(
                code=1,
                msg=result['msg'],
                data={'outcome': outcome, 'field': 'uf-submit'},
            )
        return redirect(form_result_url('/rbac/users/edit?id=%s&outcome=%s' % (user_id, outcome)))
    # Keep requested display values separate from the persistent ORM object.
    return _users_form_response(
        result['ok'],
        result['msg'],
        template='redesign/user_form.html',
        user=user,
        **edit_ctx,
    )


@rbac.route('/users/view', methods=['GET'])
@require_user_management_actor
def users_view():
    """Read-only detail view for any user (active or deactivated)."""
    user_id = request.args.get('id')
    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        return redirect('/rbac/users')
    user = get_user_by_id(user_id)
    if not user:
        return redirect('/rbac/users')
    denied = _check_management_scope(user_id)
    if denied:
        return denied
    user_groups_map = _build_user_groups_map([user_id])
    return render_template(
        'redesign/user_form.html',
        user=user,
        view_mode=True,
        user_groups_map=user_groups_map,
        roles=[],
        groups=[],
        locked_group=None,
        job_title_choices=[],
        default_password='',
        user_group_ids=[],
    )



@rbac.route('/users/reset_password', methods=['POST'])
@require_user_management_actor
@csrf_protect
def users_reset_password():
    user_id = request.values.get('id')
    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        return _users_form_response(False, '参数错误', url='/rbac/users')
    denied = _check_management_scope(user_id)
    if denied:
        return denied
    result = trigger_password_reset(user_id, actor_user_id=session.get('user_id'))
    return _users_form_response(
        result['ok'],
        result['msg'],
        url='/rbac/users',
    )


@rbac.route('/users/reset_token', methods=['POST'])
@require_user_management_actor
@csrf_protect
def users_reset_token():
    """管理员触发重置用户 API Token（S6）。"""
    from .services import issue_user_api_token

    user_id = request.values.get('id')
    try:
        user_id = int(user_id)
    except (TypeError, ValueError):
        return _users_form_response(False, '参数错误', url='/rbac/users')
    denied = _check_management_scope(user_id)
    if denied:
        return denied
    result = issue_user_api_token(user_id)
    return _users_form_response(
        result['ok'],
        result['msg'],
        url='/rbac/users',
    )


@rbac.route('/users/set_active', methods=['GET', 'POST'])
@require_user_management_actor
@csrf_protect
def users_set_active():
    user_id = request.values.get('id')
    try:
        user_id = int(user_id)
        is_active = int(request.values.get('is_active'))
    except (TypeError, ValueError):
        return _users_form_response(False, '参数错误', url='/rbac/users')
    if is_active == 1:
        return _users_form_response(
            False, '停用后不可恢复启用，如需使用请重新注册或由管理员创建', url='/rbac/users')
    user = get_user_by_id(user_id)
    if not user:
        return _users_form_response(False, '用户不存在', url='/rbac/users')
    if is_active == 0 and is_seed_admin_username(user.username):
        return _users_form_response(False, '系统管理员账号不可停用', url='/rbac/users')
    denied = _check_management_scope(user_id)
    if denied:
        return denied
    tpl = 'redesign/users_set_active.html'
    if request.method == 'GET':
        return render_template(
            tpl,
            user=user,
            target_active=is_active,
        )
    result = set_user_active(
        user_id,
        is_active,
        reason=request.values.get('reason', ''),
        actor_user_id=session.get('user_id'),
    )
    field_data = {'field': 'reason'} if not result['ok'] and '缘由' in result['msg'] else None
    return _users_form_response(
        result['ok'],
        result['msg'],
        url='/rbac/users',
        template=tpl,
        data=field_data,
        user=user,
        target_active=is_active,
    )


@rbac.route('/groups', methods=['GET'])
@require_permission('user:manage')
def groups_list():
    bypass = _actor_bypasses_scope()
    if bypass:
        groups = list_resource_groups()
    else:
        actor_gids = set(session.get('group_ids') or [])
        groups = [g for g in list_resource_groups() if g.id in actor_gids]
    group_ids = [g.id for g in groups]
    group_user_counts = {}
    group_task_counts = {}
    group_top_users = {}  # {group_id: ['张', '李', '王']}
    if group_ids:
        from sqlalchemy import func
        from sqlalchemy import select as sa_select

        from datas.model.rbac_user import RbacUser
        from datas.model.task_group import TaskGroup
        from datas.model.user_group import UserGroup
        # 用户数
        rows = db.session.execute(
            sa_select(UserGroup.group_id, func.count(UserGroup.user_id))
            .where(UserGroup.group_id.in_(group_ids))
            .group_by(UserGroup.group_id)
        ).all()
        group_user_counts = {gid: cnt for gid, cnt in rows}
        # 任务数（走 task_groups 索引）
        task_rows = db.session.execute(
            sa_select(TaskGroup.group_id, func.count(TaskGroup.task_id))
            .where(TaskGroup.group_id.in_(group_ids))
            .group_by(TaskGroup.group_id)
        ).all()
        group_task_counts = {gid: cnt for gid, cnt in task_rows}
        # 每组前 3 个用户展示名（花名优先，否则用户名）
        user_rows = db.session.execute(
            sa_select(UserGroup.group_id, RbacUser.username, RbacUser.nickname)
            .join(RbacUser, RbacUser.id == UserGroup.user_id)
            .where(UserGroup.group_id.in_(group_ids))
            .order_by(UserGroup.group_id, UserGroup.id)
        ).all()
        tmp = {}
        for gid, uname, nick in user_rows:
            tmp.setdefault(gid, [])
            if len(tmp[gid]) < 3:
                display = (nick or uname or '?')[0].upper()
                tmp[gid].append(display)
        group_top_users = tmp

    return render_template(
        'redesign/groups.html',
        active_nav='groups',
        groups=groups,
        group_user_counts=group_user_counts,
        group_task_counts=group_task_counts,
        group_top_users=group_top_users,
        can_create_group=bypass,
    )


@rbac.route('/groups/add', methods=['GET', 'POST'])
@require_permission('user:manage')
@csrf_protect
def groups_add():
    if not _actor_bypasses_scope():
        return _users_form_response(False, '按组管理员不可创建新业务组', url='/rbac/groups')
    if request.method == 'GET':
        return render_template('redesign/group_form.html')
    result = create_resource_group(
        request.values.get('name', ''),
        request.values.get('description', ''),
    )
    return _users_form_response(
        result['ok'],
        result['msg'],
        url='/rbac/groups',
        template='redesign/group_form.html',
        data=_group_field_data(result),
    )


@rbac.route('/groups/edit', methods=['GET', 'POST'])
@require_permission('user:manage')
@csrf_protect
def groups_edit():
    group_id = request.values.get('id')
    try:
        group_id = int(group_id)
    except (TypeError, ValueError):
        return _users_form_response(False, '参数错误', url='/rbac/groups')
    if not _actor_bypasses_scope():
        actor_gids = set(session.get('group_ids') or [])
        if group_id not in actor_gids:
            return _users_form_response(False, '该业务组不在您的管理范围内', url='/rbac/groups')
    group = get_resource_group(group_id)
    if not group:
        return _users_form_response(False, '业务组不存在', url='/rbac/groups')
    if request.method == 'GET':
        return render_template('redesign/group_form.html', group=group)
    result = update_resource_group(
        group_id,
        name=request.values.get('name', group.name),
        description=request.values.get('description', group.description),
    )
    if not result['ok']:
        group.name = request.values.get('name', group.name)
        group.description = request.values.get('description', group.description)
    return _users_form_response(
        result['ok'],
        result['msg'],
        url='/rbac/groups',
        template='redesign/group_form.html',
        data=_group_field_data(result),
        group=group,
    )


@rbac.route('/audit-logs', methods=['GET'])
@require_permission('audit:read')
def audit_logs():
    page_query = PageQuery.from_args(request.args)
    chip = (request.args.get('chip') or '').strip()

    # Resolve chip presets into action/status filter values.
    action = (request.args.get('action') or '').strip() or None
    status = (request.args.get('status') or '').strip() or None
    if chip == 'login_ok':
        action, status = 'user:login', 'allow'
    elif chip == 'login_fail':
        action, status = 'user:login', 'deny'
    elif chip == 'perm_deny':
        action, status = 'permission:deny', None
    elif chip == 'user_manage':
        action, status = 'user:manage', None

    search = {
        'username': (request.args.get('username') or '').strip() or None,
        'action': action,
        'status': status,
        'time_from': (request.args.get('time_from') or '').strip() or None,
        'time_to': (request.args.get('time_to') or '').strip() or None,
    }
    repo = RbacAuditLogRepository(db.session)
    if _actor_bypasses_scope():
        page_data = repo.paginate_all(page_query, **search)
    else:
        viewer_group_ids = session.get('group_ids') or []
        page_data = repo.paginate_by_scope(page_query, viewer_group_ids, **search)
    # OPT-P1-19: AJAX partial refresh for audit logs filters
    if request.args.get('partial') == '1':
        partial_ctx = dict(
            page_data=page_data,
            audit_action_label=audit_action_label,
            audit_resource_label=audit_resource_label,
            audit_status_label=audit_status_label,
            format_user_update_audit_detail=format_user_update_audit_detail,
            search=search,
            chip=chip,
        )
        rows_html = render_template('redesign/_audit_logs_rows.html', **partial_ctx)
        pagination_html = render_template('redesign/_audit_logs_pagination.html', **partial_ctx)
        return jsonify({
            'rows': rows_html,
            'pagination': pagination_html,
            'total': page_data.total,
        })
    return render_template(
        'redesign/audit_logs.html',
        active_nav='audit',
        page_data=page_data,
        audit_action_label=audit_action_label,
        audit_resource_label=audit_resource_label,
        audit_status_label=audit_status_label,
        format_user_update_audit_detail=format_user_update_audit_detail,
        search=search,
        chip=chip,
        AUDIT_ACTION_LABELS=AUDIT_ACTION_LABELS,
    )


@rbac.route('/registration_review', methods=['GET'])
@require_permission('user:manage')
def registration_review():
    """注册审批管理页面（OPT-P1-10 Batch 3）。"""
    from app.repositories.registration_request_repository import RegistrationRequestRepository

    page_query = PageQuery.from_args(request.args)
    status_filter = (request.args.get('status') or '').strip() or None
    search_username = (request.args.get('username') or '').strip() or None
    repo = RegistrationRequestRepository(db.session)

    actor_scope = current_registration_actor_scope()
    if not actor_scope['ok']:
        if actor_scope['reason'] == 'actor_missing_or_inactive':
            session.clear()
            return redirect(
                '/rbac/login?msg=%s'
                % quote('登录状态已失效，请重新登录')
            )
        if actor_scope['reason'] == 'actor_permission_denied':
            write_audit_log(
                action='permission:deny',
                resource='user:manage',
                status='deny',
            )
            return _forbidden_response('user:manage')
        abort(500)

    if actor_scope['bypass']:
        page_data = repo.paginate_all(page_query, status=status_filter, search_username=search_username)
    else:
        actor_gids = actor_scope['group_ids']
        page_data = repo.paginate_by_groups(page_query, actor_gids, status=status_filter, search_username=search_username)

    job_title_map = dict(JOB_TITLE_CHOICES)

    # 检查哪些申请用户名曾被停用（用于审批时提示）
    disabled_usernames = set()
    pending_usernames = [r.username for r in page_data.items if r.status == 'pending']
    if pending_usernames:
        from sqlalchemy import select as sa_select

        from datas.model.rbac_user import RbacUser
        disabled_users = db.session.scalars(
            sa_select(RbacUser.username).where(
                RbacUser.username.in_(pending_usernames),
                RbacUser.is_active == 0,
            )
        ).all()
        disabled_usernames = set(disabled_users)

    # group_name_map: {group_id: group_name} for resolving group_ids in detail rows
    from datas.model.resource_group import ResourceGroup
    all_groups = db.session.execute(
        select(ResourceGroup.id, ResourceGroup.name)
    ).all()
    group_name_map = {g.id: g.name for g in all_groups}

    # reviewer_map: {user_id: username} for resolving reviewer_id in detail rows
    reviewer_ids = set()
    for r in page_data.items:
        if r.reviewer_id:
            reviewer_ids.add(r.reviewer_id)
    reviewer_map = {}
    if reviewer_ids:
        from datas.model.rbac_user import RbacUser as RU
        reviewers = db.session.execute(
            select(RU.id, RU.username).where(RU.id.in_(reviewer_ids))
        ).all()
        reviewer_map = {rv.id: rv.username for rv in reviewers}

    if actor_scope['bypass']:
        pending_count = repo.get_pending_count_all()
    else:
        pending_count = repo.get_pending_count_by_groups(actor_scope['group_ids'])

    return render_template(
        'redesign/registration_review.html',
        active_nav='reg-review',
        page_data=page_data,
        status_filter=status_filter or '',
        job_title_map=job_title_map,
        disabled_usernames=disabled_usernames,
        group_name_map=group_name_map,
        reviewer_map=reviewer_map,
        search_username=search_username or '',
        pending_count=pending_count,
    )


@rbac.route('/registration_review/approve', methods=['POST'])
@require_permission('user:manage')
@csrf_protect
def registration_approve():
    """批准注册申请。"""
    request_id = request.values.get('id')
    try:
        request_id = int(request_id)
    except (TypeError, ValueError):
        return _users_form_response(False, '参数错误', url='/rbac/registration_review')
    result = approve_registration(
        request_id,
        reviewer_id=session.get('user_id'),
    )
    return _users_form_response(
        result['ok'], result['msg'], url='/rbac/registration_review',
    )


@rbac.route('/registration_review/reject', methods=['POST'])
@require_permission('user:manage')
@csrf_protect
def registration_reject():
    """拒绝注册申请。"""
    request_id = request.values.get('id')
    try:
        request_id = int(request_id)
    except (TypeError, ValueError):
        return _users_form_response(False, '参数错误', url='/rbac/registration_review')
    comment = request.values.get('comment', '').strip()
    if not comment:
        return _users_form_response(False, '请填写拒绝原因', url='/rbac/registration_review')
    result = reject_registration(
        request_id,
        reviewer_id=session.get('user_id'),
        comment=comment,
    )
    return _users_form_response(
        result['ok'], result['msg'], url='/rbac/registration_review',
    )


def _batch_review_response(operation, success_count, failures):
    """组装批量审批真值响应；任一失败都不得返回成功跳转。"""
    failure_count = len(failures)
    total = success_count + failure_count
    action_label = '通过' if operation == 'approve' else '拒绝'
    if failure_count == 0:
        outcome = 'all_success'
        code = 0
        url = '/rbac/registration_review'
        msg = '已%s %d 条申请' % (action_label, success_count)
    elif success_count == 0:
        outcome = 'all_failure'
        code = 1
        url = ''
        msg = '批量%s未完成：成功 0 条，失败 %d 条' % (
            action_label, failure_count,
        )
    else:
        outcome = 'partial_failure'
        code = 1
        url = ''
        msg = '批量%s未全部完成：成功 %d 条，失败 %d 条' % (
            action_label, success_count, failure_count,
        )
    summary = {
        'operation': operation,
        'outcome': outcome,
        'total': total,
        'success_count': success_count,
        'failure_count': failure_count,
        'failures': failures,
    }
    return web_api_return(code=code, msg=msg, url=url, data=summary)


def _batch_failure_from_result(request_id, result):
    """仅内部异常返回日志关联号；业务失败只返回受控文案。"""
    failure = {'id': request_id, 'msg': result['msg']}
    if result.get('error_kind') == 'internal' and result.get('trace_id'):
        failure['trace_id'] = result['trace_id']
    return failure


def _unexpected_batch_failure(operation, request_id):
    trace_id = uuid.uuid4().hex
    current_app.logger.exception(
        'registration batch item failed trace_id=%s operation=%s request_id=%s',
        trace_id,
        operation,
        request_id,
    )
    return {
        'id': request_id,
        'msg': '服务器内部错误，请稍后重试',
        'trace_id': trace_id,
    }


def _parse_batch_request_ids(ids_raw):
    """严格解析批量审批 CSV；任一非法或重复 ID 均不得开始写入。"""
    tokens = (ids_raw or '').split(',')
    parsed = []
    seen = set()
    for raw_token in tokens:
        token = raw_token.strip()
        if (
            not token
            or not token.isascii()
            or not token.isdecimal()
        ):
            return [], '批量申请 ID 参数无效'
        request_id = int(token)
        if request_id <= 0:
            return [], '批量申请 ID 参数无效'
        if request_id in seen:
            return [], '批量申请 ID 不可重复'
        seen.add(request_id)
        parsed.append(request_id)
    return parsed, ''


@rbac.route('/registration_review/batch_approve', methods=['POST'])
@require_permission('user:manage')
@csrf_protect
def registration_batch_approve():
    """批量批准注册申请。"""
    ids, error = _parse_batch_request_ids(request.values.get('ids', ''))
    if error:
        return web_api_return(code=1, msg=error)
    reviewer_id = session.get('user_id')
    ok_count, failures = 0, []
    for rid in ids:
        try:
            result = approve_registration(rid, reviewer_id=reviewer_id)
        except Exception:
            failures.append(_unexpected_batch_failure('approve', rid))
            continue
        if result['ok']:
            ok_count += 1
        else:
            failures.append(_batch_failure_from_result(rid, result))
    return _batch_review_response('approve', ok_count, failures)


@rbac.route('/registration_review/batch_reject', methods=['POST'])
@require_permission('user:manage')
@csrf_protect
def registration_batch_reject():
    """批量拒绝注册申请。"""
    comment = request.values.get('comment', '').strip()
    if not comment:
        return web_api_return(code=1, msg='请填写拒绝原因')
    ids, error = _parse_batch_request_ids(request.values.get('ids', ''))
    if error:
        return web_api_return(code=1, msg=error)
    reviewer_id = session.get('user_id')
    ok_count, failures = 0, []
    for rid in ids:
        try:
            result = reject_registration(
                rid,
                reviewer_id=reviewer_id,
                comment=comment,
            )
        except Exception:
            failures.append(_unexpected_batch_failure('reject', rid))
            continue
        if result['ok']:
            ok_count += 1
        else:
            failures.append(_batch_failure_from_result(rid, result))
    return _batch_review_response('reject', ok_count, failures)


# ─── OPT-P1-11：标签管理 ───────────────────────────────────────────
@rbac.route('/tags', methods=['GET'])
@require_permission('user:manage')
def tag_manage():
    from sqlalchemy import select as sa_select

    from app.services.tag_service import all_tags_with_count
    from datas.model.resource_group import ResourceGroup
    # scope 过滤：seed admin / __ALL__ admin 看全部，manager admin 只看自己组
    if _actor_bypasses_scope():
        tags = all_tags_with_count(group_id='__ALL__')
    else:
        gids = session.get('group_ids') or []
        tags = []
        for gid in gids:
            tags.extend(all_tags_with_count(group_id=gid))
        tags.extend(all_tags_with_count(group_id=None))
    groups = db.session.scalars(
        sa_select(ResourceGroup).order_by(ResourceGroup.name)
    ).all()
    group_name_map = {g.id: g.name for g in groups}
    # scope_groups：新建标签时可选的业务组
    if _actor_bypasses_scope():
        scope_groups = groups
    else:
        allowed = set(session.get('group_ids') or [])
        scope_groups = [g for g in groups if g.id in allowed]
    tag_tasks = {}
    if tags:
        from app.services.tag_service import get_tag_tasks
        for t in tags:
            _, tasks = get_tag_tasks(t['id'], limit=5)
            tag_tasks[t['id']] = [task['name'] for task in tasks]

    return render_template(
        'redesign/tags.html',
        active_nav='tags',
        tags=tags,
        tag_tasks=tag_tasks,
        group_name_map=group_name_map,
        scope_groups=scope_groups,
        is_bypass=_actor_bypasses_scope(),
    )


def _check_tag_group_id_scope(group_id):
    """Scope 校验：非全局管理员只能操作自己组的标签。返回 (ok, error_response)。"""
    if _actor_bypasses_scope():
        return True, None
    actor_gids = session.get('group_ids') or []
    if group_id is None:
        return False, web_api_return(code=1, msg='非全局管理员不能操作全局标签')
    if group_id not in actor_gids:
        return False, web_api_return(code=1, msg='无权操作该业务组的标签')
    return True, None


def _check_tag_scope(tag):
    """Scope 校验：已有标签的归属组是否在操作者范围内。"""
    return _check_tag_group_id_scope(tag.group_id)


@rbac.route('/tags/create', methods=['POST'])
@require_permission('user:manage')
@csrf_protect
def tag_create():
    from app.services.tag_service import create_tag as svc_create_tag
    name = request.values.get('name', '').strip()
    raw_gid = request.values.get('group_id', '').strip()
    group_id = int(raw_gid) if raw_gid and raw_gid.isdigit() else None
    description = request.values.get('description', '').strip()
    ok_scope, err = _check_tag_group_id_scope(group_id)
    if not ok_scope:
        return err
    ok, msg = svc_create_tag(
        name=name,
        group_id=group_id,
        description=description,
        created_by=session.get('username') or '',
    )
    return web_api_return(code=0 if ok else 1, msg=msg, url='/rbac/tags')


@rbac.route('/tags/update', methods=['POST'])
@require_permission('user:manage')
@csrf_protect
def tag_update():
    tag_id = request.values.get('tag_id')
    from datas.model.tag import Tag
    tag = db.session.get(Tag, int(tag_id)) if tag_id else None
    if not tag:
        return web_api_return(code=1, msg='标签不存在')
    ok_scope, err = _check_tag_scope(tag)
    if not ok_scope:
        return err
    new_name = request.values.get('new_name', '').strip() or None
    description = request.values.get('description')
    from app.services.tag_service import update_tag
    ok, msg = update_tag(tag_id, new_name=new_name, description=description)
    return web_api_return(code=0 if ok else 1, msg=msg, url='/rbac/tags')


@rbac.route('/tags/rename', methods=['POST'])
@require_permission('user:manage')
@csrf_protect
def tag_rename():
    """兼容旧路由，转发到 update。"""
    tag_id = request.values.get('tag_id')
    from datas.model.tag import Tag
    tag = db.session.get(Tag, int(tag_id)) if tag_id else None
    if not tag:
        return web_api_return(code=1, msg='标签不存在')
    ok_scope, err = _check_tag_scope(tag)
    if not ok_scope:
        return err
    new_name = request.values.get('new_name', '').strip()
    from app.services.tag_service import update_tag
    ok, msg = update_tag(tag_id, new_name=new_name)
    return web_api_return(code=0 if ok else 1, msg=msg, url='/rbac/tags')


@rbac.route('/tags/tasks', methods=['GET'])
@require_permission('user:manage')
def tag_tasks():
    """AJAX 查询标签关联的任务列表。"""
    tag_id = request.args.get('tag_id')
    if not tag_id:
        return web_api_return(code=1, msg='缺少 tag_id')
    from datas.model.tag import Tag
    tag = db.session.get(Tag, int(tag_id))
    if not tag:
        return web_api_return(code=1, msg='标签不存在')
    ok_scope, err = _check_tag_scope(tag)
    if not ok_scope:
        return err
    from app.services.tag_service import get_tag_tasks
    tag_name, tasks = get_tag_tasks(tag_id)
    return web_api_return(code=0, data={'tag_name': tag_name, 'tasks': tasks})


@rbac.route('/tags/delete', methods=['POST'])
@require_permission('user:manage')
@csrf_protect
def tag_delete():
    tag_id = request.values.get('tag_id')
    from datas.model.tag import Tag
    tag = db.session.get(Tag, int(tag_id)) if tag_id else None
    if not tag:
        return web_api_return(code=1, msg='标签不存在')
    ok_scope, err = _check_tag_scope(tag)
    if not ok_scope:
        return err
    force = request.values.get('force', '') == '1'
    from app.services.tag_service import delete_tag
    ok, msg, extra = delete_tag(tag_id, force=force)
    if extra and extra.get('need_confirm'):
        return web_api_return(code=2, msg=msg, data=extra)
    return web_api_return(code=0 if ok else 1, msg=msg, url='/rbac/tags')
