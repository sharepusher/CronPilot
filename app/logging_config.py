# -*- coding: utf-8 -*-
"""
Structured JSON logging for CronPilot.

Provides:
  - ContextVar-based fields shared across HTTP requests and scheduler jobs
  - JSON formatter via python-json-logger (pythonjsonlogger)
  - setup_logging() to replace the inline handler block in create_app()

Field contract (every log record):
  timestamp / level / logger / message / filename / lineno / thread
  request_id — validated HTTP correlation UUID (generated UUID4 if absent/invalid)
  request_id_source — header / navigation / server; null outside HTTP scope
  execution_trace_id — execution scope field; scheduler writers are integrated separately
  trace_id    — compatibility alias for HTTP correlation
                or cronpilot_trace_id for scheduler invocations
  cron_id     — numeric cron task id (scheduler jobs only)
  task_name   — human-readable task name (scheduler jobs only)
  duration_ms — wall-clock ms for a completed scheduler invocation
  status      — "ok" | "error" | "timeout" (scheduler jobs only)

Fields absent from context are emitted as JSON null, which ELK / Loki can
filter with an `exists` query.
"""
import copy
import logging
import sys
import time
from contextvars import ContextVar
from logging.handlers import WatchedFileHandler
from threading import Lock

from pythonjsonlogger import jsonlogger

from configs import configs

# ---------------------------------------------------------------------------
# Shared context variables — set per HTTP request or per scheduler invocation.
# ContextVar values are isolated between threads/greenlets. Propagation across
# execution boundaries requires an explicit scope; HTTP teardown restores tokens.
# ---------------------------------------------------------------------------
_ctx_request_id = ContextVar('request_id', default='')
_ctx_request_id_source = ContextVar('request_id_source', default='')
_ctx_execution_trace_id = ContextVar('execution_trace_id', default='')
_ctx_trace_id: ContextVar[str] = ContextVar('trace_id', default='')
_ctx_cron_id: ContextVar[str] = ContextVar('cron_id', default='')
_ctx_task_name: ContextVar[str] = ContextVar('task_name', default='')
_ctx_duration_ms: ContextVar[int] = ContextVar('duration_ms', default=-1)
_ctx_status: ContextVar[str] = ContextVar('status', default='')


class _LevelFilter(logging.Filter):
    """Allow only records at exactly one log level."""

    def __init__(self, level: int) -> None:
        super().__init__()
        self._level = level

    def filter(self, record: logging.LogRecord) -> bool:
        return record.levelno == self._level


