"""Prevent obsolete UI selectors in tests without banning protocol version strings.

The one exception exercises the existing production context-processor contract,
not a second application UI. Static checks complement the real smoke execution.
"""
import ast
import contextlib
import io
import sys
import unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
CONTEXT_COOKIE_METHODS = frozenset((
    'test_classic_mode_cookie', 'test_console_mode_cookie',
    'test_console_dark_combo', 'test_invalid_ui_mode_falls_back',
    'test_empty_string_cookie_falls_back',
))


def find_ui_residue(source, filename):
    """Recognize literal cookie writes and Flask g/session assignments.

    Syntax errors propagate: an unparseable source is never a clean result.
    This is a source contract, not general interprocedural data-flow analysis.
    """
    tree = ast.parse(source, filename=filename)
    g_names, session_names = {'g'}, {'session'}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == 'flask':
            for alias in node.names:
                if alias.name == 'g':
                    g_names.add(alias.asname or alias.name)
                elif alias.name == 'session':
                    session_names.add(alias.asname or alias.name)
        if isinstance(node, (ast.With, ast.AsyncWith)):
            for item in node.items:
                call = item.context_expr
                if (isinstance(call, ast.Call) and isinstance(call.func, ast.Attribute)
                        and call.func.attr == 'session_transaction'
                        and isinstance(item.optional_vars, ast.Name)):
                    session_names.add(item.optional_vars.id)

    violations = []

    class Visitor(ast.NodeVisitor):
        def __init__(self):
            self.scopes = []

        def visit_ClassDef(self, node):
            self.scopes.append(node.name)
            self.generic_visit(node)
            self.scopes.pop()

        def visit_FunctionDef(self, node):
            self.scopes.append(node.name)
            self.generic_visit(node)
            self.scopes.pop()

        visit_AsyncFunctionDef = visit_FunctionDef

        def visit_Call(self, node):
            func = node.func
            if isinstance(func, ast.Attribute) and func.attr in ('set_cookie', 'add_cookies'):
                literals = {n.value for n in ast.walk(node)
                            if isinstance(n, ast.Constant) and isinstance(n.value, str)}
                if 'cp_ui_version' in literals:
                    violations.append((node.lineno, 'obsolete_version_cookie'))
                allowed = (filename == 'tests/test_ui_mode.py' and len(self.scopes) == 2
                           and self.scopes[0] == 'TestUiModeContextProcessor'
                           and self.scopes[1] in CONTEXT_COOKIE_METHODS)
                if 'cp_ui_mode' in literals and not allowed:
                    violations.append((node.lineno, 'obsolete_mode_cookie'))
            if (isinstance(func, ast.Attribute) and func.attr == 'update'
                    and isinstance(func.value, ast.Name) and func.value.id in session_names):
                keys = [kw.arg for kw in node.keywords]
                for arg in node.args:
                    if isinstance(arg, ast.Dict):
                        keys += [key.value for key in arg.keys if isinstance(key, ast.Constant)]
                if 'ui_version' in keys:
                    violations.append((node.lineno, 'obsolete_session_version'))
            self.generic_visit(node)

        def visit_Attribute(self, node):
            if (isinstance(node.ctx, ast.Store) and node.attr == 'ui_version'
                    and isinstance(node.value, ast.Name) and node.value.id in g_names):
                violations.append((node.lineno, 'obsolete_g_version'))
            self.generic_visit(node)

        def visit_Subscript(self, node):
            key = node.slice
            if isinstance(key, ast.Index):  # Python 3.8 AST compatibility
                key = key.value
            if (isinstance(node.ctx, ast.Store) and isinstance(node.value, ast.Name)
                    and node.value.id in session_names
                    and isinstance(key, ast.Constant) and key.value == 'ui_version'):
                violations.append((node.lineno, 'obsolete_session_version'))
            self.generic_visit(node)

    Visitor().visit(tree)
    return sorted(violations)


