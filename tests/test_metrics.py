"""
Tests for app/metrics.py — Prometheus metric declarations.

Verifies:
- All five metric objects and _ctx_enqueue_time are importable.
- Each metric type accepts its intended call signature without raising.
- NoOp fallback class silently handles all operations.
"""
import subprocess
import sys
import time
import unittest
from pathlib import Path


class TestMetricsImport(unittest.TestCase):
    """Module-level objects must be importable and expose the correct API."""

    @classmethod
    def setUpClass(cls):
        from app import metrics as m
        cls.m = m

    def test_all_exports_present(self):
        for name in ('JOB_TOTAL', 'JOB_DURATION', 'TRIGGER_DELAY',
                     'JOB_LOG_WRITE_BYTES', 'JOBS_ACTIVE', '_ctx_enqueue_time'):
            self.assertTrue(hasattr(self.m, name), f"missing export: {name}")

    def test_job_total_labels_inc(self):
        self.m.JOB_TOTAL.labels(task_name='ut_task', status='ok').inc()

    def test_job_duration_labels_observe(self):
        self.m.JOB_DURATION.labels(task_name='ut_task', status='ok').observe(0.42)

    def test_trigger_delay_labels_observe(self):
        self.m.TRIGGER_DELAY.labels(task_name='ut_task').observe(0.1)

    def test_job_log_write_bytes_observe(self):
        self.m.JOB_LOG_WRITE_BYTES.observe(1024)

    def test_jobs_active_set(self):
        self.m.JOBS_ACTIVE.labels(state='active').set(7)
        self.m.JOBS_ACTIVE.labels(state='retired').set(1)

    def test_ctx_enqueue_time_read_write(self):
        t = time.time()
        self.m._ctx_enqueue_time.set(t)
        self.assertAlmostEqual(self.m._ctx_enqueue_time.get(), t, places=5)


class TestMetricsNoOp(unittest.TestCase):
    """Load the fallback once for normal operations; keep mutations isolated."""

    def _run_noop(self, exercise, injection=''):
        source = str(Path(__file__).resolve().parents[1] / 'app/metrics.py')
        program = '''
import builtins
import importlib.util
import sys
real_import = builtins.__import__
def without_prometheus(name, *args, **kwargs):
    if name == 'prometheus_client':
        raise ImportError('deliberate absent optional dependency')
    return real_import(name, *args, **kwargs)
builtins.__import__ = without_prometheus
spec = importlib.util.spec_from_file_location('production_metrics_fallback', sys.argv[1])
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
if module._PROMETHEUS_AVAILABLE is not False:
    raise AssertionError('fallback branch not reached')
'''
        return subprocess.run(
            [sys.executable, '-c', program + injection + '\n' + exercise, source],
            capture_output=True, text=True, timeout=20,
        )

    def _exercise(self, statements):
        result = self._run_noop(statements)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_all_production_fallback_exports_are_usable(self):
        # Keep all normal exercises in one child; mutations below stay independent.
        self._exercise('''
module.JOB_TOTAL.labels(task_name='x', status='ok').inc()
module.JOB_DURATION.labels(task_name='x', status='ok').observe(1.0)
module.JOBS_ACTIVE.labels(state='active').set(3)
module.JOB_TOTAL.labels(task_name='a').labels(extra='b').observe(0.5)
for name in ('JOB_TOTAL', 'JOB_DURATION', 'TRIGGER_DELAY', 'JOB_LOG_WRITE_BYTES',
             'JOBS_ACTIVE', 'ORPHAN_JOB_DETECTED', 'ORPHAN_TASKS', 'GHOST_TASKS',
             'EXECUTION_SUPPRESSED', 'EXECUTION_EVENT_WRITE_FAILED'):
    metric = getattr(module, name)
    if metric.labels(probe='a') is not metric:
        raise AssertionError('fallback chaining lost: ' + name)
    metric.inc()
    metric.observe(1)
    metric.set(1)
''')

    def test_broken_production_export_or_method_is_detected(self):
        for injection, reason in (
            ('del module.JOB_TOTAL', 'AttributeError'),
            ("module._NoOp.inc = lambda self: (_ for _ in ()).throw(RuntimeError('broken_metric'))",
             'broken_metric'),
        ):
            with self.subTest(reason=reason):
                result = self._run_noop('module.JOB_TOTAL.labels(probe="x").inc()', injection)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(reason, result.stderr)


if __name__ == '__main__':
    unittest.main()
