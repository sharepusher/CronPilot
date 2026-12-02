"""Attach reviewed method/caller/branch contracts to every browser candidate."""
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
source=json.loads((OUT/'browser-candidates.json').read_text())
contracts=[]
# All 19 actual HTTP dispatch expressions and 7 native submit expressions have explicit targets.
http={
('common-redesign.js',62):('POST','declared form action / button data-action','adopt form T','confirm_required/reactivation keeps T; actual URL or no-navigation result branches; user clear-email confirmation retains ctx','B3/B4'),
('cron-status.js',20):('GET','/cron_status_check','adopt explicitly held status action T','existing manual follow-up branch; no new ID per GET','B5b'),
('cron-status.js',38):('POST','/update_status OR /cron_status_apply','adopt status action T','token selects endpoint; success actual current-page refresh; original manual follow-up semantics retained','B5b'),
('cron-status.js',51):('GET','/cron_status_check','browser reconcile action root T','GET -> explicit apply POST -> actual refresh same T','B5b'),
('task_detail.html',179):('POST','/cron_run_now?id=taskId','browser confirmation action T; raw XHR header','success with r.url follows execution detail; no invented navigation otherwise','B5a'),
('dashboard.html',188):('POST','/cron_run_now','browser confirmation action T','success Toast only, no result GET','B5a'),
('dashboard.html',243):('POST','/cron_retire','browser retirement modal T','field error retain; cancel end; success reload current page same T','B5b'),
('dashboard.html',270):('POST','/cron_reschedule','browser action T','success current-page refresh same T','B5b'),
('dashboard.html',314):('GET','/cron_list?partial=1 (same list URL)','new filter/page action T','partial DOM update; replaceState is local URL update, not HTTP','B6c'),
('tags.html',129):('POST','/rbac/tags/create','modal action T','validation retain; success current-page refresh','B6c'),
('tags.html',160):('GET','/rbac/tags/tasks','independent view-associated-tasks action T','read-only modal, no edit POST','B6c'),
('tags.html',225):('POST','/rbac/tags/update','local dataset edit modal T','no tag_tasks prerequisite; success refresh','B6c'),
('tags.html',257):('POST','/rbac/tags/delete','confirmDelete T passed to doDeleteTag','force=false -> need_confirm -> force=true same T; cancel ends','B6c'),
('operation_log.html',76):('GET','/operation_log_list?partial=1','new filter/page action T','partial DOM update and local history update','B6c'),
('audit_logs.html',76):('GET','/rbac/audit-logs?partial=1','new filter/page action T','partial DOM update and local history update','B6c'),
('execution_logs.html',144):('GET','/job_log_list OR /job_log_all_list?partial=1','new filter/page action T','partial render; empty->nonempty missing table causes actual reload which must keep current T','B6c'),
('registration_review.html',269):('POST','/rbac/registration_review/batch_approve OR batch_reject','batch action T','all_success+url navigates; partial/all_failure/unknown stays in panel; manual refresh is independent action','B6b'),
('task_form.html',281):('GET','/api/tags/suggest','adopt form T','typing/debounce child requests not new roots','B3/B4a'),
('users.html',214):('GET','/rbac/users?partial=1','new filter/page action T','partial DOM update and local history update','B6a'),
('redesign-shell.js',211):('POST','/rbac/logout via #cp-logout-form','logout action T, not page-load T','native submit -> login result page T; future login seed independent','B4b'),
('api_token.html',92):('POST','/rbac/api_token/reset via data-href','token reset confirmation T','dynamic form -> actual response navigation','B6a'),
('change_password.html',101):('POST','/rbac/logout','independent logout action T','dynamically creates native form; same authentication boundary as global logout','B4b'),
('registration_review.html',189):('POST','/rbac/registration_review/approve OR reject','single review action T','native dynamic form; same-name reactivation confirmation uses existing business fields','B6b'),
('register.html',337):('POST','/rbac/register','adopt register form T','confirmation form.submit bypasses submit event; action must carry T','B4b'),
('users.html',155):('POST','/rbac/users/set_active','deactivation modal T','native $form[0].submit bypasses event; reason fields preserved','B6a'),
('users.html',188):('POST','/rbac/users/reset_password OR /rbac/users/reset_token','confirmation link action T','intercept anchor -> URL split -> hidden business params -> native/jQuery submit; keep cp transport out of business fields','B6a'),
}
forms={
'_topbar.html':('POST','/rbac/logout','B4b','independent logout seed/action, not page T'),
'api_token.html':('POST','/rbac/api_token/reset','B6a','dynamic declaration used by confirmation submit'),
'users_set_active.html':('POST','/rbac/users/set_active','B6a','standalone GET form seed adopted by POST'),
'register.html':('POST','/rbac/register','B4b','GET form seed; modal confirmation adopts'),
'login.html':('POST','/rbac/login','B4b','GET form T or authenticated redirect T; failed login redirect same T'),
'group_form.html':('POST','/rbac/groups/add OR edit','B4a','GET form seed adopted by common Ajax'),
'user_profile.html':('POST','/rbac/profile','B4b','GET form seed; actual no-navigation outcome completion'),
'cron_retire.html':('POST','/cron_retire','B4a','GET retirement form T distinct from list modal action'),
'user_form.html':('POST','/rbac/users/add OR edit','B4a','GET seed; email clear confirm preflight resubmits with same T; outcomes preserve existing event order'),
'execution_logs.html':('GET','/job_log_list OR /job_log_all_list','B6c','filter action T; native GET hidden and JS fetch must agree'),
'change_password.html':('POST','/rbac/password','B4b','GET form seed; separate logout action owns separate T'),
'dashboard.html':('GET','/cron_list','B6c','independent filter action, not list-load ID'),
'users.html':('GET/POST','/rbac/users filter OR dynamic user management POST','B6a','different physical forms have independent owners; dynamic forms resolved in native-submit rows'),
'complete_profile.html':('POST','/rbac/complete_profile OR /rbac/logout','B4b','profile form and logout form distinct; never share global page ID'),
'audit_logs.html':('GET','/rbac/audit-logs','B6c','filter/page new action'),
'operation_log.html':('GET','/operation_log_list','B6c','filter/page new action'),
'registration_review.html':('GET','/rbac/registration_review','B6b','search/status/page independent navigation action'),
 'task_form.html':('POST','/cron_add OR /cron_edit','B3/B4a','GET form seed; common Ajax adopts; no-op preflight can produce zero HTTP'),
}
navnotes={
'common-redesign.js':'actual response URL and successful no-URL reload carry owner T; confirm/no_change branches differ; loc.href alias included',
'cron-status.js':'success current-page reload continues current status action T',
'cron-edit-noop.js':'explicit discard-and-reload is new operation; derive business URL without inherited _cp_trace from old form action',
'redesign-shell.js':'command palette follows ordinary href as independent navigation; does not inherit page T',
'dashboard.html':'success current-page reload retains retirement/reschedule action T',
'execution_logs.html':'fallback reload after partial query is continuation of that query T, not unrelated refresh',
'registration_review.html':'line 251 all_success response URL continues T; line 358 manual refresh is new independent operation',
'run_inspector.html':'Escape follows task_detail normal navigation: new operation, no inherited execution-create T',
 'tags.html':'actual success refresh continues corresponding create/update/delete action T',
 'task_detail.html':'line190 follows run response URL same T; line240 Escape to list is independent navigation',
}
for row in source['rows']:
    key=(Path(row['source']).name,row['line']); kind=row['kind'];entry=dict(row)
    if kind in {'fetch','jquery_request','xhr_create','native_submit'}:
        assert key in http,key
        method,target,owner,completion,batch=http[key]
    elif kind=='form_declaration':
        assert key[0] in forms,key
        method,target,batch,owner=forms[key[0]];completion='native declaration or common Ajax dispatcher; use caller-specific completion'
    elif kind=='navigation':
        assert key[0] in navnotes,key
        method,target,owner,completion,batch='GET','actual response URL or declared href',navnotes[key[0]],'per explicit caller branch',row['batch']
    else:
        method,target,owner,completion,batch='GET',','.join(row['template_endpoints']) or 'local/dynamic href',row['classification'],'ordinary links are independent navigation; intercepted user links dispatch POST via explicit handler',row['batch']
    entry.update(method=method,target=target,context_owner=owner,completion=completion,batch=batch,review_status='classified-source-reviewed; runtime behavior only for sampled cases in http-baseline.json')
    contracts.append(entry)
