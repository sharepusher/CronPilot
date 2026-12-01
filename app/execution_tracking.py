"""Local execution correlation; scheduled fire time remains executor-owned."""
import logging
import re
import uuid
from contextlib import contextmanager
from contextvars import ContextVar

from flask import g, has_request_context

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
from app.metrics import _ctx_enqueue_time
from app.request_tracking import UUID_PATTERN

_active = ContextVar('execution_tracking_active', default=False)
_logger = logging.getLogger('cronpilot.execution')


def _valid_id(value):
    return (isinstance(value, str) and re.fullmatch(UUID_PATTERN, value) is not None
            and value != '00000000-0000-0000-0000-000000000000')


@contextmanager
def execution_scope(*, inherit_http=False, trigger_source='schedule', cron_id=None):
    """Adopt only a manual HTTP root; restore every local value on every exit."""
    request_id = getattr(g, 'request_id', None) if (
        inherit_http and trigger_source == 'manual' and has_request_context()) else None
    if _valid_id(request_id):
        request_id = request_id.lower()
        source = getattr(g, 'request_id_source', None) or _ctx_request_id_source.get() or 'server'
    else:
        request_id = str(uuid.uuid4())
        source = 'server' if trigger_source == 'manual' else 'scheduler'
    values = (
        (_ctx_request_id, request_id), (_ctx_request_id_source, source),
        (_ctx_trace_id, request_id), (_ctx_execution_trace_id, ''),
        (_ctx_cron_id, str(cron_id) if cron_id is not None else ''),
        (_ctx_task_name, ''), (_ctx_duration_ms, -1), (_ctx_status, ''),
        (_ctx_enqueue_time, 0.0), (_active, True),
    )
    tokens = []
    try:
        for variable, value in values:
            tokens.append((variable, variable.set(value)))
        yield request_id
    except Exception:
        # Executor-level exception logging runs after this scope has unwound.
        # Record here as well, while configuration/lock failures still have T.
        try:
            _logger.exception('execution scope failed', extra={'event': 'execution.scope_failed'})
        except Exception:
            report_logging_failure()
        raise
    finally:
        for variable, token in reversed(tokens):
            variable.reset(token)


def trigger_headers():
    """Explicit trigger transport only; unwrapped legacy test calls have no root."""
    headers = {'user-agent': 'CronPilot'}
    if _active.get():
        request_id = _ctx_request_id.get()
        if not _valid_id(request_id):
            raise RuntimeError('execution correlation scope is invalid')
        headers['X-Request-Id'] = request_id
    return headers
