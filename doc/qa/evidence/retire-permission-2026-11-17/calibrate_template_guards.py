"""Run the production matrix against in-memory Jinja mutations; never edit product bytes."""
import json
import sys
import unittest
from pathlib import Path

from jinja2 import ChoiceLoader, DictLoader

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))

from tests.test_retire_button_permissions import TestRetireButtonPermissions as Fixture


def main():
    Fixture.setUpClass()
    results = []
    try:
        app = Fixture.app
        loader = app.jinja_env.loader
        name = 'redesign/_dashboard_rows.html'
        source = loader.get_source(app.jinja_env, name)[0]
        cases = (
            ('positive', source, None),
            ('normal_permission_removed', source.replace("{% if has_perm('cron:retire') %}",
                                                        '{% if true %}', 1), 'operator'),
            ('orphan_permission_removed', source.replace("{% if has_perm('cron:retire') and item.status != -1 %}",
                                                        '{% if item.status != -1 %}', 1), 'operator'),
            ('orphan_state_removed', source.replace("{% if has_perm('cron:retire') and item.status != -1 %}",
                                                   "{% if has_perm('cron:retire') %}", 1), 'admin'),
        )
        for label, text, role in cases:
            if label != 'positive' and text == source:
                raise RuntimeError('mutation_not_applied:' + label)
            app.jinja_env.loader = ChoiceLoader([DictLoader({name: text}), loader])
            app.jinja_env.cache.clear()
            result = unittest.TestResult()
            Fixture('test_role_state_orphan_matrix_for_full_and_partial_rows').run(result)
            if result.errors:
                raise RuntimeError('unrelated_test_error:' + label + str(result.errors))
            if role:
                if not result.failures or not all('AssertionError: 1 != 0' in trace
                                                 and "role='%s'" % role in str(test)
                                                 for test, trace in result.failures):
                    raise RuntimeError('wrong_negative_failure:' + label + str(result.failures))
            elif result.failures:
                raise RuntimeError('positive_failed')
            results.append({'case': label, 'status': 'PASS', 'target_failures': len(result.failures)})
        app.jinja_env.loader = loader
        app.jinja_env.cache.clear()
    finally:
        Fixture.tearDownClass()
    print(json.dumps(results, indent=2))


if __name__ == '__main__':
    main()
