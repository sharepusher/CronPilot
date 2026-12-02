"""Current testing instructions must reference existing scripts and AST test symbols.

Historical/planned documents are deliberately outside this narrow current scope.
No application imports or test fixture creation are needed to check references.
"""
import ast
import html
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CURRENT_DOCUMENTS = ('tests/README.md', 'doc/qa/测试质量与验收规范.html')


def invalid_references(block, root):
    invalid = []
    for name in sorted(set(re.findall(r'\btests\.test_[A-Za-z0-9_.]+', block))):
        parts = name.rstrip('.').split('.')
        path = root / 'tests' / (parts[1] + '.py')
        if not path.is_file():
            invalid.append(('module_missing', name))
            continue
        if len(parts) > 2:
            tree = ast.parse(path.read_text())
            classes = {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}
            if parts[2] not in classes:
                invalid.append(('class_missing', name))
            elif len(parts) > 3 and not any(
                    isinstance(node, ast.FunctionDef) and node.name == parts[3]
                    for node in classes[parts[2]].body):
                invalid.append(('method_missing', name))
    for name in sorted(set(re.findall(r'\bscripts/[A-Za-z0-9_./-]+\.(?:py|sh)', block))):
        if not (root / name).is_file():
            invalid.append(('script_missing', name))
    return invalid


class TestCurrentTestingDocumentation(unittest.TestCase):
    def test_current_code_blocks_have_reachable_commands(self):
        for name in CURRENT_DOCUMENTS:
            source = (ROOT / name).read_text()
            blocks = re.findall(r'<pre[^>]*>(.*?)</pre>', source, re.S) if name.endswith('.html') \
                else re.findall(r'```[^\n]*\n(.*?)```', source, re.S)
            self.assertTrue(blocks, name)
            for block in blocks:
                with self.subTest(document=name):
                    self.assertEqual(invalid_references(html.unescape(block), ROOT), [])

    def test_checker_distinguishes_exact_missing_symbols_and_accepts_valid_control(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'tests').mkdir()
            (root / 'tests/test_fixture.py').write_text('class Example:\n    def test_ok(self): pass\n')
            self.assertEqual(invalid_references('tests.test_fixture.Example.test_ok', root), [])
            for name, reason in (
                ('tests.test_missing', 'module_missing'),
                ('tests.test_fixture.Missing', 'class_missing'),
                ('tests.test_fixture.Example.test_missing', 'method_missing'),
                ('scripts/missing.py', 'script_missing'),
            ):
                with self.subTest(reason=reason):
                    self.assertEqual(invalid_references(name, root), [(reason, name)])
