(function () {
  'use strict';

  const trigger = document.getElementById('cp-display-zone');
  if (!trigger) return;
  const dialog = document.getElementById('cp-display-zone-dialog');
  const search = document.getElementById('cp-display-zone-search');
  const empty = document.getElementById('cp-display-zone-empty');
  const result = document.getElementById('cp-display-zone-result');
  const save = document.getElementById('cp-display-zone-save');
  const cancel = document.getElementById('cp-display-zone-cancel');
  const options = Array.from(dialog.querySelectorAll('[data-zone-option]'));
  let saved = dialog.querySelector('input[type=radio]:checked');

  const clock = document.getElementById('cp-zone-clock');
  const currentZone = document.getElementById('cp-zone-current');
  const formatters = new Map();
  let lastClockMinute = null;
  let lastOptionMinute = null;

  function formatter(zone, kind) {
    const key = kind + ':' + zone;
    if (!formatters.has(key)) {
      let instance = null;
      try {
        const clockFields = { hour: '2-digit', minute: '2-digit', hourCycle: 'h23' };
        instance = new Intl.DateTimeFormat('en-GB', {
          timeZone: zone, ...(kind === 'clock' ? clockFields : { timeZoneName: kind }),
        });
      } catch (error) {
        if (!(error instanceof RangeError)) throw error;
      }
      formatters.set(key, instance);
    }
    return formatters.get(key);
  }

  function zoneName(zone, kind, date) {
    const instance = formatter(zone, kind);
    const part = instance?.formatToParts(date).find(value => value.type === 'timeZoneName');
    return part ? part.value : '';
  }

  function offsetAt(zone, date) {
    const name = zoneName(zone, 'longOffset', date);
    if (name === 'GMT' || name === 'UTC') return 'UTC+00:00';
    return name.replace(/^GMT/, 'UTC');
  }

  function setText(element, value) {
    if (element.textContent !== value) element.textContent = value;
  }

  function updateClock() {
    const date = new Date();
    const minute = Math.floor(date.getTime() / 60000);
    const zone = trigger.dataset.zone;
    if (minute !== lastClockMinute) {
      lastClockMinute = minute;
      const fallback = Number(trigger.dataset.offsetSeconds);
      const instance = formatter(zone, 'clock');
      const point = instance ? date : new Date(date.getTime() + fallback * 1000);
      const parts = Object.fromEntries((instance || formatter('UTC', 'clock')).formatToParts(point)
        .map(part => [part.type, part.value]));
      const time = parts.hour + ':' + parts.minute;
      const city = zone.slice(zone.lastIndexOf('/') + 1).replace(/_/g, ' ');
      const label = city + ' · ' + time;
      const offset = offsetAt(zone, date) || trigger.dataset.fallbackOffset;
      setText(clock, label);
      setText(currentZone, label + ' · ' + zone + '（' + offset + '）');
      trigger.setAttribute('aria-label', label + '，切换时区');
    }
    if (dialog.open && minute !== lastOptionMinute) {
      lastOptionMinute = minute;
      for (const entry of dialog.querySelectorAll('[data-zone-offset]')) {
        const offset = offsetAt(entry.dataset.zoneOffset, date);
        if (offset) setText(entry, offset);
      }
    }
  }

  updateClock();
  window.setInterval(updateClock, 1000);
  document.addEventListener('visibilitychange', () => {
    if (!document.hidden) updateClock();
  });

  function filter() {
    const query = search.value.trim().toLowerCase();
    for (const option of options) {
      option.hidden = !option.textContent.toLowerCase().includes(query);
    }
    empty.hidden = options.some(option => !option.hidden);
  }

  trigger.addEventListener('click', () => {
    if (saved) saved.checked = true;
    search.value = '';
    filter();
    result.textContent = '';
    dialog.showModal();
    updateClock();
    search.focus();
  });

  search.addEventListener('input', filter);
  cancel.addEventListener('click', () => dialog.close());
  dialog.addEventListener('close', () => trigger.focus());
  dialog.addEventListener('keydown', event => {
    if (event.key !== 'Escape') return;
    event.preventDefault();
    if (!save.disabled) dialog.close();
  });
  dialog.addEventListener('cancel', event => {
    if (save.disabled) event.preventDefault();
  });
  save.addEventListener('click', async () => {
    const selected = dialog.querySelector('input[name=display_timezone]:checked');
    if (!selected || save.disabled) return;
    const csrf = document.querySelector('meta[name=csrf-token]');
    const url = dialog.dataset.action;
    const trace = window.CpTrace && window.CpTrace.begin();
    const headers = Object.assign({ 'X-Requested-With': 'XMLHttpRequest' },
      window.CpTrace ? window.CpTrace.headers(url, trace) : {});
    if (csrf) headers['X-CSRFToken'] = csrf.content;
    const body = new URLSearchParams({ display_timezone: selected.value });
    save.disabled = true;
    cancel.disabled = true;
    result.textContent = '正在保存…';
    try {
      const response = await fetch(url, { method: 'POST', headers, body, credentials: 'same-origin' });
      const payload = await response.json();
      if (response.ok && payload.errcode === 0) {
        result.textContent = '已保存';
        if (document.getElementById('cp-schedule-preview')) {
          saved = selected;
          trigger.dataset.zone = payload.effective;
          lastClockMinute = null;
          updateClock();
          document.dispatchEvent(new CustomEvent('cp:display-timezone', { detail: payload.effective }));
          save.disabled = false;
          cancel.disabled = false;
          dialog.close();
        } else {
          window.location.reload();
        }
        return;
      }
      result.textContent = payload.errmsg || '保存失败，请重试';
    } catch (_) {
      result.textContent = '保存失败，请重试';
    }
    save.disabled = false;
    cancel.disabled = false;
  });
})();
