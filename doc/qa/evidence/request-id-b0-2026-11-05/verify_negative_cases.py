"""Prove B0 guards reject missing ownership and drift, without changing any file."""
import io
import json
import runpy
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
original=Path.read_text

def run_case(name, filename, transform):
    def overridden(path, *args, **kwargs):
        text=original(path,*args,**kwargs)
        if path.resolve()==(HERE/filename).resolve():
            data=json.loads(text);transform(data);return json.dumps(data)
        return text
    try:
        with patch.object(Path,'read_text',overridden), redirect_stdout(io.StringIO()):
            runpy.run_path(str(HERE/'verify_baseline.py'),run_name='__main__')
    except AssertionError:
        print('PASS: rejected '+name)
        return
    raise AssertionError('guard accepted '+name)

run_case('missing caller record','caller-contracts.json',lambda d:d['rows'].pop())
run_case('missing batch owner','caller-contracts.json',lambda d:d['rows'][0].update(batch=''))
run_case('changed source hash','worktree-baseline.json',lambda d:d['source_sha256'].update({'app/__init__.py':'0'*64}))
print('PASS: 3 negative guard cases; no file mutation')
