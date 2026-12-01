"""Show a no-op control is misreported as a rejected negative case after B1 drift."""
import io
import json
import runpy
from contextlib import redirect_stdout
from pathlib import Path

OUT = Path(__file__).resolve().parent
B0 = OUT.parent / 'request-id-b0-2026-11-05'
output = io.StringIO()
with redirect_stdout(output):
    namespace = runpy.run_path(str(B0/'verify_negative_cases.py'))
    namespace['run_case']('NO-OP CONTROL: no mutation', 'caller-contracts.json', lambda data: None)
try:
    runpy.run_path(str(B0/'verify_baseline.py'))
except AssertionError as error:
    baseline_rejection = str(error)
else:
    raise AssertionError('probe expected B1 source drift to reject a B0-only verifier')
result = {'scope':'Review of guard specificity; no frozen evidence/file changes; not a B0 acceptance rerun.',
          'baseline_rejection':baseline_rejection,'negative_script_output':output.getvalue().splitlines(),
          'no_op_reported_as_rejected': 'PASS: rejected NO-OP CONTROL: no mutation' in output.getvalue()}
assert result['no_op_reported_as_rejected']
(OUT/'negative-guard-results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(result,ensure_ascii=False,indent=2))
