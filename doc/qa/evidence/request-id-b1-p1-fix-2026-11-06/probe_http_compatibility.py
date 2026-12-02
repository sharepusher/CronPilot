"""B1 compatibility probe; compare response metadata to the frozen B0 observations."""
import importlib
import json
import logging
import os
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
os.environ['TEST_DATABASE_URL'] = 'sqlite:///:memory:'
os.environ['CRONPILOT_SCHEDULER_ENABLED'] = 'false'
logging.getLogger().handlers = [logging.NullHandler()]
import app as project_app
from config import TestingConfig
from sqlalchemy.engine import Engine

TestingConfig.SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
TestingConfig.CRONPILOT_SCHEDULER_ENABLED = False
original_connect = Engine.connect
memory_connections = []
non_memory_attempts = []

def memory_only(engine, *args, **kwargs):
    if engine.url.drivername != 'sqlite' or engine.url.database != ':memory:':
        non_memory_attempts.append(engine.url.drivername)
        raise AssertionError('non-memory DB forbidden')
    memory_connections.append('sqlite-memory')
    return original_connect(engine, *args, **kwargs)

rows=[]
api_operations=[]
headers_to_keep = ['Cache-Control','Vary','Content-Type','X-Request-Id']

def observe(client, method, path, case, **kwargs):
    response = client.open(path, method=method, follow_redirects=False, **kwargs)
    body = response.get_json(silent=True)
    row = {'case':case,'method':method,'path':path,'status':response.status_code,'headers':{k:response.headers.get(k) for k in headers_to_keep},'location':response.headers.get('Location'),'json_keys': sorted(body) if isinstance(body,dict) else None}
    if isinstance(body,dict):
        row['errcode']=body.get('errcode');row['errmsg']=body.get('errmsg')
        if isinstance(body.get('data'),dict):row['data_keys']=sorted(body['data'])
        if isinstance(body.get('result'),dict):row['result_keys']=sorted(body['result'])
        row['json_url']=body.get('url')
    if path == '/api/openapi.json' and isinstance(body,dict):
        for api_path, operations in body.get('paths',{}).items():
            for verb, operation in operations.items():
                if verb.lower() not in {'get','post','put','delete','patch','head','options'}: continue
                api_operations.append({'path':api_path,'method':verb.upper(),'parameters':[{'name':p.get('name'),'in':p.get('in'),'required':p.get('required',False)} for p in operation.get('parameters',[])], 'request_body_required': operation.get('requestBody',{}).get('required',False), 'security': operation.get('security',[])})
    rows.append(row)
    assert response.status_code != 500, (case, path)
    return response

