/* Execute the actual CpModal factory with a minimal DOM, no browser driver. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
function environment() {
  const events = {};
  class Node {
    constructor(tag = 'div') { this.tag = tag; this.children = []; this.listeners = {}; this.className = ''; }
    appendChild(node) { this.children.push(node); node.parentNode = this; }
    removeChild(node) { this.children.splice(this.children.indexOf(node), 1); node.parentNode = null; }
    addEventListener(type, fn) { this.listeners[type] = fn; }
    set innerHTML(value) {
      if (!value.includes('cp-modal-header')) return;
      for (const [tag, cls] of [['h2', ''], ['div', 'cp-modal-body'], ['div', 'cp-modal-footer']]) {
        const node = new Node(tag); node.className = cls; this.appendChild(node);
      }
    }
    querySelector(selector) {
      for (const node of this.children) {
        if (selector.startsWith('.') ? node.className.split(' ').includes(selector.slice(1)) : node.tag === selector) return node;
        const child = node.querySelector(selector); if (child) return child;
      }
      return null;
    }
    click(target = this) { this.listeners.click({target}); }
  }
  const document = {body: new Node('body'), createElement: tag => new Node(tag),
    addEventListener: (type, fn) => { events[type] = fn; },
    removeEventListener: (type, fn) => { if (events[type] === fn) delete events[type]; }};
  const window = {};
  vm.runInNewContext(fs.readFileSync('app/static/js/redesign-confirm.js', 'utf8'), {window, document});
  return {modal: window.CpModal, document, escape: () => events.keydown({key: 'Escape'})};
}
let groups = 0;
function test(name, fn) { fn(); groups++; console.log('PASS ' + name); }
const base = {title: 'Existing title', bodyHtml: 'Existing body', cancelText: 'Cancel', confirmText: 'Confirm'};
test('cancel fires once even if stale cancel handler fires twice', () => {
  const e = environment(); let cancelled = 0;
  const modal = e.modal({...base, onCancel() { cancelled++; }});
  const button = modal.querySelector('.cp-modal-cancel-btn'); button.click(); button.click();
  assert.equal(cancelled, 1); assert.equal(e.document.body.children.length, 0);
});
test('overlay and Escape cancel, inner interaction does not', () => {
  for (const method of ['overlay', 'escape']) {
    const e = environment(); let cancelled = 0;
    const modal = e.modal({...base, onCancel() { cancelled++; }});
    modal.click(modal.querySelector('h2')); assert.equal(cancelled, 0);
    if (method === 'overlay') modal.click(); else e.escape();
    assert.equal(cancelled, 1);
  }
});
test('confirmed close remains separate from cancellation and is idempotent', () => {
  const e = environment(); let cancelled = 0, confirmed = 0;
  const modal = e.modal({...base, onCancel() { cancelled++; }, onConfirm(overlay, close) {
    confirmed++; close(); close();
  }});
  modal.querySelector('.cp-modal-confirm-btn').click();
  assert.equal(confirmed, 1); assert.equal(cancelled, 0); assert.equal(e.document.body.children.length, 0);
});
test('validation can keep modal open; optional callbacks preserve existing consumers', () => {
  const e = environment(); let cancelled = 0;
  const modal = e.modal({...base, onConfirm() {}, onCancel() { cancelled++; }});
  modal.querySelector('.cp-modal-confirm-btn').click(); assert.equal(e.document.body.children.length, 1);
  e.escape(); assert.equal(cancelled, 1);
  const legacy = e.modal(base); legacy.querySelector('.cp-modal-confirm-btn').click();
  assert.equal(e.document.body.children.length, 0);
});
console.log('PASS ' + groups + ' actual CpModal invariant groups');
