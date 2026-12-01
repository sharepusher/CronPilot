"""HTTP correlation only; business IDs and retry semantics are deliberately separate."""
import logging
import re
import time
import uuid

from flask import g, request
from werkzeug.datastructures import Headers, ResponseCacheControl
from werkzeug.http import parse_cache_control_header

from app.logging_config import (
    _ctx_cron_id,
    _ctx_duration_ms,
    _ctx_execution_trace_id,
    _ctx_request_id,
    _ctx_request_id_source,
    _ctx_status,
    _ctx_task_name,
    _ctx_trace_id,
    report_logging_failure,
)
from app.metrics import _ctx_enqueue_time, _ctx_scheduled_run_time

UUID_PATTERN = r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}'
EXEMPT_ENDPOINTS = frozenset({
    'static', 'docs.index', 'docs.serve', 'api.test', 'metrics',
    'openapi.docs', 'openapi.spec', 'openapi.swagger_ui_oauth_redirect',
})
_STATE_KEY = 'cronpilot.request_tracking'
_MISSING = object()
_LOGGER = logging.getLogger('cronpilot.request')


def resolve_request_id(headers, args):
    """Return (canonical ID, source, safe reason); reject ambiguity as a whole."""
    values = [headers.getlist('X-Request-Id'), args.getlist('_cp_trace')]
    reasons = set()
    normalized = []
    for items in values:
        if len(items) > 1 or any(',' in item for item in items):
            reasons.add('multiple')
        if not items:
            normalized.append(None)
            continue
        value = items[0]
        if len(value) != 36:
            reasons.add('length')
        elif not re.fullmatch(UUID_PATTERN, value):
            reasons.add('format')
        elif value == '00000000-0000-0000-0000-000000000000':
            reasons.add('nil')
        normalized.append(value.lower())
    for reason in ('multiple', 'length', 'format', 'nil'):
        if reason in reasons:
            return str(uuid.uuid4()), 'server', 'invalid_' + reason
    header, navigation = normalized
    if header and navigation and header != navigation:
        return str(uuid.uuid4()), 'server', 'invalid_conflict'
    if header:
        return header, 'header', None
    if navigation:
        return navigation, 'navigation', None
    return str(uuid.uuid4()), 'server', 'missing'


def _scope_values(request_id=None, source=None):
    return (
        (_ctx_request_id, request_id or ''), (_ctx_request_id_source, source or ''),
        (_ctx_trace_id, request_id or ''), (_ctx_execution_trace_id, ''),
        (_ctx_cron_id, ''), (_ctx_task_name, ''), (_ctx_duration_ms, -1),
        (_ctx_status, ''), (_ctx_enqueue_time, 0.0), (_ctx_scheduled_run_time, None),
    )


def _enter_scope(values):
    return [(variable, variable.set(value)) for variable, value in values]


def _restore(tokens):
    for variable, token in reversed(tokens):
        variable.reset(token)


def _owned_state():
    state = request.environ.get(_STATE_KEY)
    if state and state['owner'] is request._get_current_object():
        return state
    return None


def register_request_tracking(app):
    """Register before auth/blueprints so even early error responses are correlated."""
    @app.before_request
    def begin_request_tracking():
        if _owned_state() is not None:
            return
        started = time.perf_counter()
        tracked = request.endpoint not in EXEMPT_ENDPOINTS
        rid, source, reason = resolve_request_id(request.headers, request.args) if tracked else (
            None, None, None,
        )
        state = {
            'owner': request._get_current_object(), 'tracked': tracked,
            'id': rid, 'source': source, 'reason': reason, 'started': started,
            'method': request.method if re.fullmatch(r'[A-Z]{1,32}', request.method) else 'OTHER',
            'endpoint': request.endpoint or 'unmatched', 'closed': False,
            'parent_state': request.environ.get(_STATE_KEY),
            'aliases': {key: getattr(g, key, _MISSING) for key in ('request_id', 'trace_id')},
            'tokens': _enter_scope(_scope_values(rid, source)),
        }
        request.environ[_STATE_KEY] = state
        g.request_id = rid
        g.trace_id = rid

    @app.teardown_request
    def end_request_tracking(error):
        state = _owned_state()
        if not state or state['closed']:
            return
        state['closed'] = True
        _restore(state['tokens'])
        for key, previous in state['aliases'].items():
            if previous is _MISSING:
                g.pop(key, None)
            else:
                setattr(g, key, previous)
        # An internal subrequest can reuse the very same WSGI environ. Restore
        # its parent's state as well, or the outer teardown loses its tokens.
        if state['parent_state'] is not None:
            request.environ[_STATE_KEY] = state['parent_state']

    app.wsgi_app = _wrap_wsgi(app.wsgi_app)

    if hasattr(app, 'spec_processor'):
        app.spec_processor(_document_request_tracking)


