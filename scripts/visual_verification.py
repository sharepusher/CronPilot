"""Shared page identity checks for the two visual validation entrypoints."""
import configparser
import os
from pathlib import Path
from urllib.parse import urlsplit

PAGES = [
    ('dashboard', '/'),
    ('execution_logs', '/job_log_all_list'),
    ('task_form', '/cron_add'),
    ('tags', '/rbac/tags'),
    ('groups', '/rbac/groups'),
    ('users', '/rbac/users'),
    ('registration_review', '/rbac/registration_review'),
    ('audit_logs', '/rbac/audit-logs'),
    ('operation_log', '/operation_log_list'),
    ('api_token', '/rbac/api_token'),
    ('change_password', '/rbac/password'),
    ('groups_form', '/rbac/groups/add'),
]
# Read against the production templates, not inferred from route names.
PAGE_IDENTITIES = {
    'dashboard': ('cp-page-dashboard', '任务中心'),
    'execution_logs': ('cp-page-exec-logs', '执行记录'),
    'task_form': ('cp-page-task-form', '新建定时任务'),
    'tags': ('cp-page-tags', '标签管理'),
    'groups': ('cp-page-groups', '业务组'),
    'users': ('cp-page-users', '用户管理'),
    'registration_review': ('cp-page-reg-review', '注册审批'),
    'audit_logs': ('cp-page-audit', '访问审计'),
    'operation_log': ('cp-page-oplog', '变更记录'),
    'api_token': ('cp-page-api-token', 'API Token'),
    'change_password': ('cp-page-pw', '修改密码'),
    'groups_form': ('cp-page-group-form', '新建业务组'),
}


def read_password():
    password = os.environ.get('CRONPILOT_PASS', '')
    if password:
        return password
    config = configparser.ConfigParser()
    config.read(str(Path(__file__).resolve().parents[1] / 'conf.ini'))
    return config.get('default', 'login_pwd', fallback='changeme')


def login(page, base_url, username=None, password=''):
    """Use an explicit business admin for the complete page matrix; never grant roles."""
    username = username or os.environ.get('CRONPILOT_USER', 'admin')
    response = page.goto(base_url + '/rbac/login')
    if response is None or response.status != 200:
        raise ValueError('visual_login_page_status')
    page.fill('input[name="username"]', username)
    page.fill('input[name="password"]', password or read_password())
    page.click('button[type="submit"], input[type="submit"]')
    page.wait_for_url(lambda url: urlsplit(str(url)).path != '/rbac/login', timeout=5000)
    identity = page.locator('.cp-topbar-username')
    identity.wait_for(state='visible')
    if identity.inner_text().strip() != username:
        raise ValueError('visual_login_identity')


def verify_page(page, base_url, slug, path):
    response = page.goto(base_url + path, wait_until='networkidle', timeout=10000)
    if response is None or response.status != 200:
        raise ValueError('visual_page_status:' + slug)
    actual, base = urlsplit(page.url), urlsplit(base_url)
    allowed_paths = {'/', '/cron_list'} if path == '/' else {path}
    if (actual.scheme, actual.netloc) != (base.scheme, base.netloc) or actual.path not in allowed_paths:
        raise ValueError('visual_page_url:' + slug)
    scope, heading = PAGE_IDENTITIES[slug]
    page.locator('main.' + scope).wait_for(state='visible', timeout=5000)
    title = page.locator('main.' + scope + ' h1').inner_text().strip()
    # Approval headings may append their current pending count.
    if not (title == heading or (slug == 'registration_review' and title.startswith(heading + ' '))):
        raise ValueError('visual_page_heading:' + slug)
