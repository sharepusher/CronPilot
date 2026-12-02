"""Explicit form contexts and authentication continuations, never session-wide IDs."""
import uuid
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from flask import g, has_request_context, request

from app.request_tracking_urls import FORM_NEW_KEY, strip_trace_url, trace_url

FORM_ENDPOINTS = frozenset({
    'main.cron_add', 'main.cron_edit', 'main.cron_retire',
    'rbac.registration_approve', 'rbac.registration_reject',
    'rbac.users_set_active', 'rbac.users_reset_password', 'rbac.users_reset_token', 'rbac.api_token_reset',
    'rbac.users_add', 'rbac.users_edit', 'rbac.groups_add', 'rbac.groups_edit',
    'rbac.login', 'rbac.register', 'rbac.change_password', 'rbac.edit_profile', 'rbac.complete_profile',
})
EDIT_ENDPOINTS = frozenset({'main.cron_edit', 'rbac.users_edit'})


def auth_result_url(target, *, completed=False):
    """Wrap an explicit auth navigation; lack of diagnostics cannot fail business work."""
    rid = getattr(g, 'request_id', None) if has_request_context() else None
    if not rid:
        return target
    result = trace_url(target, rid)
    if not completed:
        return result
    parts = urlsplit(result)
    if parts.path in (request.script_root + '/rbac/login', request.script_root + '/rbac/profile'):
        pairs = [(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
                 if key != FORM_NEW_KEY]
        # Only mark a target actually accepted by the same-origin URL helper.
        if ('_cp_trace', rid) in pairs:
            pairs.append((FORM_NEW_KEY, '1'))
            result = urlunsplit(parts._replace(query=urlencode(pairs)))
    return result


def form_result_url(target):
    """Only explicit form senders; do not activate shared B5/B6 callers."""
    explicit = (request.method == 'GET' or request.headers.get('X-Request-Id')
                or request.args.getlist('_cp_trace'))
    if target and request.endpoint in FORM_ENDPOINTS and explicit:
        return trace_url(target, getattr(g, 'request_id', None))
    return target


def register_request_trace_forms(app):
    @app.context_processor
    def request_trace_form_context():
        def fresh(key):
            cache = request.environ.setdefault('cronpilot.form_seeds', {})
            if key not in cache:
                cache[key] = str(uuid.uuid4())
            return cache[key]

        def logout(key='logout'):
            if not getattr(g, 'request_id', None):
                return None
            rid = fresh('logout:' + key)
            return {'id': rid, 'action': trace_url('/rbac/logout', rid, method='POST')}

        seed = None
        if request.endpoint in FORM_ENDPOINTS and request.method in ('GET', 'POST'):
            request_id = getattr(g, 'request_id', None)
            if request_id:
                # A native terminal result GET belongs to T, while the next
                # independent edit form needs U. Reuse existing outcome semantics.
                completed = (request.method == 'GET' and request.endpoint in EDIT_ENDPOINTS
                             and request.args.get('outcome') in ('no_change', 'already_applied'))
                completed = completed or (
                    request.method == 'GET' and request.endpoint in ('rbac.login', 'rbac.edit_profile')
                    and request.args.getlist(FORM_NEW_KEY) == ['1'])
                completed = completed or request.environ.get('cronpilot.form_completed') is True
                if completed:
                    request_id = fresh('next_form')
                seed = {'id': request_id}
        def action(target):
            return trace_url(strip_trace_url(target), seed['id'], method='POST') if seed else target
        return {'cp_trace_form': seed, 'cp_trace_action': action, 'cp_trace_result': form_result_url,
                'cp_trace_logout': logout}
