(function () {
  'use strict';

  const preview = document.getElementById('cp-schedule-preview');
  if (!preview) return;
  const form = preview.closest('form');
  const token = form.elements.schedule_preview;
  const scheduleFields = new Set([
    'ds_ms', 'run_date', 'day', 'day_of_week', 'hour', 'minute', 'second',
    'scope_type', 'group_id'
  ]);
  const formatters = new Map();
  let zone = preview.dataset.displayZone;
  let timeout;
  let controller;
  let payload;
  let previousKey;

  function draw() {
    if (!payload) return;
    if (!payload.instant) {
      preview.textContent = payload.label + '：—';
      return;
    }
    if (!formatters.has(zone)) {
      formatters.set(zone, new Intl.DateTimeFormat('zh-CN', {
        timeZone: zone, dateStyle: 'full', timeStyle: 'medium', hourCycle: 'h23'
      }));
    }
    preview.textContent = payload.label + '：' + formatters.get(zone).format(new Date(payload.instant));
  }

  function refresh() {
    const values = new URLSearchParams();
    const data = new FormData(form);
    for (const key of scheduleFields) {
      if (data.has(key)) values.set(key, data.get(key));
    }
    values.set('schedule_context', data.get('schedule_context'));
    if (preview.dataset.taskId) values.set('id', preview.dataset.taskId);
    const key = values.toString();
    if (key === previousKey) return;
    previousKey = key;
    token.value = '';
    payload = null;
    if (controller) controller.abort();
    clearTimeout(timeout);

    const isOnce = values.get('ds_ms') === '1';
    const ready = isOnce ? values.get('run_date') : ['day', 'day_of_week', 'hour', 'minute', 'second']
      .some(field => values.get(field));
    if (!ready && !preview.dataset.taskId) {
      preview.textContent = '';
      return;
    }
    preview.textContent = '正在计算执行时间…';
    timeout = window.setTimeout(async () => {
      controller = new AbortController();
      const pending = controller;
      const url = preview.dataset.url;
      const trace = window.CpTrace && window.CpTrace.begin();
      const headers = Object.assign({
        'X-Requested-With': 'XMLHttpRequest',
        'X-CSRFToken': data.get('csrf_token')
      }, window.CpTrace ? window.CpTrace.headers(url, trace) : {});
      try {
        const response = await fetch(url, {
          method: 'POST', headers, body: values, credentials: 'same-origin', signal: pending.signal
        });
        const message = await response.json();
        if (pending.signal.aborted) return;
        if (!response.ok || message.errcode !== 0) {
          preview.textContent = message.errmsg || '无法预览，请检查调度规则。';
          return;
        }
        payload = message.data || message.result;
        token.value = payload.preview_token || '';
        draw();
      } catch (error) {
        if (error.name !== 'AbortError') {
          previousKey = null;
          preview.textContent = '无法预览，请重新检查并尝试。';
        }
      }
    }, 200);
  }

  // The date-picker may publish a jQuery change event.
  $(form).on('input change', event => {
    if (scheduleFields.has(event.target.name)) refresh();
  });
  document.addEventListener('cp:display-timezone', event => {
    zone = event.detail;
    draw();
  });
  refresh();
})();