def _tracked_headers(headers, request_id):
    """Copy protocol headers without collapsing Set-Cookie or other repeated fields."""
    outgoing = Headers(headers)
    outgoing['X-Request-Id'] = request_id
    cache = parse_cache_control_header(
        ', '.join(outgoing.getlist('Cache-Control')), cls=ResponseCacheControl,
    )
    cache.public = False
    cache.private = True
    cache.no_store = True
    outgoing['Cache-Control'] = cache.to_header()
    return outgoing.to_wsgi_list()


def _log_completed_request(snapshot, status_code, elapsed):
    # Flask may already have popped its request context. Recreate only logging
    # fields, then restore the caller's context, including a possible outer job.
    tokens = _enter_scope(_scope_values(snapshot['id'], snapshot['source']))
    try:
        _LOGGER.info(
            'request.completed method=%s endpoint=%s status_code=%s '
            'http_duration_ms=%s request_id_source=%s request_id_reason=%s',
            snapshot['method'], snapshot['endpoint'], status_code, elapsed,
            snapshot['source'], snapshot['reason'],
            extra={'event': 'request.completed', 'method': snapshot['method'],
                   'endpoint': snapshot['endpoint'], 'status_code': status_code,
                   'http_duration_ms': elapsed, 'request_id_reason': snapshot['reason']},
        )
    except Exception:
        report_logging_failure()
    finally:
        _restore(tokens)


def _wrap_wsgi(wsgi_app):
    """Observe Flask's accepted headers, not body consumption or network delivery."""
    def tracking_wsgi(environ, start_response):
        completed = None

        def tracked_start_response(status, headers, exc_info=None):
            nonlocal completed
            state = environ.get(_STATE_KEY)
            if not state or not state['tracked']:
                return start_response(status, headers, exc_info)
            outgoing = _tracked_headers(headers, state['id'])
            write = start_response(status, outgoing, exc_info)
            # Only accepted headers count. WSGI may replace buffered headers
            # using exc_info; retain the last accepted result for this call.
            snapshot = {key: state[key] for key in (
                'id', 'source', 'reason', 'method', 'endpoint', 'started',
            )}
            elapsed = round(max(0, time.perf_counter() - snapshot['started']) * 1000, 3)
            completed = snapshot, int(status.split(' ', 1)[0]), elapsed
            return write

        body = wsgi_app(environ, tracked_start_response)
        if completed is not None:
            _log_completed_request(*completed)
        # Do not inspect, consume or wrap the response iterable. Its close and
        # streaming-context lifetime remain owned by Flask and the WSGI server.
        return body

    return tracking_wsgi


def _document_request_tracking(spec):
    """Annotate existing business operations, preserving bodies/status schemas."""
    schema = {'type': 'string', 'format': 'uuid', 'pattern': '^' + UUID_PATTERN + '$',
              'minLength': 36, 'maxLength': 36}
    description = (
        'Optional correlation UUID (not authentication or idempotency). Valid IDs are '
        'normalized to lowercase. Missing, invalid or conflicting carriers create a new '
        'correlation fragment without changing the business response status or body.'
    )
    for path, operations in spec.get('paths', {}).items():
        if not path.startswith('/api/') or path == '/api/test':
            continue
        for method, operation in operations.items():
            if method not in {'get', 'post', 'put', 'patch', 'delete', 'head', 'options'}:
                continue
            parameters = operation.setdefault('parameters', [])
            if not any(p.get('in') == 'header' and p.get('name', '').lower() == 'x-request-id'
                       for p in parameters):
                parameters.append({'in': 'header', 'name': 'X-Request-Id', 'required': False,
                                   'schema': dict(schema), 'description': description})
            for response in operation.get('responses', {}).values():
                response.setdefault('headers', {})['X-Request-Id'] = {
                    'schema': dict(schema), 'description': 'Effective correlation UUID.',
                }
    return spec
