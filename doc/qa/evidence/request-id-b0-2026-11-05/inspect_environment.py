"""Whitelist configuration and read-only local target summary; no target HTTP calls."""
import hashlib
import ipaddress
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit, quote

ROOT=Path(__file__).resolve().parents[4]
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from configs import configs

config_summary={k:configs(k) for k in ['log_level','log_json_enabled','is_single','is_dev','block_private_ip','url_ssrf_observe_only','api_access_token_required']}
for key in ['cron_db_url','cron_job_log_db_url']:
    value=configs(key)
    config_summary[key+'_backend']=urlsplit(value).scheme
config_summary['api_global_token_configured']=bool(configs('api_access_token'))
config_summary['runtime_limits']='Read from local config file, not introspection of a running process environment. No secret values exported. Production configuration not verified.'
uri=configs('cron_job_log_db_url')
summary={'scope':'Local configured business SQLite read-only SELECT, query_only enabled. No target URL, userinfo, path, query, body, sign or token exported; hostnames replaced by SHA256 prefixes. No trigger HTTP issued.', 'targets':[], 'production_partner_status':'not_available_in_repository; verify in B7b','proxy_status':'local loopback access only; real proxy not verified'}
if uri.startswith('sqlite:///'):
    path=Path(uri[len('sqlite:///'):]).resolve()
    if path.exists():
        connection=sqlite3.connect('file:'+quote(str(path))+'?mode=ro',uri=True)
        connection.execute('PRAGMA query_only=ON')
        rows=connection.execute('SELECT req_url, status FROM cron_infos').fetchall()
        buckets=Counter()
        for url,status in rows:
            try:
                parts=urlsplit(url or '')
                host=parts.hostname or ''
                try:local=ipaddress.ip_address(host).is_private or ipaddress.ip_address(host).is_loopback
                except ValueError:local=host=='localhost'
                buckets[(parts.scheme,hashlib.sha256(host.encode()).hexdigest()[:12],local)]+=1
            except ValueError:
                buckets[('invalid','invalid',False)]+=1
        summary['task_count']=len(rows)
        summary['task_status_counts']={str(k):v for k,v in Counter(status for _,status in rows).items()}
        summary['targets']=[{'scheme':scheme,'host_fingerprint':fingerprint,'literal_private_or_loopback':private,'task_count':count,'forwards_request_id':'unverified','callback_support':'unverified','planned_batch':'B7b'} for (scheme,fingerprint,private),count in sorted(buckets.items())]
        connection.close()
        summary['access_mode']='SQLite URI mode=ro + PRAGMA query_only=ON'
    else:summary['access_mode']='configured local file not present; no file created'
else:summary['access_mode']='non-SQLite database not accessed; record backend only'
(OUT/'environment-targets.json').write_text(json.dumps({'safe_local_config':config_summary,'targets':summary},ensure_ascii=False,indent=2)+'\n')
print('PASS: safe configuration whitelist and read-only local target summary; no credentials or target HTTP')
