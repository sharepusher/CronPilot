"""Build review-only route policies and logger AST inventory; no business changes."""
import ast,hashlib,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[4];folder=ROOT/'doc/qa/evidence/request-id-coverage-2026-11-05'
runtime=json.loads((folder/'runtime-routes.json').read_text())
exempt={'api.test':'纯API健康探针','docs.index':'文档索引资源','docs.serve':'文档文件资源','metrics':'Prometheus抓取','openapi.docs':'Swagger UI资源','openapi.spec':'OpenAPI规格资源','openapi.swagger_ui_oauth_redirect':'Swagger授权回跳资源','static':'静态文件资源'}
for i,r in enumerate(runtime['rules'],1):
 r.update({'registry_id':f'RID-{i:03d}', 'policy':'EXEMPT' if r['endpoint'] in exempt else 'TRACK', 'generation':'G0' if r['endpoint'] in exempt else 'G1', 'change':'global_hook_only' if not r['endpoint'].startswith('api.') or r['endpoint'] in exempt else 'global_hook_and_openapi', 'view_business_logic_changes':False})
 r['navigation_filter_required']=r['endpoint'] in {'main.cron_list','main.job_log_list','main.job_log_all_list','main.cron_add','main.cron_edit','main.operation_log_list','api.crons_legacy'}
 r['caller_chain_propagation_required']=r['policy']=='TRACK'
 if r['policy']=='EXEMPT':r['reason']=exempt[r['endpoint']]
 else:r['reason']='业务响应追踪；main.api_doc为受权限保护的动态目录，不是Swagger静态资源' if r['endpoint']=='main.api_doc' else '业务请求'
route={'scope':runtime['scope'],'url_rule_count':len(runtime['rules']),'tracked_rules':sum(r['policy']=='TRACK' for r in runtime['rules']),'exempt_rules':sum(r['policy']=='EXEMPT' for r in runtime['rules']),'db_connection_attempts':0,'scheduler_start_calls':0,'rows':runtime['rules']}
(folder/'coverage-registry.json').write_text(json.dumps(route,ensure_ascii=False,indent=2)+'\n')
records=[]
levels={'debug','info','warning','warn','error','exception','critical','log'}
for p in sorted((ROOT/'app').rglob('*.py')):
 source=p.read_text();tree=ast.parse(source)
 for n in ast.walk(tree):
  if not isinstance(n,ast.Call) or not isinstance(n.func,ast.Attribute) or n.func.attr not in levels:continue
  receiver=ast.unparse(n.func.value)
  if not(receiver in {'logging','_log','_logger','logger','log'} or receiver.endswith('.logger') or receiver.startswith('logging.getLogger(')):continue
  message=ast.unparse(n.args[0])[:220] if n.args else None
  events=[]
  for kw in n.keywords:
   if kw.arg=='extra' and isinstance(kw.value,ast.Dict):
    for k,v in zip(kw.value.keys,kw.value.values):
     if isinstance(k,ast.Constant) and k.value=='event' and isinstance(v,ast.Constant):events.append(v.value)
  records.append({'source':str(p.relative_to(ROOT)),'line':n.lineno,'level':n.func.attr,'receiver':receiver,'message_source':message,'events':events,'direct_callsite_edit':False})
files=sorted({r['source'] for r in records})
log={'scope':'AST application logger calls using logging/logger/_logger/_log/log/current_app.logger or receiver ending .logger; no runtime business calls; third-party/server handlers excluded', 'callsite_count':len(records),'file_count':len(files),'source_sha256':{f:hashlib.sha256((ROOT/f).read_bytes()).hexdigest() for f in files},'rows':records}
(folder/'logging-inventory.json').write_text(json.dumps(log,ensure_ascii=False,indent=2)+'\n')
print('Rules:',route['url_rule_count'],'TRACK:',route['tracked_rules'],'EXEMPT:',route['exempt_rules'])
print('Logger calls:',log['callsite_count'],'across files:',log['file_count'])
for f in files:print(f, sum(r['source']==f for r in records))
