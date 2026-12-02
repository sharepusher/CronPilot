/* Reproduce a review finding, not a fix acceptance test. No browser/DB/network. */
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const crypto = require('node:crypto');
const root = path.resolve(__dirname, '../../../..');
process.chdir(root);
const testSource = fs.readFileSync('tests/js/test_request_trace.cjs', 'utf8');
const boundary = testSource.indexOf('let count = 0;');
if (boundary < 0) throw new Error('existing fixture boundary not found');
const observations = [];
vm.runInNewContext(testSource.slice(0, boundary) + `
const e = environment(), f = e.form();
e.init();
const held = e.api.capture(f);
e.restore(); // Existing fixture dispatches synthetic pageshow.persisted.
const fresh = e.api.capture(f);
observations.push({phase: 'capture_after_restore', oldId: held.ctx.id,
  newCaptureId: fresh.ctx.id, generated: e.generated(),
  postHeader: e.api.headers('/cron_add', fresh.ctx)['X-Request-Id'],
  resultUrl: e.api.url('/cron_list', fresh.ctx)});
held.finish();
observations.push({phase: 'old_request_finished', seed: f.getAttribute('data-cp-trace-id'),
  generated: e.generated()});
fresh.finish();
observations.push({phase: 'new_request_finished', seed: f.getAttribute('data-cp-trace-id'),
  generated: e.generated(), frozenNewCaptureId: fresh.ctx.id});
`, {require, console, URL, Uint8Array, observations});
const reproduced = observations[0].oldId === observations[0].newCaptureId &&
  observations[1].generated === 0 && observations[2].generated === 1;
const sourceSha256 = {};
for (const name of ['app/static/js/request-trace.js', 'app/static/js/common-redesign.js',
  'app/templates/redesign/task_form.html', 'tests/js/test_request_trace.cjs']) {
  sourceSha256[name] = crypto.createHash('sha256').update(fs.readFileSync(name)).digest('hex');
}
console.log(JSON.stringify({status: reproduced ? 'FINDING_REPRODUCED' : 'NOT_REPRODUCED',
  scope: 'production JS with existing fake DOM and synthetic restore; no real bfcache claim',
  observations, sourceSha256}, null, 2));
process.exitCode = reproduced ? 0 : 1;
