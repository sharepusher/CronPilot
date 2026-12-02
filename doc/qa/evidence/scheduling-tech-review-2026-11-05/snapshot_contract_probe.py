"""只读提取现有纯比较逻辑，证明不能原样当作冻结快照适配器。

不导入项目应用、不连接数据库；仅移除函数内 import 以注入同文件源码提取的
build_scheduler_kwargs。真实使用 APScheduler Trigger，其余对象为内存值。
"""
import ast
import copy
import json
from pathlib import Path
from types import SimpleNamespace

from apscheduler.triggers.cron import CronTrigger
from apscheduler.triggers.date import DateTrigger

ROOT = Path(__file__).resolve().parents[4]


def extract(path, names):
    tree = ast.parse((ROOT / path).read_text())
    nodes = [copy.deepcopy(node) for node in tree.body
             if isinstance(node, ast.FunctionDef) and node.name in names]
    assert {node.name for node in nodes} == set(names)
    for node in nodes:
        node.body = [part for part in node.body if not isinstance(part, (ast.Import, ast.ImportFrom))]
    return nodes


def main():
    nodes = extract('app/services/cron_service.py', {'build_scheduler_kwargs'})
    nodes += extract('app/services/cron_edit_apply.py', {'_same_trigger', 'job_matches_target'})
    defaults = {'misfire_grace_time': 50, 'coalesce': False, 'max_instances': 20}
    namespace = {
        'CronTrigger': CronTrigger, 'DateTrigger': DateTrigger,
        'scheduler': SimpleNamespace(scheduler=SimpleNamespace(timezone='UTC'),
                                     app=SimpleNamespace(config={'SCHEDULER_JOB_DEFAULTS': defaults})),
    }
    module = ast.fix_missing_locations(ast.Module(body=nodes, type_ignores=[]))
    exec(compile(module, '<extracted-current-repository-logic>', 'exec'), namespace)
    target = {'run_date': '', 'day_of_week': '', 'day': '', 'hour': '',
              'minute': '*/5', 'second': '', 'status': 0,
              'timezone': 'Asia/Shanghai', 'misfire_grace_time': 50,
              'coalesce': True, 'max_instances': 20}
    job = SimpleNamespace(id='cron_1', func_ref='app.crons:cron_do', args=(1,), kwargs={},
                          executor='default', trigger=CronTrigger(timezone='UTC', minute='*/5'),
                          next_run_time=None, **defaults)
    matched = namespace['job_matches_target'](job, 1, target)
    assert matched is True
    assert str(job.trigger.timezone) != target['timezone']
    assert job.coalesce != target['coalesce']
    print(json.dumps({
        'existing_comparator_returns_match': matched,
        'stored_target_timezone': target['timezone'],
        'actual_and_current_timezone': str(job.trigger.timezone),
        'stored_target_coalesce': target['coalesce'],
        'actual_and_current_coalesce': job.coalesce,
        'interpretation': 'existing comparator uses current runtime settings; rev5 snapshot adapter must change or reject runtime-policy drift',
        'scope': 'extracted current source logic; in-memory fixtures; not an implemented rev5 service',
        'database_access': False,
    }, ensure_ascii=False, sort_keys=True))


if __name__ == '__main__':
    main()
