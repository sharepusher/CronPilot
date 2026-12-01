from pathlib import Path
import sys, os, json, tempfile, types, contextlib, io
from unittest.mock import patch
root=Path.cwd().resolve()
if not (root/'scripts/smoke_routes.py').is_file(): raise RuntimeError('Run from the intended repository root')
sys.path.insert(0,str(root));os.environ['SKIP_INTEGRATION']='1'
from scripts.smoke_routes import _check_result
from scripts.compare_visual_regression import pixel_diff_percent
from PIL import Image
from tests import test_cron_ops_integration as live
results={}
results['smoke_empty_body_with_required_marker']=_check_result(200,(200,), '', 'REQUIRED_MARKER','probe',False)[0]
with tempfile.TemporaryDirectory() as temp:
 a=Path(temp)/'a.png';b=Path(temp)/'b.png'
 Image.new('RGB',(10,10),'white').save(a)
 image=Image.new('RGB',(10,20),'black');image.paste(Image.new('RGB',(10,10),'white'),(0,0));image.save(b)
 results['visual_added_bottom_diff_percent']=pixel_diff_percent(a,b)
class Session:
 def get(self,*args,**kw):return types.SimpleNamespace(text='<meta name="csrf-token" content="valid">')
 def post(self,*args,**kw):return types.SimpleNamespace(status_code=403)
for cls,name in [(live.TestRunNowIntegration,'test_run_now_with_csrf_header_passes_csrf_check'),(live.TestUpdateStatusIntegration,'test_update_status_with_csrf_header_passes_csrf_check')]:
 case=cls(name);case.session=Session();case.task_id='123';case.run_path='/cron_run_now';case.update_path='/update_status'
 getattr(case,name)();results[name+'_accepts_403']=True
from scripts import capture_visual_baseline as capture
class Page:
 def goto(self,url,**kwargs):
  if not url.endswith('/'):raise RuntimeError('deliberate unavailable page')
 def screenshot(self,path,**kwargs):Path(path).write_bytes(b'probe')
class Context:
 def add_cookies(self,*a):pass
 def new_page(self):return Page()
class Browser:
 def new_context(self,**kw):return Context()
 def close(self):pass
class Playwright:
 chromium=types.SimpleNamespace(launch=lambda **kw:Browser())
 def __enter__(self):return self
 def __exit__(self,*a):pass
fake=types.SimpleNamespace(sync_playwright=lambda:Playwright())
with tempfile.TemporaryDirectory() as temp, patch.dict(sys.modules,{'playwright.sync_api':fake}),patch.object(capture,'BASELINE_DIR',Path(temp)),patch.object(capture,'login'),patch.object(capture.time,'sleep'),contextlib.redirect_stdout(io.StringIO()):
 results['capture_1_of_12_success_returns_success']=capture.capture_baseline('http://test.invalid')
print(json.dumps(results,indent=2))
(root/'doc/qa/evidence/test-governance-audit-2026-11-10/negative-probes.json').write_text(json.dumps(results,indent=2))
