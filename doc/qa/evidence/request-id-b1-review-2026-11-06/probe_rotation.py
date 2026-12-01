"""Two real processes rotate the same temporary log; no application/server is started."""
import json
import logging
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
from app.logging_config import _SafeRotatingFileHandler


def worker(path, marker, boundary):
    handler = _SafeRotatingFileHandler(path, when='S', interval=60, backupCount=7, utc=True)
    handler.setFormatter(logging.Formatter('%(message)s'))
    handler.handle(logging.LogRecord('fixture', logging.INFO, '', 1, 'before-' + marker, (), None))
    print('READY', flush=True)
    assert input() == 'rotate'
    handler.rolloverAt = int(boundary)
    handler.handle(logging.LogRecord('fixture', logging.INFO, '', 1, 'after-' + marker, (), None))
    print('ROTATED', flush=True)
    assert input() == 'close'
    handler.close()


def main():
    with tempfile.TemporaryDirectory(prefix='cronpilot-review-rotation-') as directory:
        path = str(Path(directory)/'info.log')
        boundary = str(int(time.time()))
        processes = []
        try:
            for marker in ('A', 'B'):
                child = subprocess.Popen([sys.executable, __file__, '--worker', path, marker, boundary],
                                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                         text=True, cwd=ROOT)
                processes.append(child)
                assert child.stdout.readline().strip() == 'READY'
            for child in processes:
                child.stdin.write('rotate\n');child.stdin.flush()
                assert child.stdout.readline().strip() == 'ROTATED'
            for child in processes:
                child.stdin.write('close\n');child.stdin.flush()
                _, errors = child.communicate(timeout=10)
                assert child.returncode == 0, errors
            records = []
            files = sorted(Path(directory).glob('info.log*'))
            for file in files:
                records.extend(file.read_text().splitlines())
            expected = {'before-A','before-B','after-A','after-B'}
            missing = sorted(expected-set(records))
            assert missing == ['before-A','before-B'], records
            result = {'scope':'Temporary logs, two real processes; force same rollover boundary to reproduce an existing handler concurrency risk. Not a production incident or a new B1 regression.',
                      'workers':2,'expected_records':sorted(expected),'retained_records':sorted(records),
                      'missing_records':missing,'log_file_count':len(files)}
            (Path(__file__).resolve().parent/'rotation-results.json').write_text(json.dumps(result,indent=2)+'\n')
            print(json.dumps(result,indent=2))
        finally:
            for child in processes:
                if child.poll() is None:
                    child.kill();child.communicate(timeout=10)

if __name__ == '__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--worker':
        worker(*sys.argv[2:])
    else:
        main()
