"""Cause-specific evidence checks across B6a/b/c; original bytes never mutate."""
import copy
import json
import sys
import tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'scripts'))
import verify_request_id_management_browser as production

HERE=Path(__file__).resolve().parent
results=[{'positive':production.verify(HERE/(p+'-browser'),p)} for p in ('a','b','c')]
cases=[('a','disable_result_missing'),('a','disable_not_persisted'),('a','native_carrier_mismatch'),
       ('a','response_id_mismatch'),('a','completion_event_mismatch'),('b','review_internal_loop_mismatch'),
       ('c','delete_chain_broken'),('c','delete_not_persisted'),('c','query_callers_missing'),
       ('c','tag_result_carrier_mismatch'),('c','action_header_mismatch'),('c','independent_actions_reused_id'),
       ('c','tag_business_failure')]
def rejection(fn,path,phase,reason):
    try:fn(path,phase)
    except ValueError as e:
        if str(e)!=reason:raise RuntimeError('unrelated_error:'+type(e).__name__) from e
    else:raise RuntimeError('negative_control_accepted')
for phase,reason in cases:
    source=HERE/(phase+'-browser')
    rows=[json.loads(s) for s in (source/'http.jsonl').read_text().splitlines()]
    changed=copy.deepcopy(rows);events=(source/'request-events.jsonl').read_text()
    if phase=='a':
        post=next(r for r in changed if r['method']=='POST' and r['path']=='/rbac/users/set_active')
        final=next(r for r in changed if r['method']=='GET' and r['id']==post['id'])
        if reason=='disable_result_missing':changed.remove(final)
        elif reason=='disable_not_persisted':final['states']['users']['b6-target']=1
        elif reason=='native_carrier_mismatch':post['navigation_ids']=[]
        elif reason=='response_id_mismatch':post['response_id']='WRONG'
        else:events=''
    elif phase=='b':
        for r in changed:r['review_calls']=[]
    else:
        deletes=[r for r in changed if r['path']=='/rbac/tags/delete']
        queries=[r for r in changed if r.get('partial')]
        view=next(r for r in changed if r['path']=='/rbac/tags/tasks')
        if reason=='delete_chain_broken':deletes[1]['id']='DIFFERENT'
        elif reason=='delete_not_persisted':changed[-1]['states']['tags'].append('B6-linked')
        elif reason=='query_callers_missing':changed.remove(queries[-1])
        elif reason=='tag_result_carrier_mismatch':
            root=next(r for r in changed if r['path']=='/rbac/tags/create')
            next(r for r in changed if r['method']=='GET' and r['id']==root['id'])['navigation_ids']=[]
        elif reason=='action_header_mismatch':view['incoming_id']=None
        elif reason=='independent_actions_reused_id':queries[1]['id']=queries[0]['id']
        else:view['errcode']=1
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp);(p/'http.jsonl').write_text('\n'.join(json.dumps(r) for r in changed));(p/'request-events.jsonl').write_text(events)
        rejection(production.verify,p,phase,reason)
        results.append({'negative':reason,'phase':phase,'status':'rejected_exact_cause'})
        if reason=='action_header_mismatch':
            namespace={'__name__':'b6_mutant','__file__':production.__file__}
            text=Path(production.__file__).read_text()
            target='require(root["incoming_id"] == root["id"], "action_header_mismatch")'
            if text.count(target)!=1:raise RuntimeError('mutation_target_not_unique')
            exec(compile(text.replace(target,'pass'),'<disabled-header-check>','exec'),namespace)
            try:rejection(namespace['verify'],p,phase,reason)
            except RuntimeError as e:
                if str(e)!='negative_control_accepted':raise
                results.append({'disabled_target_check':'detected','status':'PASS'})
            else:raise RuntimeError('mutation_not_detected')
            (p/'http.jsonl').write_text('{broken')
            try:rejection(production.verify,p,phase,reason)
            except RuntimeError as e:
                if str(e)!='unrelated_error:JSONDecodeError':raise
                results.append({'unrelated_error':'ERROR_not_target_PASS','status':'PASS'})
            else:raise RuntimeError('unrelated_exception_misclassified')
print(json.dumps(results,indent=2))
