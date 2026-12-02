"""Export from the real factory under the existing memory-only resource guard."""
import copy
import re
import socket
import tempfile
from pathlib import Path
from unittest.mock import patch


def export_contract():
    import configs
    from scripts.api_gates.common import ROOT

    with tempfile.TemporaryDirectory(prefix='cp-api-contract-') as folder:
        Path(folder, 'conf.ini').write_bytes((ROOT / 'conf.ci.ini').read_bytes())
        # Redirect config reads before importing the application; never read user secrets.
        with patch.object(configs, '_proj_root', folder):
            from config import TestingConfig
            from scripts.smoke_routes import _make_test_app

            with patch.object(TestingConfig, 'init_app', lambda app: None), \
                    patch.object(socket.socket, 'connect', side_effect=RuntimeError('network_forbidden')):
                with _make_test_app() as (app, _):
                    with app.app_context():
                        contract = copy.deepcopy(app.spec)
                    routes = []
                    for route in app.url_map.iter_rules():
                        if (not route.rule.startswith('/api/') and route.rule != '/api'
                                and route.rule not in contract['paths']):
                            continue
                        path = re.sub(r'<(?:[^:<>]+:)?([^<>]+)>', r'{\1}', route.rule)
                        for method in sorted(route.methods):
                            routes.append({'method': method, 'path': path, 'endpoint': route.endpoint,
                                           'automatic': method in ('HEAD', 'OPTIONS'),
                                           'framework': route.endpoint.startswith('openapi.')})
                    from app.api.doc_catalog import DOC_ITEMS
                    catalog = [{'method': item['method'], 'path': item['path'], 'id': item['id']}
                               for item in DOC_ITEMS]
                    resources = copy.deepcopy(app.extensions['smoke_resources'])
    return contract, {'routes': routes, 'catalog': catalog, 'resources': resources}


def coverage(contract, inventory):
    from scripts.api_gates.common import finding, operations

    documented = set(operations(contract))
    actual = [row['method'] + ' ' + row['path'] for row in inventory['routes']
              if not row['automatic'] and not row['framework']]
    result = [finding('DOC-01', key, 'route_not_documented') for key in sorted(set(actual) - documented)]
    result += [finding('DOC-01', key, 'documented_route_missing') for key in sorted(documented - set(actual))]
    result += [finding('DOC-01', key, 'duplicate_route') for key in sorted(set(actual)) if actual.count(key) > 1]
    all_routes = {row['method'] + ' ' + row['path'] for row in inventory['routes']}
    result += [finding('DOC-01', row['id'], 'catalog_route_missing') for row in inventory['catalog']
               if row['method'] + ' ' + row['path'] not in all_routes]
    return result
