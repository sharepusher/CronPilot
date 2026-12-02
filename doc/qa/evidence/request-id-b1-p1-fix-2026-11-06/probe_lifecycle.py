"""P1 corrected-behavior verification, using the original review scenarios: no factory, database, scheduler or network."""
import io
import json
import logging
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from flask import Flask, request_finished
from flask.sessions import SecureCookieSessionInterface
from app.logging_config import _ContextInjectFilter, _CronPilotJsonFormatter, _ctx_request_id
from app.request_tracking import register_request_tracking

T = '4ba91ec2-46e3-4622-b727-d016bdc9c38c'
logger = logging.getLogger('cronpilot.request')
previous = logger.handlers[:], logger.level, logger.propagate
results = []

class OneShotSaveFailure(SecureCookieSessionInterface):
    def __init__(self):
        self.calls = 0
    def save_session(self, app, session, response):
        self.calls += 1
        if self.calls == 1:
            raise RuntimeError('review synthetic save_session failure')
        return super().save_session(app, session, response)

try:
    for scenario in ('ordinary', 'session-save-fails-once', 'request-finished-mutates-status'):
        app = Flask('b1-review-' + scenario, static_folder=None)
        app.config.update(SECRET_KEY='isolated-review-key', PROPAGATE_EXCEPTIONS=False)
        app.logger.handlers = [logging.NullHandler()]
        app.logger.propagate = False
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.addFilter(_ContextInjectFilter())
        handler.setFormatter(_CronPilotJsonFormatter('%(asctime)s %(levelname)s %(name)s %(message)s'))
        logger.handlers = [handler]
        logger.propagate = False
        logger.setLevel(logging.INFO)
        register_request_tracking(app)
        app.add_url_rule('/probe', 'probe', lambda: ('same-body', 200))
        if scenario == 'session-save-fails-once':
            app.session_interface = OneShotSaveFailure()
        if scenario == 'request-finished-mutates-status':
            def modify_response(sender, response, **kwargs):
                response.status_code = 503
            request_finished.connect(modify_response, sender=app, weak=False)
        response = app.test_client().get('/probe', headers={'X-Request-Id': T})
        summaries = [json.loads(line) for line in stream.getvalue().splitlines()]
        row = {'scenario': scenario, 'actual_status': response.status_code,
               'response_request_id': response.headers.get('X-Request-Id'),
               'cache_control': response.headers.get('Cache-Control'),
               'summary_count': len(summaries),
               'summary_statuses': [record.get('status_code') for record in summaries],
               'context_restored': _ctx_request_id.get() == ''}
        results.append(row)
        if scenario == 'session-save-fails-once':
            assert row['actual_status'] == 500
            assert row['response_request_id'] == T
            assert row['summary_statuses'] == [row['actual_status']]
        elif scenario == 'request-finished-mutates-status':
            assert row['actual_status'] == 503 and row['summary_statuses'] == [row['actual_status']]
        else:
            assert row['actual_status'] == 200 and row['response_request_id'] == T
finally:
    logger.handlers, level, logger.propagate = previous
    logger.setLevel(level)
OUT = Path(__file__).resolve().parent
(OUT/'lifecycle-after-p1.json').write_text(json.dumps(results, ensure_ascii=False, indent=2)+'\n')
print(json.dumps(results, ensure_ascii=False, indent=2))
