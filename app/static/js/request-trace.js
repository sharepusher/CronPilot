/* Explicit action contexts. No global current ID, storage, or transport patching. */
;(function(window, document) {
  'use strict';
  var key = '_cp_trace';
  var pattern = /^[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;
  var forms = new WeakMap();
  var allowed = ['/cron_add', '/cron_edit', '/cron_schedule_preview', '/cron_retire', '/cron_run_now', '/job_log_detail',
    '/update_status', '/cron_status_check', '/cron_status_apply', '/cron_reschedule', '/task_detail',
    '/api/tags/suggest', '/cron_list', '/',
    '/rbac/users/set_active', '/rbac/users/reset_password', '/rbac/users/reset_token',
    '/rbac/registration_review', '/rbac/registration_review/approve', '/rbac/registration_review/reject',
    '/rbac/registration_review/batch_approve', '/rbac/registration_review/batch_reject',
    '/rbac/tags', '/rbac/tags/create', '/rbac/tags/update', '/rbac/tags/delete', '/rbac/tags/tasks',
    '/rbac/audit-logs', '/operation_log_list', '/job_log_list', '/job_log_all_list',
    '/rbac/api_token', '/rbac/api_token/reset',
    '/rbac/users/add', '/rbac/users/edit', '/rbac/users', '/rbac/users/view',
    '/rbac/groups/add', '/rbac/groups/edit', '/rbac/groups',
    '/rbac/login', '/rbac/logout', '/rbac/register', '/rbac/password',
    '/rbac/profile', '/rbac/display-timezone', '/rbac/complete_profile', '/rbac/forgot_password'];
  var warned = false;

  function gap() {
    if (warned) return;
    warned = true;
    try { window.console.warn('CronPilot correlation unavailable for an explicit action'); } catch (_) {}
  }
  function adopt(id) {
    if (typeof id !== 'string' || !pattern.test(id) || id === '00000000-0000-0000-0000-000000000000') return null;
    return Object.freeze({id: id.toLowerCase()});
  }
  function begin() {
    try {
      if (window.crypto.randomUUID) return adopt(window.crypto.randomUUID());
      var bytes = new Uint8Array(16);
      window.crypto.getRandomValues(bytes);
      bytes[6] = (bytes[6] & 15) | 64;
      bytes[8] = (bytes[8] & 63) | 128;
      var h = Array.from(bytes, function(b) { return ('0' + b.toString(16)).slice(-2); }).join('');
      return adopt(h.slice(0, 8) + '-' + h.slice(8, 12) + '-' + h.slice(12, 16) + '-' + h.slice(16, 20) + '-' + h.slice(20));
    } catch (_) { gap(); return null; }
  }
  function target(raw) {
    if (typeof raw !== 'string' || !raw || /^\/\//.test(raw) || /[\\\x00-\x20\x7f]/.test(raw)) return null;
    try {
      var url = new URL(raw, window.location.href);
      if (!/^https?:$/.test(url.protocol) || url.origin !== window.location.origin || url.username || url.password) return null;
      if (allowed.indexOf(url.pathname) === -1) return null;
      return url;
    } catch (_) { return null; }
  }
  function url(raw, ctx, signed) {
    if (signed) return raw;
    var parsed = target(raw);
    if (!ctx || !adopt(ctx.id) || !parsed) { gap(); return raw; }
    parsed.searchParams.delete(key);
    parsed.searchParams.append(key, ctx.id.toLowerCase());
    return parsed.pathname + parsed.search + parsed.hash;
  }
  function headers(raw, ctx) {
    return target(raw) && ctx && adopt(ctx.id) ? {'X-Request-Id': ctx.id.toLowerCase()} : {};
  }
  function withoutTrace(raw) {
    var parsed = target(raw);
    if (!parsed) return raw;
    parsed.searchParams.delete(key);
    parsed.searchParams.delete('_cp_form_new');
    return parsed.pathname + parsed.search + parsed.hash;
  }
  function bind(form, ctx) {
    if (!form || !ctx || !adopt(ctx.id)) { gap(); return false; }
    var previous = forms.get(form);
    if (previous && previous.busy && previous.ctx !== ctx) return false;
    var base = previous ? previous.base : form.getAttribute('action');
    var action = target(base);
    var fields = Array.from(form.querySelectorAll('[name="' + key + '"]'));
    if (!action || fields.some(function(el) { return el.type !== 'hidden'; })) { gap(); return false; }
    var overrides = Array.from(form.querySelectorAll('[data-action]')).map(function(btn) {
      var raw = btn.getAttribute('data-action');
      return {button: btn, raw: raw, valid: target(raw), value: url(raw, ctx)};
    });
    if (overrides.some(function(item) { return !item.valid; })) { gap(); return false; }
    var isGet = (form.getAttribute('method') || 'get').toLowerCase() === 'get';
    action.searchParams.delete(key);
    var actionValue = isGet ? action.pathname + action.search + action.hash : url(base, ctx);
    // Commit all carriers only after validation. POST has no body carrier.
    form.setAttribute('action', actionValue);
    fields.forEach(function(el) { el.remove(); });
    if (isGet) {
      var hidden = document.createElement('input');
      hidden.type = 'hidden'; hidden.name = key; hidden.value = ctx.id;
      form.appendChild(hidden);
    }
    overrides.forEach(function(item) { item.button.setAttribute('data-action', item.value); });
    form.setAttribute('data-cp-trace-id', ctx.id);
    forms.set(form, previous || {ctx: ctx, base: base, busy: 0, pending: false});
    forms.get(form).ctx = ctx;
    return true;
  }
  function rotate(form) {
    var state = forms.get(form);
    if (!state) return false;
    if (state.busy) { state.pending = true; return false; }
    var ctx = begin();
    if (!ctx || !bind(form, ctx)) return false;
    state.pending = false;
    return true;
  }
  function capture(form) {
    var state = forms.get(form);
    if (!state || !bind(form, state.ctx)) return null;
    state.busy += 1;
    var ctx = state.ctx;
    var done = false;
    return Object.freeze({ctx: ctx, finish: function() {
      if (done) return;
      done = true;
      state.busy -= 1;
      if (forms.get(form) === state && !state.busy && state.pending) rotate(form);
    }});
  }
  function context(form) {
    var state = forms.get(form);
    return state ? state.ctx : null;
  }
  function complete(form, ctx) {
    var previous = forms.get(form);
    if (!previous || (ctx && previous.ctx !== ctx)) return false;
    var fresh = begin();
    if (!fresh) {
      // Drop only diagnostic carriers so a later legacy request gets a fresh
      // server fragment rather than falsely reusing the completed action ID.
      forms.delete(form);
      form.setAttribute('action', withoutTrace(form.getAttribute('action')));
      form.removeAttribute('data-cp-trace-id');
      form.querySelectorAll('[name="' + key + '"]').forEach(function(el) { if (el.type === 'hidden') el.remove(); });
      form.querySelectorAll('[data-action]').forEach(function(btn) {
        btn.setAttribute('data-action', withoutTrace(btn.getAttribute('data-action')));
      });
      gap(); return false;
    }
    // Detach the completed action. Already-sent requests retain the old state
    // and immutable ctx; their finish cannot mutate this replacement binding.
    forms.delete(form);
    if (!bind(form, fresh)) { forms.set(form, previous); return false; }
    return true;
  }
  function init() {
    document.querySelectorAll('form[data-cp-trace-id]').forEach(function(form) {
      bind(form, adopt(form.getAttribute('data-cp-trace-id')));
    });
    if (document.querySelector('meta[name="cp-trace-navigation"]')) {
      try {
        var current = new URL(window.location.href);
        if (current.searchParams.has(key) || current.searchParams.has('_cp_form_new')) {
          current.searchParams.delete(key);
          current.searchParams.delete('_cp_form_new');
          window.history.replaceState(window.history.state, '', current.pathname + current.search + current.hash);
        }
      } catch (_) { gap(); }
    }
  }
  window.CpTrace = Object.freeze({begin: begin, adopt: adopt, bind: bind, capture: capture,
    rotate: rotate, url: url, headers: headers, context: context, complete: complete,
    withoutTrace: withoutTrace});
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
  window.addEventListener('pageshow', function(event) {
    if (event.persisted) document.querySelectorAll('form[data-cp-trace-id]').forEach(rotate);
  });
})(window, document);
