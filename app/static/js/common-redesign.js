/**
 * CronPilot — Common Utilities
 * ======================================
 * Core JS for all pages (AJAX form handling, CSRF, anti-double-submit).
 *
 * Dependencies: jQuery (only), CpToast (redesign-toast.js)
 * Constraint: ZERO third-party plugin dependency.
 *
 * Provides:
 *  1. CSRF token global AJAX injection
 *  2. js-ajax-form submit handler
 *  3. POST form anti-double-submit guard
 *  4. getCookie / setCookie utilities
 */
;(function($) {
  'use strict';

  /* ====== 1. CSRF Token Global Injection ====== */
  $.ajaxSetup({
    beforeSend: function(xhr, settings) {
      if (!/^(GET|HEAD|OPTIONS|TRACE)$/i.test(settings.type)) {
        var token = $('meta[name=csrf-token]').attr('content');
        if (token) {
          xhr.setRequestHeader('X-CSRFToken', token);
        }
      }
    }
  });

  /* ====== 2. js-ajax-form Submit Handler ====== */
  $(document).on('click', 'button.js-ajax-submit', function(e) {
    var $btn = $(this);
    var $form = $btn.closest('form.js-ajax-form');
    if (!$form.length) return;

    e.preventDefault();

    if ($btn.data('loading')) return;

    if (!$form.attr('novalidate') && $form[0].checkValidity && !$form[0].checkValidity()) {
      $form[0].reportValidity();
      return;
    }

    var preflight = $.Event('cp:form-before-ajax-submit');
    $form.trigger(preflight, [$btn]);
    if (preflight.isDefaultPrevented()) return;

    var trace = window.CpTrace && window.CpTrace.capture($form[0]);

    $btn.data('loading', true);
    var origText = $btn.text();
    $btn.text(origText + '中…').prop('disabled', true).addClass('disabled');

    var url = (trace ? $btn.attr('data-action') : $btn.data('action')) || $form.attr('action');
    function navigation(target) {
      return trace ? window.CpTrace.url(target, trace.ctx) : target;
    }

    var formData = $form.serialize();
    var csrfToken = $('meta[name=csrf-token]').attr('content');
    var csrfParam = $('meta[name=csrf-param]').attr('content') || 'csrf_token';
    if (csrfToken) {
      formData += '&' + encodeURIComponent(csrfParam) + '=' + encodeURIComponent(csrfToken);
    }

    $.ajax({
      url: url,
      type: 'POST',
      data: formData,
      dataType: 'json',
      headers: trace ? window.CpTrace.headers(url, trace.ctx) : {},
      success: function(data) {
        $btn.removeClass('disabled').prop('disabled', false).text(origText);

        /* OPT-P0-22：同名停用二次确认 — 跳过错误 toast / 跳转，交由页面弹窗 */
        if (data.data && data.data.confirm_reactivation) {
          $(document).trigger('cp:form-confirm-reactivation', [data, $form, $btn]);
          return;
        }

        var outcome = data.data && data.data.outcome;
        if (outcome) {
          $(document).trigger('cp:form-outcome', [data, $form, $btn]);
        }
        if (outcome === 'confirm_required') return;

        if (data.errmsg && window.CpToast) {
          if (data.errcode === 0) {
            CpToast.success(data.errmsg);
          } else {
            $form.find('.tf-field-error').removeClass('tf-field-error');
            $form.find('.tf-section-error').removeClass('tf-section-error');
            $form.find('.tf-error-msg').each(function() {
              var $prev = $(this).prev('[class*="-hint"]');
              if ($prev.length) $prev.show();
              $(this).remove();
            });

            var fk = (data.result && data.result.field) || (data.data && data.data.field);
            var inlined = false;
            if (fk) {
              var $el = $form.find('[data-field="' + fk + '"]');
              if (!$el.length) $el = $form.find('#' + fk);
              if ($el.length) {
                var isSection = $el.find('.tf-field').length > 0;
                $el.addClass(isSection ? 'tf-section-error' : 'tf-field-error');

                var $errMsg = $('<div class="tf-error-msg" role="alert"></div>').text(data.errmsg);
                if (isSection) {
                  $el.find('> .tf-label').after($errMsg);
                } else {
                  var $hint = $el.find('[class*="-hint"]');
                  if ($hint.length) {
                    $hint.hide();
                    $hint.after($errMsg);
                  } else {
                    $el.append($errMsg);
                  }
                }

                $el[0].scrollIntoView({ behavior: 'smooth', block: 'center' });
                inlined = true;
              }
            }
            if (!inlined) {
              CpToast.error(data.errmsg);
            }
          }
        }

        if (outcome === 'no_change' || outcome === 'already_applied' ||
            outcome === 'confirm_required') {
          if (trace && outcome !== 'confirm_required') window.CpTrace.complete($form[0], trace.ctx);
          return;
        } else if (data.url && data.errcode === 0) {
          window.location.href = navigation(data.url);
        } else if (data.url && data.errcode !== 0) {
          setTimeout(function() { window.location.href = navigation(data.url); }, 800);
        } else if (data.errcode === 0) {
          var loc = window.location;
          loc.href = navigation(loc.pathname + loc.search);
        }
      },
      error: function(xhr) {
        $btn.removeClass('disabled').prop('disabled', false).text(origText);
        try {
          var resp = JSON.parse(xhr.responseText);
          if (window.CpToast) CpToast.error(resp.errmsg || '操作失败');
        } catch(ex) {
          if (window.CpToast) CpToast.error('网络错误，请重试');
        }
      },
      complete: function() {
        if (trace) trace.finish();
        $btn.data('loading', false);
      }
    });
  });

  $(document).on('submit', 'form.js-ajax-form', function(e) {
    e.preventDefault();
  });

  /* ====== 3. POST Anti-Double-Submit Guard ====== */
  $(document).on('submit', 'form:not(.js-ajax-form)', function() {
    var $form = $(this);
    if ($form.attr('method') && $form.attr('method').toLowerCase() !== 'post') return;
    var $btn = $form.find('[type="submit"]');
    if (!$btn.length) return;
    if ($btn.data('cp-submitting')) return false;
    $btn.data('cp-submitting', true);
    var origText = $btn.is('input') ? $btn.val() : $btn.text();
    if ($btn.is('input')) {
      $btn.val(origText + '中…');
    } else {
      $btn.text(origText + '中…');
    }
    $btn.prop('disabled', true).addClass('disabled');
    setTimeout(function() {
      $btn.data('cp-submitting', false).prop('disabled', false).removeClass('disabled');
      if ($btn.is('input')) { $btn.val(origText); } else { $btn.text(origText); }
    }, 3000);
  });

  /* ====== 4. Cookie Utilities ====== */
  window.getCookie = function(name) {
    var nameEQ = name + '=';
    var ca = document.cookie.split(';');
    for (var i = 0; i < ca.length; i++) {
      var c = ca[i].replace(/^\s+/, '');
      if (c.indexOf(nameEQ) === 0) {
        return c.substring(nameEQ.length);
      }
    }
    return null;
  };

  window.setCookie = function(name, value, days) {
    var expire = new Date();
    if (!days) days = 1;
    expire.setTime(expire.getTime() + 86400000 * days);
    document.cookie = name + '=' + encodeURIComponent(value) +
      ';path=/;expires=' + expire.toUTCString() + ';samesite=lax';
  };

  /* ====== 5. HTML Escape Utility ====== */
  window.escHtml = function(s) {
    var d = document.createElement('div');
    d.textContent = s;
    return d.innerHTML;
  };

})(jQuery);
