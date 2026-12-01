"""Safe redirect validation — prevents open redirect via `next` parameter."""

from urllib.parse import unquote, urlencode, urlsplit

from app.request_trace_forms import auth_result_url
from app.request_tracking_urls import strip_trace_url


def safe_next_url(next_url, default='/cron_list'):
    """Return *next_url* only if it is a safe relative path.

    Rejects absolute URLs (``https://evil.com``), protocol-relative URLs
    (``//evil.com``), and ``javascript:`` schemes.  Returns *default* for
    any value that fails the check.
    """
    if (not isinstance(next_url, str) or not next_url or next_url.startswith('//')
            or next_url != next_url.lstrip()
            or '\\' in next_url or any(ord(c) < 32 or ord(c) == 127 for c in next_url)):
        return default
    try:
        parsed = urlsplit(next_url)
        path = unquote(parsed.path)
    except ValueError:
        return default
    if (parsed.scheme or parsed.netloc or path.startswith('//') or '\\' in path
            or any(ord(c) < 32 or ord(c) == 127 for c in path)
            or ':' in path.split('/', 1)[0]):
        return default
    return next_url


def clean_next_url(next_url):
    """Validate first, then drop the old top-level diagnostic carrier only."""
    return strip_trace_url(safe_next_url(next_url))


def login_redirect_url(next_url, **params):
    """Encode the entire safe destination and explicitly continue the auth chain."""
    target = '/rbac/login?' + urlencode([('next', clean_next_url(next_url))] + list(params.items()))
    return auth_result_url(target)
