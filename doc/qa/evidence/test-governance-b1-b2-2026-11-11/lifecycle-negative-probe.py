import io,json,unittest
from pathlib import Path
from unittest.mock import patch
from app import db
from app.services import cron_service
from datas.model.task_group import TaskGroup
from tests.test_cron_persistence import TestRetireAndRecreateIdentity
real_retire=cron_service.retire_cron_by_id

def lose_relationship(task_id, reason):
    result=real_retire(task_id,reason)
    db.session.execute(TaskGroup.__table__.delete().where(TaskGroup.task_id==task_id))
    db.session.commit()
    return result
stream=io.StringIO()
with patch.object(cron_service,'retire_cron_by_id',side_effect=lose_relationship):
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(TestRetireAndRecreateIdentity))
out=Path('/Users/summer/projects/opensource/CronPilot/doc/qa/evidence/test-governance-b1-b2-2026-11-11')
(out/'lifecycle-negative.log').write_text(stream.getvalue())
row={'injection':'retire drops old task-group relationship','tests':result.testsRun,'failures':len(result.failures),'errors':len(result.errors),'skipped':len(result.skipped),'detected':len(result.failures)==1 and not result.errors}
(out/'lifecycle-negative.json').write_text(json.dumps(row,indent=2));print(json.dumps(row));assert row['detected']
