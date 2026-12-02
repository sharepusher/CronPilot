"""Base/head changes must remain visible through references and inherited fields."""
import copy
import unittest

from scripts.api_gates.common import load
from scripts.api_gates.diff import compare_contracts
from tests.test_api_gates_documentation import FIX


class DiffTests(unittest.TestCase):
    def setUp(self):
        self.base = load(FIX / 'contract.json')
        self.head = copy.deepcopy(self.base)
        self.op = self.head['paths']['/api/items']['get']

    def codes(self, notes=''):
        return {r['code'] for r in compare_contracts(self.base, self.head, notes)}

    def test_unchanged(self):
        self.assertEqual(self.codes(), set())

    def test_description_only(self):
        self.op['description'] += '。'
        self.assertEqual(self.codes(), set())

    def test_removed_operation(self):
        self.head['paths'] = {}
        self.assertIn('operation_removed_requires_review', self.codes())

    def test_type_change_marker(self):
        self.op['parameters'][0]['schema']['type'] = 'number'
        self.assertIn('breaking_change_marker_missing', self.codes())
        self.assertNotIn('breaking_change_marker_missing', self.codes('⚠️ API Breaking Change'))
        self.assertTrue(self.codes('⚠️ API Breaking Change'))  # marker is not approval

    def test_default_change(self):
        self.op['parameters'][0]['schema']['default'] = 10
        self.assertTrue(self.codes())

    def test_constraint_change(self):
        self.op['parameters'][0]['schema']['maximum'] = 50
        self.assertTrue(self.codes())

    def test_response_field_removal(self):
        s = self.op['responses']['200']['content']['application/json']['schema']
        del s['properties']['count']
        s['required'] = []
        self.assertTrue(self.codes())

    def test_global_security(self):
        self.head['components'] = {'securitySchemes': {'bearer': {'type': 'http', 'scheme': 'bearer'}}}
        self.head['security'] = [{'bearer': []}]
        self.assertIn('security_definition_changed', self.codes())

    def test_reference_change(self):
        for doc in (self.base, self.head):
            schema = doc['paths']['/api/items']['get']['parameters'][0]['schema']
            doc['components'] = {'schemas': {'Limit': schema}}
            doc['paths']['/api/items']['get']['parameters'][0]['schema'] = {'$ref': '#/components/schemas/Limit'}
        self.head['components']['schemas']['Limit']['maximum'] = 30
        self.assertTrue(self.codes())

    def test_field_description_only(self):
        self.op['responses']['200']['content']['application/json']['schema']['properties']['count']['description'] += '。'
        self.assertEqual(self.codes(), set())

    def test_response_enum(self):
        for doc in (self.base, self.head):
            doc['paths']['/api/items']['get']['responses']['200']['content']['application/json']['schema']['properties']['count']['enum'] = [0, 1]
        self.op['responses']['200']['content']['application/json']['schema']['properties']['count']['enum'] = [0, 1, 2]
        self.assertIn('response_enum_changed', self.codes())
