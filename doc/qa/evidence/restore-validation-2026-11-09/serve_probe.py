"""Isolated real-navigation probe; production source unchanged, no real jobs/network.

Default mode preserves production response headers. --cache-control is an
explicit counterfactual control which removes no-store only in this fixture.
"""
import argparse
import json
import logging
import sys
import threading
import time
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

TELEMETRY = r'''<script>
(function(){
  var key='restore-review-events';
  var doc=String(performance.timeOrigin);
  var pending=0;
  function display(){
    var panel=document.getElementById('restore-review-panel');
    if(!panel&&document.body){panel=document.createElement('pre');panel.id='restore-review-panel';
      panel.style.whiteSpace='pre-wrap';panel.setAttribute('aria-label','Restore review diagnostics');
      document.body.appendChild(panel);}
    if(panel){var nav=performance.getEntriesByType('navigation')[0];
      panel.textContent='ISOLATED REVIEW DIAGNOSTICS\n'+JSON.stringify({browser:navigator.userAgent,
        document:doc,pending:pending,seed:document.querySelector('form[data-cp-trace-id]')?.getAttribute('data-cp-trace-id'),
        navigation:nav&&nav.type,reasons:nav&&nav.notRestoredReasons,
        events:JSON.parse(sessionStorage.getItem(key)||'[]').slice(-12)},null,2);}
  }
  function record(type,detail){
    var form=document.querySelector('form[data-cp-trace-id]');
    var row={type:type,document:doc,path:location.pathname,at:Date.now(),
      seed:form&&form.getAttribute('data-cp-trace-id'),pending:pending,detail:detail};
    try {var rows=JSON.parse(sessionStorage.getItem(key)||'[]');rows.push(row);
      sessionStorage.setItem(key,JSON.stringify(rows));}catch(e){}
    setTimeout(display,0);
  }
  window.__restoreReview={document:doc,events:function(){return JSON.parse(sessionStorage.getItem(key)||'[]');},
    pending:function(){return pending;}};
  addEventListener('pageshow',function(e){record('pageshow',{persisted:e.persisted});});
  addEventListener('pagehide',function(e){record('pagehide',{persisted:e.persisted});});
  addEventListener('DOMContentLoaded',display);
  var original=window.fetch;
  window.fetch=function(input,opts){
    var observed=typeof input==='string'&&input.indexOf('/api/tags/suggest')===0;
    if(!observed)return original.apply(this,arguments);
    pending++;record('suggest_start',{id:opts&&opts.headers&&opts.headers['X-Request-Id']});
    var result=original.apply(this,arguments);
    result.then(function(){pending--;record('suggest_resolved',{});},function(){pending--;record('suggest_rejected',{});});
    return result;
  };
})();</script>'''


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=50995)
    parser.add_argument('--output-dir', type=Path, required=True)
    parser.add_argument('--cache-control', action='store_true')
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    if any(args.output_dir.iterdir()):
        raise SystemExit('Output must be empty')
    from werkzeug.serving import make_server

    from config import TestingConfig
    from tests.test_request_trace_forms import TestRequestTraceForms
    options = dict(TestingConfig.SQLALCHEMY_ENGINE_OPTIONS, pool_recycle=-1)
    with patch.object(TestingConfig, 'SQLALCHEMY_ENGINE_OPTIONS', options):
        TestRequestTraceForms.setUpClass()
    app = TestRequestTraceForms.app
    app.logger.handlers = [logging.NullHandler()]
    app.logger.propagate = False
    gate = threading.Event()
    lock = threading.Lock()
    rows = []

    def record(row):
        with lock:
            row['at'] = time.time()
            rows.append(row)
            with (args.output_dir / 'http.jsonl').open('a') as stream:
                stream.write(json.dumps(row) + '\n')

    original_view = app.view_functions['main.tag_suggest']

    def slow_suggest(*values, **kwargs):
        from flask import request
        if request.args.get('q', '').startswith('hold'):
            record({'event': 'hold_start', 'id': request.headers.get('X-Request-Id')})
            released = gate.wait(90)
            record({'event': 'hold_end', 'released': released})
        return original_view(*values, **kwargs)

    app.view_functions['main.tag_suggest'] = slow_suggest
    inner = app.wsgi_app

    def observe(environ, start_response):
        path = environ.get('PATH_INFO', '')
        if path == '/__review__/release':
            gate.set()
            start_response('200 OK', [('Content-Type', 'text/plain')])
            return [b'released']
        if path == '/__review__/arm':
            gate.clear()
            start_response('200 OK', [('Content-Type', 'text/plain')])
            return [b'armed']
        if path == '/__review__/status':
            payload = json.dumps(rows).encode()
            start_response('200 OK', [('Content-Type', 'application/json')])
            return [payload]
        if path in ('/__review__/control-a', '/__review__/control-b'):
            other = '/__review__/control-b' if path.endswith('-a') else '/__review__/control-a'
            html = '<!doctype html><head><title>Restore positive control</title>' + TELEMETRY + '</head><body><h1>' + path + '</h1><a href="' + other + '">Other control page</a></body>'
            start_response('200 OK', [('Content-Type', 'text/html'), ('Cache-Control', 'max-age=60')])
            record({'event': 'control_get', 'path': path})
            return [html.encode()]
        captured = {}

        def capture(status, headers, exc_info=None):
            captured.update(status=status, headers=list(headers), exc_info=exc_info)
            return lambda data: None

        body = inner(environ, capture)
        try:
            payload = b''.join(body)
        finally:
            if hasattr(body, 'close'):
                body.close()
        headers = captured['headers']
        content_type = next((v for k, v in headers if k.lower() == 'content-type'), '')
        if 'text/html' in content_type:
            payload = payload.replace(b'</head>', TELEMETRY.encode() + b'</head>', 1)
            headers = [(k, v) for k, v in headers if k.lower() != 'content-length']
            headers.append(('Content-Length', str(len(payload))))
        if args.cache_control:
            headers = [(k, v) for k, v in headers if k.lower() != 'cache-control']
            headers.append(('Cache-Control', 'private, max-age=60'))
        record({'event': 'response', 'path': path, 'method': environ['REQUEST_METHOD'],
                'status': captured['status'], 'incoming_id': environ.get('HTTP_X_REQUEST_ID'),
                'response_id': next((v for k, v in headers if k.lower() == 'x-request-id'), None),
                'cache_control': next((v for k, v in headers if k.lower() == 'cache-control'), None)})
        start_response(captured['status'], headers, captured['exc_info'])
        return [payload]

    app.wsgi_app = observe
    server = make_server('127.0.0.1', args.port, app, threaded=True)
    print('READY isolated memory-only port=%s counterfactual_cache=%s' % (args.port, args.cache_control), flush=True)
    try:
        server.serve_forever()
    finally:
        gate.set()
        server.server_close()
        TestRequestTraceForms.tearDownClass()


if __name__ == '__main__':
    main()