class _ContextInjectFilter(logging.Filter):
    """Read ContextVar values and inject them into every LogRecord."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = _ctx_request_id.get() or None
        record.request_id_source = _ctx_request_id_source.get() or None
        record.execution_trace_id = _ctx_execution_trace_id.get() or None
        record.trace_id = _ctx_trace_id.get() or None
        record.cron_id = _ctx_cron_id.get() or None
        record.task_name = _ctx_task_name.get() or None
        duration = _ctx_duration_ms.get()
        record.duration_ms = duration if duration >= 0 else None
        record.status = _ctx_status.get() or None
        return True


class _CronPilotJsonFormatter(jsonlogger.JsonFormatter):
    """Stable-field-order JSON formatter for ELK / Loki ingestion."""

    def formatTime(self, record, datefmt=None):
        import datetime
        ct = datetime.datetime.fromtimestamp(record.created, tz=datetime.timezone.utc)
        if datefmt:
            return ct.strftime(datefmt)
        return ct.isoformat()

    def add_fields(
        self,
        log_record: dict,
        record: logging.LogRecord,
        message_dict: dict,
    ) -> None:
        super().add_fields(log_record, record, message_dict)
        # Rename asctime → timestamp for Loki/ELK conventions
        log_record['timestamp'] = log_record.pop('asctime', None)
        # Rename levelname → level and name → logger for ELK field conventions
        if 'levelname' in log_record:
            log_record['level'] = log_record.pop('levelname')
        if 'name' in log_record:
            log_record['logger'] = log_record.pop('name')
        # Ensure structured keys are always present (null when not set)
        for key in ('request_id', 'request_id_source', 'execution_trace_id',
                    'trace_id', 'cron_id', 'task_name', 'duration_ms', 'status'):
            log_record.setdefault(key, getattr(record, key, None))


_FAILURE_LOCK = Lock()
_last_logging_failure = float('-inf')


def report_logging_failure():
    """Bounded, non-recursive fallback; never expose exception or request content."""
    global _last_logging_failure
    try:
        now = time.monotonic()
        with _FAILURE_LOCK:
            if now - _last_logging_failure < 60:
                return
            _last_logging_failure = now
        sys.stderr.write('CronPilot logging failure; log output may be incomplete.\n')
    except Exception:
        pass


class _SafeWatchedFileHandler(WatchedFileHandler):
    """Append only; external logrotate owns archives. Isolate runtime log faults."""

    def handle(self, record):
        try:
            return super().handle(record)
        except Exception:
            report_logging_failure()
            return False

    def handleError(self, record):
        report_logging_failure()


class _CronPilotTextFormatter(logging.Formatter):
    def format(self, record):
        record = copy.copy(record)
        for key in ('request_id', 'execution_trace_id'):
            setattr(record, key, getattr(record, key, None) or '-')
        return super().format(record)


def setup_logging(app, base_dir: str) -> None:
    """Configure root logger with JSON handlers; wire app.logger to propagate.

    Reads log_level and log_json_enabled from conf.ini ([default] section).
    Defaults: log_level=INFO, log_json_enabled=1.

    Must be called once inside create_app() after config is loaded.
    All module loggers that propagate to root automatically gain file output,
    closing the previous logging blind-spot for getLogger(__name__) callers.
    """
    raw_level = configs('log_level') or 'INFO'
    numeric_level = getattr(logging, raw_level.upper(), logging.INFO)
    json_enabled = (configs('log_json_enabled') or '1') != '0'

    root = logging.getLogger()
    root.setLevel(numeric_level)
    # Only dispose handlers we own; leave independent infrastructure handlers intact.
    for handler in root.handlers[:]:
        if isinstance(handler, _SafeWatchedFileHandler):
            root.removeHandler(handler)
            handler.close()

    fmt_str = (
        '%(asctime)s %(levelname)s %(name)s %(filename)s %(lineno)d %(thread)d %(message)s'
    )
    if json_enabled:
        formatter: logging.Formatter = _CronPilotJsonFormatter(
            fmt_str, datefmt='%Y-%m-%dT%H:%M:%S.%f%z'
        )
    else:
        formatter = _CronPilotTextFormatter(
            '[%(asctime)s][%(filename)s:%(lineno)d][%(levelname)s][%(thread)d] '
            '[request_id=%(request_id)s execution_trace_id=%(execution_trace_id)s] - %(message)s'
        )

    ctx_filter = _ContextInjectFilter()

    info_handler = _SafeWatchedFileHandler(
        '%s/datas/logs/info.log' % base_dir,
        mode='a', encoding='UTF-8', delay=False,
    )
    info_handler.addFilter(_LevelFilter(logging.INFO))
    info_handler.addFilter(ctx_filter)
    info_handler.setFormatter(formatter)

    error_handler = _SafeWatchedFileHandler(
        '%s/datas/logs/error.log' % base_dir,
        mode='a', encoding='UTF-8', delay=False,
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.addFilter(ctx_filter)
    error_handler.setFormatter(formatter)

    root.addHandler(info_handler)
    root.addHandler(error_handler)

    # app.logger propagates to root by default in Flask; clear any local handlers
    # Flask may have added (e.g. default StreamHandler in development).
    app.logger.handlers.clear()
    app.logger.propagate = True
    app.logger.setLevel(logging.DEBUG)
