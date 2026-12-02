/* Execute the real profile script with a minimal event harness, without a browser. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const source = fs.readFileSync('app/templates/redesign/user_profile.html', 'utf8');
const code = source.split('{% block js %}')[1].split('<script>')[1].split('</script>')[0];
const handlers = {}, nodes = {}, ownedForm = {}, completed = [];
const document = {};
function $(key) {
  if (key === document) return {ready(fn) { fn(); }};
  if (!nodes[key]) nodes[key] = {
    visible: key === '#pf-view-card',
    on(event, fn) { handlers[key + ':' + event] = fn; return this; },
    hide() { this.visible = false; }, show() { this.visible = true; },
    find(selector) { assert.equal(key, '#pf-edit-card'); assert.equal(selector, 'form'); return [ownedForm]; },
    val() { return 'tech'; }
  };
  return nodes[key];
}
vm.runInNewContext(code, {document, $, window: {CpTrace: {complete(form) { completed.push(form); }}},
  CpTrace: {complete(form) { completed.push(form); }}});
handlers['#pf-enter-edit:click']();
assert.equal(nodes['#pf-edit-card'].visible, true);
handlers['#pf-cancel-edit:click']();
assert.equal(nodes['#pf-view-card'].visible, true);
assert.equal(nodes['#pf-edit-card'].visible, false);
assert.deepEqual(completed, [ownedForm]);
console.log('PASS production profile cancel completes its owned form and preserves view-mode behavior');
