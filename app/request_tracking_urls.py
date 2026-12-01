"""Explicit navigation transport and copies of business-only request mappings."""
import logging
import re
from urllib.parse import parse_qsl, unquote, unquote_plus, urlencode, urljoin, urlsplit, urlunsplit

from flask import current_app, request
from werkzeug.exceptions import HTTPException

from app.logging_config import report_logging_failure
from app.request_tracking import EXEMPT_ENDPOINTS, UUID_PATTERN

TRACE_KEY = '_cp_trace'
FORM_NEW_KEY = '_cp_form_new'
DIAGNOSTIC_KEYS = frozenset({TRACE_KEY, FORM_NEW_KEY})
_LOGGER = logging.getLogger(__name__)


def business_args():
    values = request.args.copy()
    for key in DIAGNOSTIC_KEYS:
        values.poplist(key)
    return values


def business_values():
    # CombinedMultiDict.copy preserves args-first and GET/body semantics.
    values = request.values.copy()
    for key in DIAGNOSTIC_KEYS:
        values.poplist(key)
    return values


def strip_trace_url(url):
    """Remove only the top-level carrier. This does not authorize a redirect."""
    parts = urlsplit(url)
    # Decode keys only: unrelated values, nested URLs and even invalid UTF-8
    # must not be changed merely to remove a diagnostic carrier.
    pairs = parts.query.split('&')
    kept = [pair for pair in pairs if unquote_plus(pair.partition('=')[0]) not in DIAGNOSTIC_KEYS]
    if len(kept) == len(pairs):
        return url
    return urlunsplit(parts._replace(query='&'.join(kept)))


def _origin(parts):
    if parts.scheme.lower() not in ('http', 'https') or not parts.hostname:
        raise ValueError('invalid origin')
    if parts.username is not None or parts.password is not None:
        raise ValueError('userinfo forbidden')
    return (parts.scheme.lower(), parts.hostname.lower(),
            parts.port if parts.port is not None else (443 if parts.scheme.lower() == 'https' else 80))


def trace_url(url, request_id, *, method='GET', signed=False):
    """Opt-in only; never generate an ID or rewrite signed/exempt/external URLs.

    The caller owns the signed flag and the decision that this is a continuation.
    Returning the original URL means correlation was not attached.
    """
    def unchanged(reason):
        try:
            _LOGGER.debug('request.navigation_not_attached reason=%s', reason)
        except Exception:
            report_logging_failure()
        return url

    if signed:
        return unchanged('signed')
    if (not isinstance(request_id, str) or not re.fullmatch(UUID_PATTERN, request_id)
            or request_id == '00000000-0000-0000-0000-000000000000'):
        return unchanged('invalid_id')
    if (not isinstance(url, str) or not url or url.startswith('//')
            or '\\' in url or any(ord(c) <= 32 or ord(c) == 127 for c in url)):
        return unchanged('ambiguous_url')
    try:
        original = urlsplit(url)
        if original.username is not None or original.password is not None:
            return unchanged('userinfo')
        target = urlsplit(urljoin(request.base_url, url))
        if _origin(target) != _origin(urlsplit(request.host_url)):
            return unchanged('external_origin')
        path = unquote(target.path)
        if path.startswith('//') or '\\' in path or any(ord(c) < 32 or ord(c) == 127 for c in path):
            return unchanged('ambiguous_path')
        prefix = request.script_root
        if prefix:
            if not path.startswith(prefix + '/'):
                return unchanged('outside_mount')
            path = path[len(prefix):]
        endpoint, _ = current_app.url_map.bind_to_environ(request.environ).match(path, method=method)
        if endpoint in EXEMPT_ENDPOINTS:
            return unchanged('exempt')
        pairs = [(key, value) for key, value in parse_qsl(target.query, keep_blank_values=True, errors='strict')
                 if key != TRACE_KEY]
        pairs.append((TRACE_KEY, request_id.lower()))
        # Emit a rooted, same-origin URL; this avoids a second relative resolution.
        return urlunsplit(('', '', target.path, urlencode(pairs), target.fragment))
    except (ValueError, HTTPException):
        return unchanged('invalid_target')
