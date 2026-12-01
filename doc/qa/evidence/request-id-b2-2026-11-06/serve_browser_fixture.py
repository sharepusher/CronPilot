"""Reproducible browser fixture: memory DB, real auth, no outbound/scheduler."""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

from werkzeug.serving import make_server

from tests.test_request_tracking_urls_integration import TestB2Integration

TestB2Integration.setUpClass()
app = TestB2Integration.app
try:
    from app import db
    from datas.model.rbac_user import RbacUser
    with app.app_context():
        for role in ('operator', 'viewer'):
            user = RbacUser(username='b2-' + role, role=role, is_active=1, auth_version=1,
                            email=role + '@example.invalid', nickname=role, job_title='tech')
            user.set_password(os.environ.get('B2_FIXTURE_PASSWORD', 'b2-isolated-browser'))
            db.session.add(user)
        db.session.commit()
    print('B2_BROWSER_FIXTURE_READY memory-only real-auth scheduler-disabled', flush=True)
    make_server('127.0.0.1', 50993, app).serve_forever()
finally:
    TestB2Integration.tearDownClass()
