import os,sys,unittest,inspect,json,collections
from pathlib import Path
root=Path('/private/tmp/cronpilot-test-governance-audit-20261110');os.chdir(root);sys.path.insert(0,str(root));os.environ['SKIP_INTEGRATION']='1'
suite=unittest.TestLoader().discover('tests',pattern='test_*.py')
rows=[]
def walk(s):
 for t in s:
  if isinstance(t,unittest.TestSuite):walk(t)
  else:
   fn=inspect.unwrap(getattr(type(t),t._testMethodName,None))
   rows.append({'id':t.id(),'definition':str(Path(inspect.getsourcefile(fn)).relative_to(root))+':'+str(inspect.getsourcelines(fn)[1]) if fn else None})
walk(suite)
counts=collections.Counter(r['definition'] for r in rows)
output=Path('/Users/summer/projects/opensource/CronPilot/doc/qa/evidence/test-governance-audit-2026-11-10')
(output/'discovery.json').write_text(json.dumps(rows,indent=2))
print(json.dumps({'loaded':len(rows),'repeated_definitions':{k:v for k,v in counts.items() if v>1}},indent=2))
