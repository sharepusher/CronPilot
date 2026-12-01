/* Execute actual template functions and the production context module; no browser I/O. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const PAGE = '11111111-1111-4111-8111-111111111111';
function fixture(kind, noCrypto = false) {
  let generated = 0;
  const confirmations = [], sends = [], timers = [], navigations = [], toasts = [];
  const buttons = [{disabled: false, style: {}}, {disabled: false, style: {}}];
  const location = {href: 'https://example.test/cron_list?_cp_trace=' + PAGE, origin: 'https://example.test'};
  const document = {readyState: 'loading', addEventListener() {}, querySelectorAll: () => buttons,
    querySelector: () => ({content: 'run-csrf'})};
  const window = {location, console: {warn() {}}, addEventListener() {}, crypto: noCrypto ? null : {
    randomUUID() { generated++; return 'aaaaaaaa-aaaa-4aaa-8aaa-' + String(generated).padStart(12, '0'); }
  }};
  const sandbox = {window, document, URL, Uint8Array, console};
  vm.runInNewContext(fs.readFileSync('app/static/js/request-trace.js', 'utf8'), sandbox);
  sandbox.CpTrace = window.CpTrace;
  sandbox.CpConfirm = {show() { return {then(fn) { confirmations.push(fn); }}; }};
  sandbox.CpToast = {success(message) { toasts.push(['success', message]); }, error(message) { toasts.push(['error', message]); }};
  sandbox._cpCsrf = 'run-csrf';
  sandbox.location = {set href(value) { navigations.push(value); }};
  sandbox.setTimeout = fn => { timers.push(fn); };
  sandbox.$ = {ajax(settings) { sends.push(settings); return {fail(fn) { settings.fail = fn; }}; }};
  sandbox.XMLHttpRequest = function() {
    const xhr = this;
    xhr.headers = {};
    xhr.open = (method, url) => { xhr.method = method; xhr.url = url; xhr.opened = true; };
    xhr.setRequestHeader = (key, value) => {
      assert.equal(xhr.opened, true); assert.equal(xhr.sent, undefined);
      assert.equal(xhr.headers[key], undefined); xhr.headers[key] = value;
    };
    xhr.send = body => { xhr.body = body; xhr.sent = true; sends.push(xhr); };
  };
  const html = fs.readFileSync('app/templates/redesign/' + (kind === 'list' ? 'dashboard' : 'task_detail') + '.html', 'utf8');
  const start = html.indexOf('function cpRunNow(');
  const end = html.indexOf('\n}\n', start) + 3;
  vm.runInNewContext(html.slice(start, end), sandbox);
  return {run: id => sandbox.cpRunNow(id, buttons[0]), confirm: (index, ok) => confirmations[index](ok),
    sends, timers, navigations, buttons, toasts, generated: () => generated};
}
let groups = 0;
function test(name, fn) { fn(); groups++; console.log('PASS ' + name); }
test('both real functions cancel without transport or UUID and start only after confirmation', () => {
  for (const kind of ['list', 'detail']) {
    const e = fixture(kind); e.run(7);
    assert.equal(e.sends.length, 0); assert.equal(e.generated(), 0);
    e.confirm(0, false); assert.equal(e.sends.length, 0); assert.equal(e.generated(), 0);
    e.run(7); e.confirm(1, true); assert.equal(e.sends.length, 1); assert.equal(e.generated(), 1);
    assert.notEqual(e.sends[0].headers['X-Request-Id'], PAGE);
  }
});
test('list keeps id/CSRF in body and never navigates even with a result URL', () => {
  const e = fixture('list'); e.run(7); e.confirm(0, true);
  const first = e.sends[0];
  assert.equal(first.url, '/cron_run_now'); assert.equal(first.type, 'POST');
  assert.equal(first.data.id, 7); assert.equal(first.data.csrf_token, 'run-csrf');
  assert.equal(Object.keys(first.data).length, 2);
  first.success({errcode: 0, url: '/job_log_detail?id=8'});
  assert.equal(e.navigations.length, 0); assert.equal(e.timers.length, 0);
  assert.equal(e.buttons[0].disabled, false);
  e.run(7); e.confirm(1, true);
  assert.notEqual(e.sends[1].headers['X-Request-Id'], first.headers['X-Request-Id']);
  e.sends[1].success({errcode: 1, errmsg: 'paused'});
  assert.equal(e.buttons[0].disabled, false); assert.equal(e.toasts[1][0], 'error');
  e.run(7); e.confirm(2, true); e.sends[2].fail();
  assert.equal(e.buttons[0].disabled, false); assert.equal(e.navigations.length, 0);
});
test('native XHR retains query id and CSRF, delayed navigation captures its own immutable ID', () => {
  const e = fixture('detail'); e.run(7); e.confirm(0, true);
  const first = e.sends[0];
  assert.equal(first.url, '/cron_run_now?id=7'); assert.equal(first.method, 'POST'); assert.equal(first.body, '');
  assert.equal(first.headers['X-CSRFToken'], 'run-csrf');
  first.responseText = JSON.stringify({errcode: 0, url: '/job_log_detail?id=8&tag=a&tag=#events'}); first.onload();
  e.run(9); e.confirm(1, true); const second = e.sends[1];
  second.responseText = JSON.stringify({errcode: 0, url: '/job_log_detail?id=10'}); second.onload();
  e.timers[1](); e.timers[0]();
  assert.notEqual(first.headers['X-Request-Id'], second.headers['X-Request-Id']);
  const older = new URL(e.navigations[1], 'https://example.test');
  assert.equal(older.searchParams.get('_cp_trace'), first.headers['X-Request-Id']);
  assert.equal(older.searchParams.get('id'), '8'); assert.equal(older.hash, '#events');
  assert.deepEqual(older.searchParams.getAll('tag'), ['a', '']);
});
test('native errors and malformed JSON restore buttons; success without URL retains original no-navigation behavior', () => {
  for (const branch of ['business', 'parse', 'network', 'no-url']) {
    const e = fixture('detail'); e.run(7); e.confirm(0, true); const xhr = e.sends[0];
    if (branch === 'network') xhr.onerror();
    else { xhr.responseText = branch === 'parse' ? 'bad' : JSON.stringify({errcode: branch === 'business' ? 1 : 0}); xhr.onload(); }
    assert.equal(e.navigations.length, 0); assert.equal(e.timers.length, 0);
    assert.equal(e.buttons[0].disabled, branch === 'no-url');
  }
});
test('no CSPRNG preserves legacy transport, never reuses the page ID or retries', () => {
  for (const kind of ['list', 'detail']) {
    const e = fixture(kind, true); e.run(7); e.confirm(0, true);
    assert.equal(e.sends.length, 1); assert.equal(e.sends[0].headers['X-Request-Id'], undefined);
    if (kind === 'detail') {
      e.sends[0].responseText = JSON.stringify({errcode: 0, url: '/job_log_detail?id=8'});
      e.sends[0].onload(); e.timers[0](); assert.equal(e.navigations[0], '/job_log_detail?id=8');
    }
  }
});
console.log('PASS ' + groups + ' production run-now invariant groups');