# Local no-HTTP or event-forwarding branches are distinct from transport expressions.
local=[
{'source':'app/static/js/cron-edit-noop.js','branch':'cp:form-before-ajax-submit no-change preventDefault','batch':'B4a','contract':'zero HTTP; next explicit action boundary governed by owning form; do not create synthetic submit for tracing'},
{'source':'app/templates/redesign/user_form.html','branch':'confirm_clear_email -> hidden business fields -> trigger js-ajax-submit','batch':'B4a','contract':'same active form T throughout preflight/modal/resubmission; hidden business reason fields do not become tracking fields'},
{'source':'app/templates/redesign/registration_review.html','branch':'all_success / partial_failure / all_failure / unknown','batch':'B6b','contract':'actual all_success URL continues T; partial panel completion without navigation; later manual refresh new action'},
{'source':'app/templates/redesign/execution_logs.html','branch':'partial success but no tableWrap when records appear','batch':'B6c','contract':'fallback reload must receive same query action T'},
{'source':'app/templates/redesign/api_token.html','branch':'clipboard copy','batch':'EXEMPT-local','contract':'no network, no business tracking root required'},
]
(OUT/'caller-contracts.json').write_text(json.dumps({'scope':'All syntactic candidates classified using source review. Multiple declarations/dispatches per logical action; not complete browser execution or arbitrary JS static analysis. Computed destinations expanded explicitly for dispatch sites.', 'candidate_count':len(contracts),'dispatch_count':sum(r['kind'] in {'fetch','jquery_request','xhr_create','native_submit'} for r in contracts),'rows':contracts,'local_and_forwarding_branches':local},ensure_ascii=False,indent=2)+'\n')
print(f'PASS: {len(contracts)} candidates classified; {len(http)} dispatch contracts; {len(local)} local/forwarding branches')
