"""Owned loopback HTTP factory; memory DB and scheduler substitutes only."""
import hashlib
import json
import secrets
import tempfile
import threading
from contextlib import ExitStack, contextmanager
from pathlib import Path
from unittest.mock import patch

from scripts.api_gates.common import ROOT


@contextmanager
def service():
    import configs

    with tempfile.TemporaryDirectory(prefix='cp-api-http-') as folder, ExitStack() as stack:
        text = (ROOT / 'conf.ci.ini').read_text().replace('api_access_token=', 'api_access_token=owned-required')
        Path(folder, 'conf.ini').write_text(text)
        stack.enter_context(patch.object(configs, '_proj_root', folder))
        from config import TestingConfig
        from scripts.smoke_routes import _SMOKE_ACTIVE, _make_test_app

        stack.enter_context(patch.object(TestingConfig, 'init_app', lambda app: None))
        app, db = stack.enter_context(_make_test_app())
        app.config.update(SERVER_NAME=None, SECRET_KEY=secrets.token_hex(32), CSRF_BYPASS_IN_TESTING=False)
        from app import api as api_package
        stack.enter_context(patch.object(api_package, '_SCOPE_CACHE', {}))
        for name in ('register_cron_job',):
            stack.enter_context(patch('app.services.cron_service.' + name))
        stack.enter_context(patch('app.services.cron_status_apply.apply_status', return_value='owned scheduler substitute'))
        stack.enter_context(patch('app.services.url_security._resolve_host_ips', return_value={'93.184.216.34'}))
        from datas.model.cron_infos import CronInfos
        from datas.model.job_log import JobLog
        from datas.model.rbac_user import RbacUser
        from datas.model.resource_group import ResourceGroup
        from datas.model.task_group import TaskGroup
        from datas.model.user_group import UserGroup

        tokens = {}
        password = secrets.token_urlsafe(20)
        with app.app_context():
            for group_id in (1, 2):
                db.session.add(ResourceGroup(id=group_id, name='owned-group-' + str(group_id)))
            for role in ('operator', 'viewer', 'admin'):
                token = secrets.token_urlsafe(24)
                tokens[role] = token
                u = RbacUser(username='owned-' + role, role=role, is_active=1, auth_version=1,
                             api_token=token, nickname='Owned', email='owned@example.invalid', job_title='tech')
                u.set_password(password)
                db.session.add(u)
                db.session.flush()
                db.session.add(UserGroup(user_id=u.id, group_id=1))
            for ident, name, group in ((1, 'owned-task', 1), (2, 'outside-task', 2)):
                db.session.add(CronInfos(id=ident, task_name=name, task_keyword='owned',
                                        req_url='https://example.org/task', req_method='GET',
                                        minute='*', status=0, scope_type='GROUP'))
                db.session.add(TaskGroup(task_id=ident, group_id=group))
                db.session.add(JobLog(trace_id='trace-' + str(ident), cron_info_id=ident, status='success', content='owned'))
            db.session.commit()

        def snapshot():
            # All mapped tables including credentials; only deny-audit may change on rejection.
            from sqlalchemy import select
            result = {}
            for table in db.metadata.sorted_tables:
                if table.name == 'rbac_audit_logs':
                    continue
                rows = sorted(repr(tuple(row)) for row in db.session.execute(select(table)))
                result[table.name] = hashlib.sha256(json.dumps(rows).encode()).hexdigest()
            return result

        observations = []
        from flask import g, request

        @app.before_request
        def before():
            g.gate_snapshot = snapshot()

        @app.after_request
        def after(response):
            previous = g.gate_snapshot
            current = snapshot()
            observations.append({'method': request.method, 'path': request.path,
                                 'status': response.status_code,
                                 'changed_tables': sorted(k for k in current if current[k] != previous[k])})
            return response

        from werkzeug.serving import WSGIRequestHandler, make_server

        class QuietHandler(WSGIRequestHandler):
            def log_request(self, *args, **kwargs):
                pass

        server = make_server('127.0.0.1', 0, app, threaded=False, request_handler=QuietHandler)
        stack.callback(server.server_close)
        smoke_active = _SMOKE_ACTIVE.get()

        def serve_owned():
            token = _SMOKE_ACTIVE.set(smoke_active)
            try:
                server.serve_forever()
            finally:
                _SMOKE_ACTIVE.reset(token)

        thread = threading.Thread(target=serve_owned, daemon=True)
        thread.start()
        try:
            yield app, 'http://127.0.0.1:' + str(server.server_port), tokens, password, observations
        finally:
            server.shutdown()
            thread.join(timeout=5)
            if thread.is_alive():
                raise RuntimeError('owned_http_shutdown_failed')
