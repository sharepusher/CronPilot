/* Execute production status IIFE and dashboard functions; transport/DOM seams only. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const PAGE = '11111111-1111-4111-8111-111111111111';
function fixture(noCrypto = false) {
  let generated = 0, reloads = 0;
  const sends = [], confirmations = [], modals = [], timers = [], navigations = [], errors = [];
  const buttons = [];
  const parent = {querySelector: () => null, appendChild: b => buttons.push(b)};
  const button = () => ({dataset: {}, disabled: false, parentElement: parent});
  const location = {href: 'https://example.test/cron_list?task_name=A&tag=a&tag=#row', origin:'https://example.test',
    replace: u => navigations.push(u), reload: () => reloads++};
  const document = {readyState:'loading', addEventListener() {}, querySelector: () => ({content:'csrf'}),
    createElement: () => button()};
  const window = {document, location, console:{warn(){}}, addEventListener(){}, crypto:noCrypto ? null : {
    randomUUID(){ return 'aaaaaaaa-aaaa-4aaa-8aaa-' + String(++generated).padStart(12,'0'); }
  }};
  const sandbox = {window, document, location, URL, Uint8Array, console,
    CpToast:{success(){},error:m=>errors.push(m)}, _cpCsrf:'csrf',
    CpConfirm:{show(){ return {then:fn=>confirmations.push(fn)}; }},
    CpModal:opts=>modals.push(opts), setTimeout:fn=>timers.push(fn)};
  function request(settings) {
    sends.push(settings);
    const handle = {done(fn){settings.success=fn; return handle;}, fail(fn){settings.fail=fn;return handle;}};
    return handle;
  }
  sandbox.$ = {ajax:request, post:(url,data,success)=>request({url,type:'POST',data,success}),
    get:(url,data)=>request({url,type:'GET',data})};
  vm.runInNewContext(fs.readFileSync('app/static/js/request-trace.js','utf8'),sandbox);
  sandbox.CpTrace = window.CpTrace;
  vm.runInNewContext(fs.readFileSync('app/static/js/cron-status.js','utf8'),sandbox);
  const html=fs.readFileSync('app/templates/redesign/dashboard.html','utf8');
  for(const name of ['cpRetire','cpReschedule']) {
    const start=html.indexOf('function '+name+'('), end=html.indexOf('\n}\n',start)+3;
    vm.runInNewContext(html.slice(start,end),sandbox);
  }
  const ta={value:'',focus(){}}, err={style:{}}, overlay={querySelector:s=>s==='#cp-retire-reason'?ta:err};
  return {status:window.CpStatus, retire:sandbox.cpRetire, reschedule:sandbox.cpReschedule,
    button,sends,confirmations,modals,timers,navigations,errors,location,buttons,ta,err,overlay,
    generated:()=>generated,reloads:()=>reloads};
}
let groups=0;function test(name,fn){fn();groups++;console.log('PASS '+name);}
const rid=r=>r.headers && r.headers['X-Request-Id'];
function checkResult(e, request, index=0) {
  e.timers[index](); const url=new URL(e.navigations.at(-1),'https://example.test');
  assert.equal(url.searchParams.get('_cp_trace'),rid(request));
  assert.deepEqual(url.searchParams.getAll('tag'),['a','']); assert.equal(url.hash,'#row');
}
test('cancel has zero UUID/HTTP; confirmed perform has local header and unchanged body',()=>{
 const e=fixture(), b=e.button(); e.status.perform(7,0,b); e.confirmations[0](false);
 assert.equal(e.sends.length,0);assert.equal(e.generated(),0);
 e.status.perform(7,0,b);e.confirmations[1](true);const r=e.sends[0];
 assert.ok(rid(r));assert.notEqual(rid(r),PAGE);assert.equal(r.url,'/update_status');
 assert.equal(JSON.stringify(r.data),JSON.stringify({id:7,status:0,csrf_token:'csrf'}));
 r.success({errcode:0,errmsg:'ok'});assert.equal(b.disabled,false);checkResult(e,r);
});
test('reconcile check/apply share T and signed business token, mismatch/failure never apply',()=>{
 const e=fixture(),b=e.button();e.status.reconcile(7,1,b);const check=e.sends[0];assert.ok(rid(check));
 assert.equal(check.type,'GET');check.success({errcode:0,result:{target:1,retry_token:'SIGNED'}});
 const apply=e.sends[1];assert.equal(rid(apply),rid(check));assert.equal(apply.url,'/cron_status_apply');
 assert.equal(apply.data.retry_token,'SIGNED');apply.success({errcode:0});checkResult(e,apply);
 for(const data of [{errcode:1},{errcode:0,result:{target:0,retry_token:'WRONG'}}]){
   const f=fixture(),btn=f.button();f.status.reconcile(7,1,btn);f.sends[0].success(data);
   assert.equal(f.sends.length,1);assert.equal(btn.disabled,false);assert.equal(f.timers.length,0);
 }
});
test('manual token retry retains T; no automatic resend and HTTP 4xx does not offer retry',()=>{
 const e=fixture();e.status.perform(7,0,e.button());e.confirmations[0](true);const r=e.sends[0];
 r.success({errcode:1,result:{retry_token:'SIGNED'}});assert.equal(e.sends.length,1);assert.equal(e.buttons.length,1);
 e.buttons[0].onclick();const retry=e.sends[1];assert.equal(rid(retry),rid(r));assert.equal(retry.data.retry_token,'SIGNED');
 retry.success({errcode:0});checkResult(e,retry);
 const f=fixture();f.status.perform(7,1,f.button());f.confirmations[0](true);
 f.sends[0].fail({status:403,responseJSON:{errmsg:'denied'}});assert.equal(f.sends.length,1);assert.equal(f.buttons.length,0);
});
test('manual no-token retry first checks same target under original T and never toggles',()=>{
 const e=fixture();e.status.perform(7,1,e.button());e.confirmations[0](true);const first=e.sends[0];
 first.fail({status:0});assert.equal(e.sends.length,1);e.buttons[0].onclick();const check=e.sends[1];
 assert.equal(check.url,'/cron_status_check');assert.equal(rid(check),rid(first));
 check.success({errcode:0,result:{target:1,retry_token:'NEW'}});
 const apply=e.sends[2];assert.equal(rid(apply),rid(first));assert.equal(apply.data.status,1);assert.equal(apply.data.retry_token,'NEW');
});
test('independent actions and reordered timers preserve action URL/ID snapshots; busy consumes no UUID',()=>{
 const e=fixture(),a=e.button(),b=e.button();e.status.perform(7,0,a);e.confirmations[0](true);const r=e.sends[0];
 const count=e.generated();e.status.reconcile(7,0,a);assert.equal(e.generated(),count);assert.equal(e.sends.length,1);
 r.success({errcode:0});e.status.perform(8,1,b);e.confirmations[1](true);const s=e.sends[1];s.success({errcode:0});
 assert.notEqual(rid(r),rid(s));e.location.href='https://example.test/cron_list?task_name=CHANGED';
 checkResult(e,s,1);checkResult(e,r,0);
});
test('retire validates before UUID/send, retains context for same modal and rotates on reopen',()=>{
 const e=fixture();let closed=0;e.retire(7,e.button());const modal=e.modals[0];
 modal.onConfirm(e.overlay,()=>closed++);assert.equal(e.sends.length,0);assert.equal(e.generated(),0);
 e.ta.value='reason';modal.onConfirm(e.overlay,()=>closed++);const first=e.sends[0];assert.ok(rid(first));
 assert.equal(first.data.reason,'reason');assert.equal(Object.keys(first.data).length,3);
 first.success({errcode:1,errmsg:'business failure'});modal.onConfirm(e.overlay,()=>closed++);
 assert.equal(rid(e.sends[1]),rid(first));e.sends[1].success({errcode:0,url:'/ignored'});assert.equal(closed,1);checkResult(e,first);
 e.retire(7,e.button());e.modals[1].onConfirm(e.overlay,()=>closed++);assert.notEqual(rid(e.sends[2]),rid(first));
});
test('reschedule cancel and errors preserve original flow; success refreshes action page',()=>{
 const e=fixture(),b=e.button();e.reschedule(7,b);e.confirmations[0](false);assert.equal(e.generated(),0);assert.equal(e.sends.length,0);
 e.reschedule(7,b);e.confirmations[1](true);const r=e.sends[0];assert.ok(rid(r));assert.equal(r.url,'/cron_reschedule');
 r.fail();assert.equal(b.disabled,false);assert.equal(e.timers.length,0);
 e.reschedule(7,b);e.confirmations[2](true);e.sends[1].success({errcode:0});checkResult(e,e.sends[1]);
});
test('check network errors and changed target after manual retry never apply; expired token stops',()=>{
 const e=fixture(),b=e.button();e.status.reconcile(7,1,b);e.sends[0].fail();
 assert.equal(b.disabled,false);assert.equal(e.sends.length,1);assert.equal(e.timers.length,0);
 const f=fixture();f.status.perform(7,1,f.button());f.confirmations[0](true);f.sends[0].fail({status:503});
 f.buttons[0].onclick();f.sends[1].success({errcode:0,result:{target:0,retry_token:'OTHER'}});
 assert.equal(f.sends.length,2);assert.equal(f.timers.length,0);
 const g=fixture();g.status.reconcile(7,0,g.button());g.sends[0].success({errcode:0,result:{target:0,retry_token:'EXPIRED'}});
 g.sends[1].success({errcode:1,errmsg:'invalid baseline'});assert.equal(g.sends.length,2);assert.equal(g.buttons.length,0);
});
test('no CSPRNG preserves legacy transport/reload; no page ID adoption',()=>{
 const e=fixture(true);e.status.perform(7,0,e.button());e.confirmations[0](true);assert.equal(rid(e.sends[0]),undefined);
 e.sends[0].success({errcode:0});e.timers[0]();assert.equal(e.reloads(),1);assert.equal(e.sends.length,1);
});
console.log('PASS '+groups+' production status/lifecycle invariant groups');
