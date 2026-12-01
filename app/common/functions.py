#!/usr/bin/python3
# -*- coding:utf-8 -*-
import base64
import hashlib
import hmac
import json
import logging
import os
import time
import urllib
import uuid
from functools import wraps
from inspect import signature

import redis
import requests
from flask import current_app

from configs import configs
from datas.utils.json import json_response
from datas.utils.times import get_now_time

_logger = logging.getLogger(__name__)

# OPT-P0-09：仅当 value 仍为本持有者 token 时删除，避免 TTL 过期后误删后继锁
_RELEASE_LOCK_LUA = (
    "if redis.call('get', KEYS[1]) == ARGV[1] then "
    "return redis.call('del', KEYS[1]) else return 0 end"
)

TASK_LOCK_TTL_SECONDS = 2 * 60


def acquire_task_lock(r, task_name, ttl_seconds=TASK_LOCK_TTL_SECONDS):
    """原子抢锁：SET key token NX EX。成功返回 token，失败返回 None。"""
    token = str(uuid.uuid4())
    ok = r.set(task_name, token, nx=True, ex=ttl_seconds)
    if ok:
        return token
    return None


def release_task_lock(r, task_name, token):
    """仅释放本持有者的锁（Lua compare-and-del）。"""
    if not token:
        return 0
    return r.eval(_RELEASE_LOCK_LUA, 1, task_name, token)

'''
md5加密
'''
def md5(str=''):
    m = hashlib.md5()
    m.update(str.encode('utf8'))
    return m.hexdigest()

def get_cronpilot_sign(data={}, api_key=''):
    key_data=[d for d in sorted(data,reverse=False)]
    values = '&&'.join("%s=%s" %(v,data[v]) for v in key_data if data[v])+"&&api_key=" + api_key
    return md5(values)

'''
推送
'''
def wechat_info_err(titile,content=''):
    try:
        content = '【CronPilot推送】\n{}\n{}\n{}'.format(get_now_time(),titile,content)
        send_text(content=content)
    except Exception as e:
        current_app.logger.error("推送有BUG【%s】" % str(e))

def web_api_return(code, msg='ok', url='', data=None):
    resp, _status = json_response(errcode=code, errmsg=msg, url=url or None, data=data)
    return resp

def dict2string(dict_data,separator = "&&"):
    dd = separator.join("%s=%s" %(v,dict_data[v]) for v in dict_data)
    return dd

'''
缓存
key
value 值
timeout 过期时间
'''
def caches(key,value=None,timeout=-1):
    BASEDIR = current_app.config.get('BASEDIR')
    if not os.path.isdir(os.path.join(BASEDIR,'caches')):
        os.mkdir(os.path.join(BASEDIR,'caches'))

    files = os.path.join(BASEDIR,"caches/%s.log" % key)

    if value is None and key:
        if not os.path.isfile(files):
            return None
        with open(files,'r') as f:
            data = json.loads(f.read())
            _timeout = data.get('timeout')
            if int(_timeout) == -1:
                return data.get('value')
            #过期
            if int(_timeout) < int(time.time()):
                os.remove(files)
                return None
            return data.get('value')

    if key and value:
        with open(files, mode="w", encoding="utf-8") as fd:
            if timeout < int(time.time()) and timeout > 0:
                timeout = int(time.time()) + timeout
            value = json.dumps({
                'value': value,
                'timeout':timeout
            },ensure_ascii=False)
            fd.write(value)

    return 'ok'

def get_access_token(corpid,corpsecret):
    cache_access_token = caches('qywechat_access_token')
    if not cache_access_token:
        url = "https://qyapi.weixin.qq.com/cgi-bin/gettoken?corpid=%s&corpsecret=%s" % (corpid, corpsecret)
        req = requests.get(url)
        ret = req.json()
        if 'access_token' in ret:
            cache_access_token = ret.get('access_token')
            caches('qywechat_access_token',cache_access_token,timeout=2*60*60 - 60)
    return cache_access_token