with patch.object(project_app,'setup_logging'), patch.object(project_app.scheduler,'init_app'), patch.object(project_app.scheduler,'start') as starts, patch.object(Engine,'connect',memory_only), patch('requests.sessions.Session.request',side_effect=AssertionError('outbound network forbidden')) as outbound:
    application = project_app.create_app('testing')
    application.config.update(SECRET_KEY='b0-isolated-fixture-not-a-production-secret', CSRF_BYPASS_IN_TESTING=False)
    for path in sorted((ROOT/'datas/model').glob('*.py')):
        importlib.import_module('datas.model.'+path.stem)
    db = project_app.db
    from datas.model.rbac_user import RbacUser
    from datas.model.cron_infos import CronInfos
    from datas.model.tag import Tag
    from datas.model.job_log import JobLog
    from datas.model.task_group import TaskGroup
    from datas.model.resource_group import ResourceGroup
    from datas.model.user_group import UserGroup
    from datas.utils.times import utc_now_hms
    with application.app_context():
        assert db.engine.url.database == ':memory:'
        db.create_all()
        now=utc_now_hms()
        group=ResourceGroup(name='b0-group',create_time=now);db.session.add(group);db.session.flush();group_id=group.id
        users={}
        for name,role in [('b0-admin','admin'),('b0-operator','operator'),('b0-viewer','viewer'),('admin','admin')]:
            user=RbacUser(username=name,password_hash='fixture-no-login-needed',role=role,is_active=1,auth_version=1,email=name+'@example.invalid',job_title='tech',nickname=name,create_time=now)
            db.session.add(user);db.session.flush();users[name]=user.id
            if role!='admin':db.session.add(UserGroup(user_id=user.id,group_id=group.id))
        cron=CronInfos(task_name='b0-fixture',req_url='https://example.invalid/b0',minute='*/5',status=0,scope_type='GLOBAL',created_at=now,updated_at=now)
        db.session.add(cron);db.session.flush();cron_id=cron.id
        log=JobLog(cron_info_id=cron.id,trace_id='b0-execution',status='success',content='fixture',create_time=now,started_at=now,finished_at=now)
        tag=Tag(name='b0-tag',create_time=now,update_time=now);db.session.add_all([log,tag]);db.session.flush();log_id=log.id;tag_id=tag.id
        db.session.commit()
    anonymous=application.test_client()
    for path in ['/rbac/login','/rbac/register','/rbac/forgot_password','/api/openapi.json','/static/js/common-redesign.js','/cron_list','/not-a-b0-route']:
        observe(anonymous,'GET',path,'anonymous')
    observe(anonymous,'HEAD','/rbac/login','head-entry')
    observe(anonymous,'OPTIONS','/cron_run_now','options-entry')
    observe(anonymous,'GET','/cron_run_now','method-not-allowed')
    observe(anonymous,'GET','/api/cron/query','api-current-local-config-query')
    observe(anonymous,'GET',f'/api/cron/detail?id={cron_id}','api-current-local-config-detail')
    observe(anonymous,'POST','/api/cron/status','api-schema-rejection',json={})
    # Unencoded next baseline: preserve this existing behavior without fixing it in B0.
    observe(anonymous,'GET','/rbac/users?username=alice&page=2','existing-next-encoding')
    fixed_id='4ba91ec2-46e3-4622-b727-d016bdc9c38c'
    trace_observations=[]
    from flask import g
    from app.logging_config import _ctx_trace_id
    for headers in [{},{'X-Request-Id':fixed_id},{'X-Request-Id':'not-a-uuid'}]:
        with application.test_request_context('/rbac/login',headers=headers):
            application.preprocess_request()
            trace_observations.append({'input':headers.get('X-Request-Id'), 'g_trace_id':g.trace_id,'context_trace_id':_ctx_trace_id.get()})
    for name,role in [('b0-admin','admin'),('b0-operator','operator'),('b0-viewer','viewer'),('admin','admin')]:
        client=application.test_client()
        with client.session_transaction() as session:
            session.update(is_login=True,username=name,user_id=users[name],role=role,auth_version=1,group_ids=[] if role=='admin' else [group_id],csrf_token='b0-fixture-csrf')
        paths=['/cron_list','/cron_list?partial=1','/cron_add',f'/cron_edit?id={cron_id}',f'/cron_retire?id={cron_id}',f'/task_detail?id={cron_id}',f'/job_log_detail?id={log_id}','/job_log_all_list?partial=1','/operation_log_list?partial=1','/rbac/users','/rbac/users?partial=1','/rbac/groups','/rbac/registration_review','/rbac/tags',f'/rbac/tags/tasks?tag_id={tag_id}','/rbac/audit-logs?partial=1','/rbac/api_token']
        for path in paths:observe(client,'GET',path,name)
        # Only deterministic rejecting POST paths; no task execution, approval or credential mutations.
        observe(client,'POST','/cron_run_now','csrf-denial-'+name,data={'id':cron_id})
        observe(client,'POST','/cron_run_now','missing-task-'+name,data={'id':0,'csrf_token':'b0-fixture-csrf'})
        observe(client,'POST','/cron_del','retired-route-'+name,data={'csrf_token':'b0-fixture-csrf'})
    assert starts.call_count == outbound.call_count == len(non_memory_attempts) == 0
    result={'scope':'Current implementation only; isolated testing app, memory fixtures and role sessions; real current auth/CSRF/view/template behavior; no browser execution. Production/real proxy not represented. No successful business writes requested.', 'fixture_csrf_enabled':True,'non_memory_connections':0,'non_memory_attempts':len(non_memory_attempts),'memory_connection_count':len(memory_connections),'scheduler_start_calls':starts.call_count,'outbound_calls':outbound.call_count,'api_operations':api_operations,'rows':rows,'current_trace_hook_observations':trace_observations}
    (OUT/'http-after-p1.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
baseline = json.loads((OUT.parent/'request-id-b0-2026-11-05/http-baseline.json').read_text())
assert len(baseline['rows']) == len(rows)
for before, after in zip(baseline['rows'], rows):
    for key in ['case','method','path','status','location','json_keys','errcode','errmsg','data_keys','result_keys','json_url']:
        assert before.get(key) == after.get(key), (key, before['case'],before['path'])
    for key in ['Vary','Content-Type']:
        assert before['headers'].get(key) == after['headers'].get(key), (key, before['path'])
assert len(baseline['api_operations']) == len(api_operations)
for after in rows:
    if after['path'] in ('/api/openapi.json', '/static/js/common-redesign.js'):
        assert after['headers']['X-Request-Id'] is None
    else:
        assert after['headers']['X-Request-Id']
        assert 'no-store' in after['headers']['Cache-Control']
for before, after in zip(baseline['api_operations'], api_operations):
    adjusted = dict(after, parameters=[p for p in after['parameters'] if p['name'] != 'X-Request-Id'])
    assert before == adjusted, (before,adjusted)
print(f'PASS: {len(rows)} B0/B1 HTTP observations: status, JSON metadata, navigation, Vary/content-type unchanged; only planned headers/spec metadata differ; no scheduler/outbound/non-memory access')
