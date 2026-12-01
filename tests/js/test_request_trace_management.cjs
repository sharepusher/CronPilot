/* Production handlers/functions, with DOM/transport seams; no browser automation. */
const assert=require('node:assert/strict'),fs=require('node:fs'),vm=require('node:vm');
function env(noCrypto=false){
 let generated=0;const sends=[],forms=[],confirmations=[],modals=[],nav=[],handlers=new Map(),nodes=new Map();
 function node(name=''){
  const n={name,attrs:{},children:[],value:'',style:{},dataset:{},classList:{add(){},remove(){}},
   setAttribute(k,v){this.attrs[k]=v;},getAttribute(k){return this.attrs[k]??null;},removeAttribute(k){delete this.attrs[k];},
   appendChild(c){this.children.push(c);},replaceChildren(){this.children=[];},focus(){},select(){},
   addEventListener(){},querySelector(){return node();},submit(){forms.push(n);}};return n;
 }
 function get(key){if(!nodes.has(key))nodes.set(key,node(key));return nodes.get(key);}
 const document={readyState:'loading',addEventListener(){},body:node(),createElement:()=>node(),
  querySelector:()=>({content:'csrf'}),getElementById:get};
 function $(arg){
  if(typeof arg==='function'){arg();return;}
  const el=typeof arg==='string'&&arg.startsWith('<')?node():typeof arg==='string'?get(arg):arg;
  if(typeof arg==='string' && arg.startsWith('<')) {
    for(const match of arg.matchAll(/([a-z-]+)="([^"]*)"/g)) el.attrs[match[1]]=match[2];
  }
  const q={0:el,on(event,selector,fn){if(typeof selector==='function'){fn=selector;selector=arg;}handlers.set(event+'|'+selector,fn);return q;},
   data(k){return (el.data||{})[k];},val(v){if(v===undefined)return el.value;el.value=v;return q;},
   attr(k,v){if(v===undefined)return el.attrs[k];el.attrs[k]=v;return q;},append(c){el.children.push(c[0]||c);return q;},
   text(){return q;},hide(){return q;},show(){return q;},css(){return q;},removeClass(){return q;},addClass(){return q;},
   focus(){return q;},is(){return false;},prop(){return q;},submit(){el.submit();return q;}};return q;
 }
 $.ajax=settings=>{sends.push(settings);const h={done(fn){settings.done=fn;return h;},fail(fn){settings.fail=fn;return h;},always(fn){settings.always=fn;return h;}};return h;};
 const location={href:'https://example.test/rbac/tags?filter=a#row',origin:'https://example.test',replace:u=>nav.push(u),reload:()=>nav.push('reload')};
 const window={location,document,console:{warn(){}},addEventListener(){},crypto:noCrypto?null:{randomUUID(){return 'aaaaaaaa-aaaa-4aaa-8aaa-'+String(++generated).padStart(12,'0');}}};
 const s={window,document,location,URL,Uint8Array,console,$,setTimeout(){},batchSubmitting:false,
  CpConfirm:{show:opts=>confirmations.push(opts)},CpModal:opts=>modals.push(opts),CpToast:{success(){},error(){},warning(){}}};
 vm.runInNewContext(fs.readFileSync('app/static/js/request-trace.js','utf8'),s);s.CpTrace=window.CpTrace;
 return {s,sends,forms,confirmations,modals,nav,handlers,nodes,get,node,generated:()=>generated};
}
const html=name=>fs.readFileSync('app/templates/redesign/'+name+'.html','utf8');
function fn(source,name,indent=''){
 const start=source.indexOf(indent+'function '+name+'(');assert.ok(start>=0,name);
 const end=source.indexOf('\n'+indent+'}\n',start)+indent.length+3;assert.ok(end>start,name);
 return source.slice(start,end);
}
let groups=0;function test(name,f){f();groups++;console.log('PASS '+name);}
test('actual user native handlers cancel before UUID, retain original body and create independent roots',()=>{
 const e=env(),source=html('users');const script=source.slice(source.indexOf('$(function()'),source.indexOf('/* ══ OPT-P1-19'))
  .replace(/\{\{ url_for\('rbac.users_set_active'\) \}\}/g,'/rbac/users/set_active');
 vm.runInNewContext(script,e.s);
 const handler=e.handlers.get('click|.um-confirm-action');const target=e.node();target.attrs.href='/rbac/users/reset_token?id=4';target.data={csrf:'csrf'};
 handler.call(target,{preventDefault(){}});assert.equal(e.generated(),0);assert.equal(e.forms.length,0);
 e.confirmations[0].onConfirm();const first=e.forms[0];assert.equal(new URL(first.attrs.action,'https://example.test').pathname,'/rbac/users/reset_token');
 assert.ok(new URL(first.attrs.action,'https://example.test').searchParams.get('_cp_trace'));
 assert.deepEqual(first.children.map(n=>n.attrs.name),['csrf_token','id']);
 handler.call(target,{preventDefault(){}});e.confirmations[1].onConfirm();assert.notEqual(first.attrs.action,e.forms[1].attrs.action);
 const open=e.handlers.get('click|.um-deactivate-btn');const btn=e.node();btn.data={'user-id':4,csrf:'csrf',username:'target',role:'viewer'};
 open.call(btn,{preventDefault(){}});e.get('#dm-reason').value='';e.handlers.get('click|#dm-confirm')();assert.equal(e.forms.length,2);
 e.get('#dm-reason').value='reason';e.handlers.get('click|#dm-confirm')();assert.equal(e.forms.length,3);
 assert.equal(new URL(e.forms[2].attrs.action,'https://example.test').pathname,'/rbac/users/set_active');
 assert.ok(e.forms[2].children.every(n=>n.attrs.name!=='_cp_trace'));
});
test('actual token confirmation preserves jQuery submission and has no transport before acceptance',()=>{
 const e=env(),source=html('api_token');vm.runInNewContext(source.slice(source.indexOf('$(function()'),source.indexOf('</script>',source.indexOf('$(function()'))),e.s);
 const target=e.node();target.data={href:'/rbac/api_token/reset',csrf:'csrf'};
 e.handlers.get('click|#tk-reset-btn').call(target);assert.equal(e.forms.length,0);assert.equal(e.generated(),0);
 e.confirmations[0].onConfirm();assert.equal(e.forms.length,1);assert.match(e.forms[0].attrs.action,/_cp_trace=/);
});
function review(e){
 const source=html('registration_review');
 for(const name of ['submitForm','setBatchControlsDisabled','batchSummaryFromResponse','appendBatchFailure','showBatchResult','handleBatchResponse','submitBatchReview'])vm.runInNewContext(fn(source,name),e.s);
 const start=source.indexOf("$('#rr-batch-result-refresh').on(");const end=source.indexOf("$('#rr-batch-result-close')",start);vm.runInNewContext(source.slice(start,end),e.s);
}
test('actual batch transport owns one root, busy consumes none, success navigates and new action rotates',()=>{
 const e=env();review(e);e.s.submitBatchReview('/rbac/registration_review/batch_reject',{ids:'1,2',comment:'reason'});const first=e.sends[0];
 assert.ok(first.headers['X-Request-Id']);e.s.submitBatchReview('/rbac/registration_review/batch_reject',{});assert.equal(e.sends.length,1);assert.equal(e.generated(),1);
 first.done({errcode:0,url:'/rbac/registration_review',result:{operation:'reject',outcome:'all_success',total:2,success_count:2,failure_count:0,failures:[]}});
 assert.equal(new URL(e.s.window.location.href,'https://example.test').searchParams.get('_cp_trace'),first.headers['X-Request-Id']);
 first.always();e.s.submitBatchReview('/rbac/registration_review/batch_reject',{});assert.notEqual(e.sends[1].headers['X-Request-Id'],first.headers['X-Request-Id']);
});
test('partial/malformed/network batch results retain exact panel context, never navigate or auto resend',()=>{
 for(const mode of ['partial','malformed','network']){
  const e=env();review(e);const before=e.s.window.location.href;e.s.submitBatchReview('/rbac/registration_review/batch_reject',{});const r=e.sends[0];
  if(mode==='network')r.fail();else r.done(mode==='malformed'?{}:{errcode:1,result:{operation:'reject',outcome:'partial_failure',total:2,success_count:1,failure_count:1,failures:[{id:2,msg:'denied'}]}});
  assert.equal(e.s.window.location.href,before);assert.equal(e.sends.length,1);
  e.handlers.get('click|#rr-batch-result-refresh')();assert.equal(new URL(e.nav[0],'https://example.test').searchParams.get('_cp_trace'),r.headers['X-Request-Id']);
 }
});
function tags(e){
 let source=html('tags').replace(/\{\{ url_for\("rbac.tag_delete"\) \}\}/g,'/rbac/tags/delete');
 for(const name of ['freshAction','actionHeaders','reloadAction','doDeleteTag','confirmDelete'])vm.runInNewContext(fn(source,name,'    '),e.s);
 e.s.escHtml=s=>s;e.s.csrfToken='csrf';
}
test('actual delete requires manual second confirmation, retains T and old callback snapshot',()=>{
 const e=env();tags(e);e.s.confirmDelete(2,'linked');assert.equal(e.sends.length,0);assert.equal(e.generated(),0);
 e.confirmations[0].onConfirm();const first=e.sends[0];assert.equal(first.data.force,'');assert.equal(first.headers['X-Requested-With'],'XMLHttpRequest');
 first.success({errcode:2,data:{need_confirm:true,tasks:[],task_count:1}});assert.equal(e.sends.length,1);
 e.modals[0].onConfirm({},()=>{});const force=e.sends[1];assert.equal(force.data.force,'1');assert.equal(force.headers['X-Request-Id'],first.headers['X-Request-Id']);
 e.s.confirmDelete(3,'other');e.confirmations[1].onConfirm();assert.notEqual(e.sends[2].headers['X-Request-Id'],first.headers['X-Request-Id']);
 force.success({errcode:0});assert.equal(new URL(e.nav[0],'https://example.test').searchParams.get('_cp_trace'),first.headers['X-Request-Id']);
});
test('all production doFetch callers generate distinct local headers without extra transport',()=>{
 for(const [page,path] of [['dashboard','/'],['users','/rbac/users'],['audit_logs','/rbac/audit-logs'],['operation_log','/operation_log_list'],['execution_logs','/job_log_all_list']]){
  const e=env();e.s.buildUrl=()=>path+'?partial=1';const requests=[];e.s.fetch=(url,options)=>{requests.push({url,options});return{then(){return this;},catch(){return this;}};};
  vm.runInNewContext(fn(html(page),'doFetch','  '),e.s);e.s.doFetch();e.s.doFetch();
  assert.equal(requests.length,2,page);assert.ok(requests[0].options.headers['X-Request-Id'],page);
  assert.notEqual(requests[0].options.headers['X-Request-Id'],requests[1].options.headers['X-Request-Id'],page);
  assert.equal(requests[0].options.credentials,'same-origin');assert.equal(requests[0].url,path+'?partial=1');
 }
});
test('unavailable crypto never adopts an old root for batch or tag delete',()=>{
 const e=env(true);review(e);e.s.submitBatchReview('/rbac/registration_review/batch_reject',{});assert.equal(e.sends[0].headers['X-Request-Id'],undefined);
 const f=env(true);tags(f);f.s.confirmDelete(2,'linked');f.confirmations[0].onConfirm();assert.equal(f.sends[0].headers['X-Request-Id'],undefined);
 f.sends[0].success({errcode:0});assert.deepEqual(f.nav,['reload']);
});
console.log('PASS '+groups+' production management invariant groups');
