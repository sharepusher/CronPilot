"""CLI process boundary, atomic report integrity and factory inventory regression."""
import fnmatch
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.api_gates.common import ROOT, digest, load, validate_manifest
from scripts.api_gates.exporter import coverage, export_contract
from scripts.api_gates.report import execute, verify_report
from tests.test_api_gates_documentation import FIX


class RunnerTests(unittest.TestCase):
    def test_unit_workflow_installs_and_tracks_api_dependencies(self):
        workflow = (ROOT / '.github/workflows/unit-tests.yml').read_text()

        def check(text):
            for event in ('push', 'pull_request'):
                block = re.search(r'^  ' + event + r':\n(.*?)(?=^  \w+:|^jobs:)',
                                  text, re.MULTILINE | re.DOTALL)
                self.assertIsNotNone(block, 'missing event ' + event)
                paths = re.findall(r"^      - '([^']+)'$", block.group(1), re.MULTILINE)
                self.assertIn('requirements-api-gates.txt', paths, event + ' API input path')
                self.assertTrue(any(fnmatch.fnmatchcase('requirements-api-gates.txt', p)
                                    for p in paths), event + ' dependency-only change')
            job = re.search(r'^  unittest:\n(.*?)(?=^  \w+:|\Z)', text,
                            re.MULTILINE | re.DOTALL)
            self.assertIsNotNone(job)
            self.assertIn('python -m pip install -r requirements-core.txt -r requirements-api-gates.txt',
                          job.group(1), 'API dependency installation')
            self.assertIn('python -m pip check', job.group(1), 'installed dependency consistency')

        check(workflow)
        for event in ('push', 'pull_request'):
            with self.subTest(disabled=event):
                block = re.search(r'^  ' + event + r':\n(.*?)(?=^  \w+:|^jobs:)',
                                  workflow, re.MULTILINE | re.DOTALL)
                changed = block.group(0).replace("      - 'requirements-api-gates.txt'\n", '', 1)
                mutant = workflow[:block.start()] + changed + workflow[block.end():]
                with self.assertRaisesRegex(AssertionError, event + ' API input path'):
                    check(mutant)
        with self.assertRaisesRegex(AssertionError, 'API dependency installation'):
            check(workflow.replace(' -r requirements-api-gates.txt', '', 1))

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='cp-api-gate-test-')
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name).resolve() / 'output'
        self.source = {'head': 'test-source'}

    def run_report(self, action=None):
        action = action or (lambda: ([{'id': 'unit', 'status': 'PASS', 'findings': []}], {'data.json': {}}))
        with patch('scripts.api_gates.report.source_identity', return_value=self.source):
            return execute('unit', self.folder, [], ['unit'], action)

    def test_atomic_complete(self):
        self.assertEqual(self.run_report(), 0)
        report = verify_report(self.folder, self.source)
        self.assertFalse(report['stage_authorized'])
        self.assertEqual(validate_manifest(report, 'report'), [])

    def test_missing_completion(self):
        self.run_report()
        (self.folder / 'COMPLETE').unlink()
        with self.assertRaises(FileNotFoundError):
            verify_report(self.folder, self.source)

    def test_tampered_report(self):
        self.run_report()
        with (self.folder / 'report.json').open('a') as stream:
            stream.write(' ')
        with self.assertRaisesRegex(ValueError, 'incomplete_or_changed'):
            verify_report(self.folder, self.source)

    def test_wrong_source(self):
        self.run_report()
        with self.assertRaisesRegex(ValueError, 'source_mismatch'):
            verify_report(self.folder, {'head': 'older'})

    def test_artifact_tamper(self):
        self.run_report()
        (self.folder / 'data.json').write_text('{"changed":true}')
        with self.assertRaisesRegex(ValueError, 'artifact_mismatch'):
            verify_report(self.folder, self.source)

    def test_nonempty_output_rejected(self):
        self.run_report()
        with self.assertRaises(ValueError):
            self.run_report()

    def test_missing_check_fails(self):
        self.assertEqual(self.run_report(lambda: ([], {})), 2)
        self.assertEqual(load(self.folder / 'report.json')['status'], 'ERROR')

    def test_unrelated_exception_is_error(self):
        def broken():
            raise RuntimeError('SECRET must not be logged')
        self.assertEqual(self.run_report(broken), 2)
        self.assertNotIn('SECRET', (self.folder / 'report.json').read_text())

    def test_source_changes(self):
        with patch('scripts.api_gates.report.source_identity', side_effect=[self.source, {'head': 'new'}]):
            code = execute('unit', self.folder, [], ['unit'], lambda: (
                [{'id': 'unit', 'status': 'PASS', 'findings': []}], {}))
        self.assertEqual(code, 2)

    def test_report_schema_rejects_fake_approval(self):
        self.run_report()
        report = load(self.folder / 'report.json')
        report['stage_authorized'] = True
        self.assertTrue(validate_manifest(report, 'report'))

    def test_cli_positive_negative_and_error(self):
        for mode, expected in (('good', 0), ('bad', 1), ('invalid', 2)):
            with self.subTest(mode=mode):
                contract = load(FIX / 'contract.json')
                if mode == 'bad':
                    contract['paths']['/api/items']['get']['parameters'][0]['example'] = 'wrong'
                input_path = Path(self.temp.name).resolve() / (mode + '.json')
                input_path.write_text('{' if mode == 'invalid' else json.dumps(contract))
                out = Path(self.temp.name).resolve() / mode
                cmd = [sys.executable, str(ROOT / 'scripts/check_api_documentation.py'),
                       '--contract', str(input_path), '--metadata', str(FIX / 'metadata.json'),
                       '--output-dir', str(out)]
                process = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=45)
                self.assertEqual(process.returncode, expected, process.stdout + process.stderr)
                report = load(out / 'report.json')
                self.assertEqual(report['status'], {0: 'PASS', 1: 'FAIL', 2: 'ERROR'}[expected])
                self.assertEqual((out / 'COMPLETE').read_text().strip(), digest((out / 'report.json').read_bytes()))

    def test_false_pass_rejected(self):
        self.assertEqual(self.run_report(lambda: ([{'id': 'unit', 'status': 'PASS',
                         'findings': [{'rule': 'DOC-02', 'path': '/', 'code': 'bad'}]}], {})), 2)

    def test_symlink_output_rejected(self):
        target = Path(self.temp.name).resolve() / 'target'
        target.mkdir()
        self.folder.symlink_to(target, target_is_directory=True)
        with self.assertRaises(ValueError):
            self.run_report()