class TestUiResidueGuard(unittest.TestCase):
    def test_current_test_and_verification_sources_have_no_obsolete_writes(self):
        violations = []
        for folder in ('tests', 'scripts'):
            for path in sorted((ROOT / folder).rglob('*.py')):
                relative = path.relative_to(ROOT).as_posix()
                violations += [(relative, line, reason) for line, reason in
                               find_ui_residue(path.read_text(encoding='utf-8'), relative)]
        self.assertEqual(violations, [])

    def test_each_obsolete_input_has_a_cause_specific_negative_control(self):
        cases = (
            ("c.set_cookie('cp_ui_version', 'v2')", 'obsolete_version_cookie'),
            ("c.add_cookies([{'name': 'cp_ui_version', 'value': 'v2'}])", 'obsolete_version_cookie'),
            ("c.add_cookies([{'name': n, 'value': v} for n,v in [('cp_ui_version','v2')]])",
             'obsolete_version_cookie'),
            ("c.set_cookie('cp_ui_mode', 'classic')", 'obsolete_mode_cookie'),
            ("from flask import g as _g\n_g.ui_version = 'v2'", 'obsolete_g_version'),
            ("with client.session_transaction() as sess:\n    sess['ui_version'] = 'v2'",
             'obsolete_session_version'),
            ("from flask import session as state\nstate['ui_version'] = 'v2'",
             'obsolete_session_version'),
            ("session.update(ui_version='v2')", 'obsolete_session_version'),
            ("session.update({'ui_version': 'v2'})", 'obsolete_session_version'),
        )
        for source, reason in cases:
            with self.subTest(source=source):
                self.assertEqual([v[1] for v in find_ui_residue(source, 'tests/probe.py')], [reason])

    def test_protocol_versions_theme_sidebar_and_unrelated_fields_are_allowed(self):
        source = """
salt = 'cron-status-retry-v1'
salt_api = 'cron-status-api-retry-v1'
username = 'v1'
url = 'http://api.example.com/v1'
v1, v2 = 1, 2
metadata['ui_version'] = 'evidence-schema-v2'
c.set_cookie('cp_theme', 'dark')
c.set_cookie('cp_sidebar_collapsed', '1')
"""
        self.assertEqual(find_ui_residue(source, 'tests/probe.py'), [])

    def test_mode_cookie_exception_is_bound_to_module_class_and_existing_method(self):
        source = """class TestUiModeContextProcessor:
    def test_classic_mode_cookie(self):
        c.set_cookie('cp_ui_mode', 'classic')
"""
        self.assertEqual(find_ui_residue(source, 'tests/test_ui_mode.py'), [])
        self.assertTrue(find_ui_residue(source, 'tests/probe.py'))
        self.assertTrue(find_ui_residue(source.replace('test_classic_mode_cookie', 'new_case'),
                                        'tests/test_ui_mode.py'))
        self.assertTrue(find_ui_residue(source.replace('TestUiModeContextProcessor', 'OtherClass'),
                                        'tests/test_ui_mode.py'))
        self.assertTrue(find_ui_residue(source.replace('cp_ui_mode', 'cp_ui_version'),
                                        'tests/test_ui_mode.py'))

    def test_syntax_error_is_not_misreported_as_no_residue(self):
        with self.assertRaises(SyntaxError):
            find_ui_residue('def broken(', 'tests/probe.py')


class TestSingleUiSmokeContract(unittest.TestCase):
    def test_removed_cli_options_fail_before_app_or_live_service_initialization(self):
        from scripts import smoke_routes

        for value in ('all', 'v1', 'v2'):
            with self.subTest(value=value), \
                    patch.object(sys, 'argv', ['smoke_routes.py', '--ui', value]), \
                    patch.object(smoke_routes, '_make_test_app') as app, \
                    patch.object(smoke_routes, '_run_live_smoke') as live, \
                    contextlib.redirect_stderr(io.StringIO()) as errors:
                with self.assertRaises(SystemExit) as error:
                    smoke_routes.main()
                self.assertEqual(error.exception.code, 2)
                self.assertIn('unrecognized arguments: --ui', errors.getvalue())
                app.assert_not_called()
                live.assert_not_called()

    def test_help_describes_current_interface_without_version_option(self):
        from scripts import smoke_routes

        with patch.object(sys, 'argv', ['smoke_routes.py', '--help']), \
                contextlib.redirect_stdout(io.StringIO()) as output:
            with self.assertRaises(SystemExit) as error:
                smoke_routes.main()
        self.assertEqual(error.exception.code, 0)
        self.assertNotIn('--ui', output.getvalue())
        self.assertIn('--check', output.getvalue())

    def test_real_smoke_observes_every_declared_scenario_once(self):
        from scripts import smoke_routes

        groups = ('ROUTES_PAGES', 'ROUTES_RBAC_GET', 'ROUTES_WITH_DATA', 'ROUTES_API',
                  'ROUTES_API_WITH_DATA', 'ROUTES_ERROR', 'ROUTES_POST_FORMS')
        expected = Counter((row[0], row[-1]) for group in groups for row in getattr(smoke_routes, group))
        self.assertTrue(expected)
        self.assertTrue(all(count == 1 for count in expected.values()))
        check = smoke_routes._check_result
        with patch.object(smoke_routes, '_check_result', wraps=check) as observed:
            passed, failed, errors = smoke_routes._run_internal_smoke()
        actual = Counter((call.args[4].split(' ', 1)[0], call.args[4].rsplit(' (', 1)[1][:-1])
                         for call in observed.call_args_list)
        self.assertEqual(actual, expected)
        self.assertEqual((passed, failed, errors), (sum(expected.values()), 0, []))


if __name__ == '__main__':
    unittest.main()
