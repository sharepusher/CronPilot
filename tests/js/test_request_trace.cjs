/* Actual production module under Node: fake DOM only, no browser automation. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const T = '4ba91ec2-46e3-4622-b727-d016bdc9c38c';
const U = '67f71a8a-67f8-4d81-a4a9-53e6cb418dfa';
function environment(options = {}) {
  let generated = 0, restored = null;
  const listeners = {}, forms = [];
  function field(type, name, value) { return {type, name, value, remove() {
    const index = this.parent.children.indexOf(this); this.parent.children.splice(index, 1);
  }}; }
  function form(id = T, method = 'post', action = '/cron_add') {
    const attrs = {action, method, 'data-cp-trace-id': id};
    const f = {children: [], overrides: [], getAttribute: k => attrs[k] || null,
      setAttribute: (k, v) => { attrs[k] = v; },
      removeAttribute: k => { delete attrs[k]; },
      querySelectorAll: s => s === '[data-action]' ? f.overrides : f.children.filter(c => c.name === '_cp_trace'),
      appendChild: c => { c.parent = f; f.children.push(c); }};
    forms.push(f); return f;
  }
  const document = {readyState: 'loading', addEventListener: (k, fn) => { listeners[k] = fn; },
    querySelectorAll: () => forms,
    querySelector: () => options.navigation ? {} : null,
    createElement: () => field('hidden', '', '')};
  const window = {location: {href: 'https://example.test/cron_add?x=1&_cp_trace=' + T + '#tab', origin: 'https://example.test'},
    crypto: options.noCrypto ? null : options.fallback ? {getRandomValues(b) { generated++; b.fill(13); }} :
      {randomUUID() { generated++; return generated === 1 ? U : T; }},
    console: {warn() {}}, history: {state: {keep: 1}, replaceState(s, _, u) { restored = [s, u]; }},
    addEventListener: (k, fn) => { listeners[k] = fn; }};
  vm.runInNewContext(fs.readFileSync('app/static/js/request-trace.js', 'utf8'),
    {window, document, URL, Uint8Array, console});
  return {api: window.CpTrace, form, field, init: () => listeners.DOMContentLoaded(),
    restore: () => listeners.pageshow({persisted: true}), generated: () => generated,
    cleaned: () => restored};
}
let count = 0;
function test(name, fn) { fn(); count++; console.log('PASS ' + name); }

test('adopt canonical immutable and zero generation', () => {
  const e = environment(), ctx = e.api.adopt(T.toUpperCase());
  assert.equal(ctx.id, T); assert.ok(Object.isFrozen(ctx)); assert.equal(e.generated(), 0);
  for (const bad of ['', 'bad', null, '00000000-0000-0000-0000-000000000000']) assert.equal(e.api.adopt(bad), null);
});
test('secure UUID primary, fallback and no unsafe random', () => {
  let e = environment(); assert.equal(e.api.begin().id, U); assert.equal(e.generated(), 1);
  e = environment({fallback: true}); assert.match(e.api.begin().id, /^[\da-f]{8}-[\da-f]{4}-4[\da-f]{3}-[89ab][\da-f]{3}-[\da-f]{12}$/);
  e = environment({noCrypto: true}); assert.equal(e.api.begin(), null);
});
test('safe URLs and signed/external/exempt rejection', () => {
  const e = environment(), ctx = e.api.adopt(T);
  const u = e.api.url('/cron_list?a=1&a=&next=%2Fx%3Fa%3D1#tab', ctx);
  const parsed = new URL(u, 'https://example.test');
  assert.deepEqual(parsed.searchParams.getAll('a'), ['1', '']); assert.equal(parsed.hash, '#tab');
  assert.equal(parsed.searchParams.get('next'), '/x?a=1'); assert.equal(e.api.url(u, ctx), u);
  for (const bad of ['//example.test/cron_add', '/\\evil', '/static/x', 'https://evil.test/cron_add',
    'http://example.test/cron_add', 'https://example.test:444/cron_add', 'https://user@example.test/cron_add', '\n/cron_add']) {
    assert.equal(e.api.url(bad, ctx), bad); assert.equal(Object.keys(e.api.headers(bad, ctx)).length, 0);
  }
  const signed = '/cron_add?sig=%2f+%20'; assert.equal(e.api.url(signed, ctx, true), signed);
});
test('POST carrier repair, duplicate hidden removal and data-action snapshot', () => {
  const e = environment(), f = e.form();
  const attrs = {'data-action': '/cron_add?a=1&_cp_trace=wrong'};
  f.overrides.push({getAttribute: k => attrs[k], setAttribute: (k, v) => { attrs[k] = v; }});
  f.appendChild(e.field('hidden', '_cp_trace', 'bad')); e.init();
  assert.equal(f.children.length, 0); assert.equal(e.generated(), 0);
  f.setAttribute('action', '/cron_add?_cp_trace=wrong');
  const capture = e.api.capture(f); assert.equal(capture.ctx.id, T);
  assert.equal(new URL(f.getAttribute('action'), 'https://example.test').searchParams.get('_cp_trace'), T);
  assert.equal(new URL(attrs['data-action'], 'https://example.test').searchParams.get('_cp_trace'), T);
  assert.equal(e.api.headers(attrs['data-action'], capture.ctx)['X-Request-Id'], T);
  capture.finish(); capture.finish(); assert.equal(e.generated(), 0);
});
test('GET unique hidden and visible-name collision atomic rejection', () => {
  const e = environment(), f = e.form(T, 'get');
  f.appendChild(e.field('hidden', '_cp_trace', 'x')); f.appendChild(e.field('hidden', '_cp_trace', 'y'));
  e.init(); assert.equal(f.children.length, 1); assert.equal(f.children[0].value, T);
  assert.ok(!f.getAttribute('action').includes('_cp_trace'));
  const blocked = e.form(U); blocked.appendChild(e.field('text', '_cp_trace', 'business'));
  assert.equal(e.api.bind(blocked, e.api.adopt(U)), false); assert.equal(blocked.getAttribute('action'), '/cron_add');
});
test('parallel forms and deferred pageshow rotation keep old callback snapshot', () => {
  const e = environment(), a = e.form(), b = e.form(U); e.init();
  const one = e.api.capture(a), two = e.api.capture(a), other = e.api.capture(b);
  assert.equal(one.ctx.id, T); assert.equal(two.ctx.id, T); assert.equal(other.ctx.id, U);
  e.restore(); assert.equal(e.generated(), 0); one.finish(); assert.equal(e.generated(), 0);
  two.finish(); assert.equal(e.generated(), 1); assert.equal(one.ctx.id, T);
  assert.equal(e.api.capture(a).ctx.id, U); assert.equal(b.getAttribute('data-cp-trace-id'), U);
  other.finish(); assert.equal(e.generated(), 2); assert.equal(other.ctx.id, U);
});
test('terminal completion detaches old senders and ignores stale cancellation', () => {
  const e = environment(), f = e.form(); e.init();
  const old = e.api.capture(f);
  e.restore();
  assert.equal(e.api.complete(f, old.ctx), true);
  const fresh = e.api.context(f);
  assert.equal(fresh.id, U); assert.equal(e.generated(), 1);
  old.finish(); assert.equal(e.api.context(f), fresh); assert.equal(e.generated(), 1);
  assert.equal(e.api.complete(f, old.ctx), false); assert.equal(e.generated(), 1);
  assert.equal(e.api.withoutTrace(f.getAttribute('action')), '/cron_add');
});
test('completion without secure randomness removes old diagnostic carriers only', () => {
  const e = environment({noCrypto: true}), f = e.form(T, 'post', '/cron_edit?id=7'); e.init();
  assert.equal(e.api.complete(f, e.api.context(f)), false);
  assert.equal(e.api.context(f), null);
  assert.equal(f.getAttribute('action'), '/cron_edit?id=7');
  assert.equal(f.getAttribute('data-cp-trace-id'), null);
});
test('B4a and B4b explicit targets preserve carriers and completion marker', () => {
  const e = environment(), ctx = e.api.adopt(T);
  for (const target of ['/cron_edit?id=1', '/cron_retire?id=1', '/rbac/users/add', '/rbac/groups/edit?id=2']) {
    assert.equal(new URL(e.api.url(target, ctx), 'https://example.test').searchParams.get('_cp_trace'), T);
  }
  const login = new URL(e.api.url('/rbac/login?_cp_form_new=1', ctx), 'https://example.test');
  assert.equal(login.searchParams.get('_cp_trace'), T);
  assert.equal(login.searchParams.get('_cp_form_new'), '1');
  assert.equal(e.api.withoutTrace('/rbac/profile?_cp_trace=' + T + '&_cp_form_new=1&a=2'), '/rbac/profile?a=2');
});
test('result navigation cleaned without assigning a current context', () => {
  const e = environment({navigation: true}); e.init();
  assert.equal(e.cleaned()[1], '/cron_add?x=1#tab'); assert.equal(e.cleaned()[0].keep, 1);
  assert.equal(e.generated(), 0); assert.equal(e.api.capture(e.form()), null);
});
console.log('PASS ' + count + ' production JS invariant groups');
