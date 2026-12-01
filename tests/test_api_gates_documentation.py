"""Independent mutations of the production lint and manifest validators."""
import copy
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.api_gates.common import load, validate_manifest
from scripts.api_gates.documentation import check_documentation

FIX = Path(__file__).parent / 'fixtures/api_gates'


class DocumentationTests(unittest.TestCase):
    def setUp(self):
        self.spec = load(FIX / 'contract.json')
        self.meta = load(FIX / 'metadata.json')
        self.op = self.spec['paths']['/api/items']['get']

    def codes(self):
        return {e['code'] for e in check_documentation(self.spec, self.meta)}

    def test_valid(self):
        self.assertEqual(check_documentation(self.spec, self.meta), [])

    def test_placeholder(self):
        self.op['parameters'][0]['description'] = '同上'
        self.assertIn('field_description', self.codes())

    def test_wrong_example_type(self):
        self.op['parameters'][0]['example'] = '20'
        self.assertIn('example_type', self.codes())

    def test_example_range(self):
        self.op['parameters'][0]['example'] = 101
        self.assertIn('example_maximum', self.codes())

    def test_missing_error(self):
        del self.op['responses']['400']
        self.assertIn('error_response_missing', self.codes())

    def test_missing_example(self):
        del self.op['parameters'][0]['example']
        self.assertIn('example_missing', self.codes())

    def test_missing_type(self):
        del self.op['parameters'][0]['schema']['type']
        self.assertIn('field_type', self.codes())

    def test_nullable_conflict(self):
        self.op['parameters'][0]['schema']['nullable'] = True
        self.assertIn('nullable_conflict', self.codes())

    def test_conditional_required(self):
        self.op['parameters'][0]['schema']['x-required-when'] = 'mode=paged'
        self.assertIn('condition_conflict', self.codes())

    def test_enum_meanings(self):
        self.op['parameters'][0]['schema']['enum'] = [20]
        self.assertIn('enum_meanings_missing', self.codes())

    def test_nested_field(self):
        schema = self.op['responses']['200']['content']['application/json']['schema']
        schema['properties']['count']['description'] = ''
        self.assertTrue(any(e['path'].endswith('/properties/count') and e['code'] == 'field_description'
                            for e in check_documentation(self.spec, self.meta)))

    def test_external_and_broken_references(self):
        for ref in ('https://example.org/spec', '../private.json#/x', '#/missing'):
            with self.subTest(ref=ref):
                self.op['parameters'][0]['schema'] = {'$ref': ref}
                with self.assertRaises((ValueError, KeyError)):
                    check_documentation(self.spec, self.meta)

    def test_recursive_reference_fails_closed(self):
        self.spec['components'] = {'schemas': {'Loop': {'$ref': '#/components/schemas/Loop'}}}
        with self.assertRaises(ValueError):
            check_documentation(self.spec, self.meta)

    def test_unknown_openapi(self):
        self.spec['openapi'] = '3.1.0'
        with self.assertRaises(ValueError):
            self.codes()

    def test_manifest_unknown_key_and_fake_approval(self):
        c = load(FIX / 'change.json')
        self.assertEqual(validate_manifest(c, 'change'), [])
        c['approved'] = True
        self.assertTrue(validate_manifest(c, 'change'))

    def test_manifest_empty_operations(self):
        self.meta['operations'] = {}
        self.assertTrue(validate_manifest(self.meta, 'metadata'))

    def test_missing_owner(self):
        del self.meta['operations']['GET /api/items']['owner']
        self.assertTrue(validate_manifest(self.meta, 'metadata'))

    def test_mutation_calibration_example_guard(self):
        self.op['parameters'][0]['example'] = '20'
        self.assertIn('example_type', self.codes())
        with patch('openapi_schema_validator.OAS30Validator.iter_errors', return_value=iter(())):
            self.assertNotIn('example_type', self.codes())

    def test_input_not_mutated(self):
        before = copy.deepcopy(self.spec)
        self.codes()
        self.assertEqual(self.spec, before)

    def test_response_content_missing(self):
        del self.op['responses']['200']['content']
        self.assertIn('response_content_missing', self.codes())

    def test_retirement_window_and_unknown_fields(self):
        item = {'schema_version': 1, 'change_id': 'r1', 'operations': ['GET /api/items'],
                'assets': [{'id': 'alarm', 'kind': 'monitor', 'shared': True, 'action': 'retain',
                            'owner': 'ops', 'reason': 'shared', 'evidence': ['ref']}],
                'window': {'start': '2026-11-01T00:00:00Z', 'end': '2026-11-02T00:00:00Z',
                           'threshold': 0, 'rationale': 'daily job'},
                'rollback': 'restore routing', 'manual_requirements': ['ops']}
        self.assertEqual(validate_manifest(item, 'retirement'), [])
        item['window']['end'] = item['window']['start']
        self.assertIn('invalid_window', {x['code'] for x in validate_manifest(item, 'retirement')})

    def test_duplicate_json_key_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'input.json'
            p.write_text('{"owner":"a","owner":"b"}')
            with self.assertRaises(ValueError):
                load(p)