def qyweixin_push(content):
    config = current_app.config.get('CRON_CONFIG')
    corpid = config.get('qywechat_corpid')
    corpsecret = config.get('qywechat_corpsecret')
    agentid = config.get('qywechat_agentid')
    if not corpid and not corpsecret and not agentid:
        return
    access_token = get_access_token(corpid=corpid, corpsecret=corpsecret)
    url = "https://qyapi.weixin.qq.com/cgi-bin/message/send?access_token=%s" % access_token
    data = {
        "touser": "@all",
        "toparty": "@all",
        "totag": "@all",
        "msgtype": "text",
        "agentid": agentid,
        "text": {
            "content": content
        },
        "safe": 0,
        "enable_id_trans": 0,
        "enable_duplicate_check": 0,
        "duplicate_check_interval": 1800
    }
    req = requests.post(url=url, data=json.dumps(data))
    current_app.logger.info(req.json())

def web_hook_push(content):
    config = current_app.config.get('CRON_CONFIG')
    error_web_hook = config.get('error_web_hook')
    if not error_web_hook:
        return

    # 判断是否合法
    if error_web_hook.find('http') !=0:
        current_app.logger.error("web_hook有误")
        return

    try:
        if "{{content}}" in error_web_hook:
            error_web_hook = error_web_hook.replace("{{content}}", content)
            requests.get(error_web_hook)
        else:
            requests.get(error_web_hook,params={'content':content})
    except Exception as e:
        current_app.logger.error("web_hook请求有误:%s" % str(e))

def dd_push(content):
    try:

        config = current_app.config.get('CRON_CONFIG')

        webhook = config.get('dingding_webhook')

        secret = config.get('dingding_secret')

        if not webhook and not secret:
            current_app.logger.error('钉钉通知提醒未设置')
            return

        # 每个机器人每分钟最多发送20条消息到群里，如果超过20条，会限流10分钟。
        # 文档：https://open.dingtalk.com/document/robots/custom-robot-access
        timestamp = str(round(time.time() * 1000))
        secret_enc = secret.encode('utf-8')
        string_to_sign = '{}\n{}'.format(timestamp, secret)
        string_to_sign_enc = string_to_sign.encode('utf-8')
        hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
        url = "%s&timestamp=%s&sign=%s" % (webhook,timestamp,sign)
        data = {
            "msgtype": "text",
            "text": {
                "content":content
            }
        }
        headers = {
            'Content-Type': 'application/json'
        }
        req = requests.post(url=url, data=json.dumps(data), headers=headers)
        current_app.logger.info("dingding response: %s", req.json())
    except Exception as e:
        current_app.logger.exception(f"钉钉发送通知报错了:{str(e)}")

def send_text(content):
    qyweixin_push(content=content)
    web_hook_push(content=content)
    dd_push(content=content)

# 单节点任务装饰器，被装饰的任务在分布式多节点下同一时间只能运行一次
# OPT-P0-09：SET NX EX 原子抢锁 + token 安全释放（替代 GET+SET 竞态）
def single_task(*, inherit_http=False):
    def wrap(func):
        call_signature = signature(func)
        @wraps(func)
        def inner(*args, **kwargs):
            from app.execution_tracking import execution_scope
            arguments = call_signature.bind(*args, **kwargs).arguments
            with execution_scope(inherit_http=inherit_http,
                                 trigger_source=arguments.get("trigger_source", "schedule"),
                                 cron_id=arguments.get("cron_id")):
                from app.metrics import _ctx_enqueue_time
                _ctx_enqueue_time.set(time.time())
                task = func.__name__

                config = configs()

                is_single = config.get('is_single')

                if is_single and is_single != '1':

                    if config.get('redis_pwd'):
                        pool = redis.ConnectionPool(host=config.get('redis_host'), port=config.get('redis_port') or 6379,
                                                    db=config.get('redis_db') or 0, password=config.get('redis_pwd'))
                    else:
                        pool = redis.ConnectionPool(host=config.get('redis_host'), port=config.get('redis_port') or 6379,
                                                    db=config.get('redis_db') or 0)

                    r = redis.Redis(connection_pool=pool)

                    task_id = args[0] if args else ''

                    task_name = "task:%s:%s" % (task, task_id)
                    token = acquire_task_lock(r, task_name)
                    if not token:
                        from app.metrics import EXECUTION_SUPPRESSED
                        EXECUTION_SUPPRESSED.labels(reason='redis_lock').inc()
                        _logger.info(
                            'scheduled execution suppressed by redis lock',
                            extra={'event': 'cron.suppressed.redis_lock', 'task': task, 'cron_id': task_id},
                        )
                        return
                    try:
                        return func(*args, **kwargs)
                    finally:
                        release_task_lock(r, task_name, token)
                else:
                    result = func(*args, **kwargs)
                    return result
        return inner
    return wrap