class ExportTests(unittest.TestCase):
    def test_real_factory_and_isolation(self):
        spec, inventory = export_contract()
        self.assertEqual(spec['openapi'], '3.0.3')
        identities = {(row['method'], row['path']) for row in inventory['routes']}
        self.assertIn(('GET', '/api/cron/query'), identities)
        self.assertIn(('GET', '/api/tags/suggest'), identities)
        self.assertIn(('GET', '/metrics'), identities)
        resources = inventory['resources']
        self.assertEqual(resources['violations'], [])
        self.assertEqual(resources['scheduler_start'], 0)
        self.assertEqual(resources['outbound'], 0)
        self.assertTrue(resources['connections'])
        self.assertTrue(all(c['database'] == ':memory:' for c in resources['connections']))

    def test_missing_runtime_and_documented_routes(self):
        spec = load(FIX / 'contract.json')
        inventory = {'routes': [], 'catalog': []}
        self.assertIn('documented_route_missing', {x['code'] for x in coverage(spec, inventory)})
        inventory['routes'] = [{'method': 'GET', 'path': '/api/new', 'endpoint': 'api.new',
                                'automatic': False, 'framework': False}]
        self.assertIn('route_not_documented', {x['code'] for x in coverage(spec, inventory)})

    def test_duplicate_runtime(self):
        row = {'method': 'GET', 'path': '/api/items', 'automatic': False, 'framework': False}
        self.assertIn('duplicate_route', {x['code'] for x in coverage(load(FIX / 'contract.json'),
                                                                    {'routes': [row, row], 'catalog': []})})

    def test_export_root_is_repository(self):
        self.assertTrue((ROOT / 'conf.ci.ini').is_file())
        self.assertTrue((ROOT / 'contracts/api/schemas/report.schema.json').is_file())
