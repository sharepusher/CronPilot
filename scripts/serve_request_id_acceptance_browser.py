#!/usr/bin/env python3
"""CUA-only owned browser fixture; inherits memory/connection/auth guards from governance."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--port', type=int, default=0)
    args = parser.parse_args()
    import app as project
    from scripts.test_preflight import inspect_environment
    from scripts.verify_test_governance_b2 import serve

    original_factory = project.create_app
    environment = inspect_environment(ROOT)

    def create_app(name):
        from flask import request, session
        app = original_factory(name)
        (args.output_dir / 'source.json').write_text(json.dumps(environment, indent=2) + '\n')

        @app.after_request
        def actor(response):
            request.environ['b8.actor'] = session.get('username')
            request.environ['b8.role'] = session.get('role')
            return response

        original_wsgi = app.wsgi_app

        def observe(environ, start_response):
            row = {'path': environ.get('PATH_INFO'), 'method': environ.get('REQUEST_METHOD'),
                   'incoming_id': environ.get('HTTP_X_REQUEST_ID'),
                   'navigation_ids': parse_qs(environ.get('QUERY_STRING', '')).get('_cp_trace', [])}

            def accept(status, headers, exc_info=None):
                row['status'] = int(status.split(' ', 1)[0])
                row['request_id'] = dict(headers).get('X-Request-Id')
                return start_response(status, headers, exc_info)

            body = original_wsgi(environ, accept)
            chunks = []
            try:
                for chunk in body:
                    chunks.append(chunk)
                    yield chunk
            finally:
                if hasattr(body, 'close'):
                    body.close()
                row.update(actor=environ.get('b8.actor'), role=environ.get('b8.role'))
                html = b''.join(chunks).decode('utf-8', errors='replace')
                row['body_sha256'] = hashlib.sha256(b''.join(chunks)).hexdigest()
                main = re.search(r'<main[^>]*class="([^"]+)"', html)
                row['main_class'] = main.group(1) if main else ''
                heading = re.search(r'<h1[^>]*>(.*?)</h1>', html, re.S)
                row['heading'] = re.sub(r'<[^>]+>', '', heading.group(1)).strip() if heading else ''
                row['permission_reason'] = '权限' in html
                with (args.output_dir / 'http.jsonl').open('a') as stream:
                    stream.write(json.dumps(row) + '\n')
        app.wsgi_app = observe
        return app

    with patch.object(project, 'create_app', side_effect=create_app):
        # The existing serve() refuses nonempty output, registers cleanup before serving,
        # forbids nonmemory connects/outbound, and disables scheduler initialization.
        serve(args.output_dir.resolve(), args.port)
    (args.output_dir / 'source.json').write_text(json.dumps(environment, indent=2) + '\n')


if __name__ == '__main__':
    main()
