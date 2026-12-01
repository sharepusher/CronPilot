from pathlib import Path
import ast, json, hashlib, re, subprocess, shutil
root=Path('/Users/summer/projects/opensource/CronPilot')
out=root/'doc/qa/evidence/test-governance-audit-2026-11-10'
out.mkdir(parents=True,exist_ok=True)
records=[]; methods=[]
for p in sorted((root/'tests').rglob('test_*.py')):
 s=p.read_text(); tree=ast.parse(s); rel=str(p.relative_to(root)); items=[]
 for cls in [n for n in ast.walk(tree) if isinstance(n,ast.ClassDef)]:
  for fn in cls.body:
   if not isinstance(fn,(ast.FunctionDef,ast.AsyncFunctionDef)) or not fn.name.startswith('test_'):continue
   calls=[ast.unparse(n.func) for n in ast.walk(fn) if isinstance(n,ast.Call)]
   row={'id':rel+':'+cls.name+'.'+fn.name,'line':fn.lineno,'purpose':ast.get_docstring(fn),'assertions':[c for c in calls if 'assert' in c or c.endswith('fail')], 'calls':calls,'decorators':[ast.unparse(d) for d in fn.decorator_list]}
   methods.append(row);items.append(row)
 imports=[ast.unparse(n) for n in ast.walk(tree) if isinstance(n,(ast.Import,ast.ImportFrom))]
 record={'file':rel,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'lines':len(s.splitlines()),'test_methods':len(items),'docstring':ast.get_docstring(tree),'imports':imports,'skip_lines':[[i,l.strip()] for i,l in enumerate(s.splitlines(),1) if 'skipTest(' in l or '@unittest.skip' in l], 'fixture_lines':[[i,l.strip()] for i,l in enumerate(s.splitlines(),1) if any(k in l for k in ['SQLALCHEMY_DATABASE_URI','create_app(', 'drop_all(', 'sys.modules','WTF_CSRF_ENABLED','sleep('])], 'static_checks': bool(re.search(r'read_text\(|open\(|inspect.getsource',s)), 'mock_calls':sum(1 for n in ast.walk(tree) if isinstance(n,ast.Call) and any(x in ast.unparse(n.func) for x in ['patch','MagicMock','Mock'])),'decision':'保留；按行为契约评估，不因静态/Mock或名称重叠直接删除','review_depth':'全量AST/源码模式审查；高风险链路另行人工追踪'}
 records.append(record)
(out/'test-files.json').write_text(json.dumps(records,ensure_ascii=False,indent=2))
(out/'test-methods.json').write_text(json.dumps(methods,ensure_ascii=False,indent=2))
# Snapshot all review inputs, including uncommitted work. No credentials, DB, or logs.
paths=set()
for folder in ['tests','scripts','.github/workflows','.cursor/rules','app','datas/model','doc']:
 for p in (root/folder).rglob('*'):
  if p.is_file() and p.suffix in {'.py','.sh','.yml','.yaml','.mdc','.js','.cjs','.html','.md'} and out not in p.parents:paths.add(p)
for name in ['AGENTS.md','config.py','configs.py','requirements-core.txt','requirements.txt','pyproject.toml']: 
 p=root/name
 if p.exists():paths.add(p)
(out/'source-manifest.json').write_text(json.dumps({'head':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),'files':{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(paths)}},ensure_ascii=False,indent=2))
# Classify all HTML source docs by explicit test references (MD are generated mirrors).
docs=[]
for p in sorted((root/'doc').rglob('*.html')):
 if out in p.parents:continue
 s=p.read_text(); refs=sorted(set(re.findall(r'(?:tests[/.][A-Za-z_][\w./-]*|scripts/(?:verify|smoke|check|audit|benchmark|capture|compare)[\w./-]+)',s)))
 docs.append({'file':str(p.relative_to(root)), 'test_related':bool(refs or re.search('测试|验收|验证|test',p.stem,re.I)), 'references':refs,'review_depth':'自动引用扫描；现行入口与高风险设计人工核对，历史文档保留日期语义'})
(out/'document-inventory.json').write_text(json.dumps(docs,ensure_ascii=False,indent=2))
print(json.dumps({'test_files':len(records),'ast_methods':len(methods),'no_direct_assertion':[m['id'] for m in methods if not m['assertions']],'skip_files':[r['file'] for r in records if r['skip_lines']],'html_docs':len(docs),'related_docs':sum(d['test_related'] for d in docs),'mock_files':sum(bool(r['mock_calls']) for r in records),'static_files':sum(r['static_checks'] for r in records)},ensure_ascii=False,indent=2))
# Isolated copy with CI config; never copy development databases or secrets.
dest=Path('/private/tmp/cronpilot-test-governance-audit-20261110')
if dest.exists():raise RuntimeError('isolated directory already exists')
dest.mkdir()
for p in root.iterdir():
 if p.name in {'.git','conf.ini','node_modules','frontend/node_modules','dist'} or p.name.startswith('.venv'):continue
 if p.name=='datas':
  shutil.copytree(p,dest/p.name,ignore=shutil.ignore_patterns('*.sqlite*','*.db*','logs','__pycache__','.flask_secret_key'))
 elif p.is_dir():shutil.copytree(p,dest/p.name,ignore=shutil.ignore_patterns('node_modules','__pycache__','.DS_Store'))
 else:shutil.copy2(p,dest/p.name)
shutil.copy2(root/'conf.ci.ini',dest/'conf.ini')
print('isolated_copy='+str(dest))
