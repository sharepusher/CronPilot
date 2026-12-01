"""Bounded JSON inputs, local references and schema diagnostics."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
METHODS = {'get', 'post', 'put', 'patch', 'delete', 'options', 'head', 'trace'}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load(path):
    path = Path(path)
    if path.is_symlink() or path.stat().st_size > 8 * 1024 * 1024:
        raise ValueError('unsafe_or_oversize_input')

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('duplicate_json_key')
            result[key] = value
        return result

    return json.loads(path.read_text(), object_pairs_hook=unique,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite_json')))


def pointer(parts):
    return '/' + '/'.join(str(p).replace('~', '~0').replace('/', '~1') for p in parts)


def finding(rule, path, code):
    return {'rule': rule, 'path': path, 'code': code}


def walk(value, path=()):
    yield path, value
    if isinstance(value, dict):
        for key, child in value.items():
            yield from walk(child, path + (key,))
    elif isinstance(value, list):
        for key, child in enumerate(value):
            yield from walk(child, path + (key,))


def resolve(document, value):
    seen = set()
    while isinstance(value, dict) and '$ref' in value:
        ref = value['$ref']
        if not isinstance(ref, str) or not ref.startswith('#/') or ref in seen:
            raise ValueError('unsupported_or_cyclic_reference')
        seen.add(ref)
        value = document
        for part in ref[2:].split('/'):
            value = value[part.replace('~1', '/').replace('~0', '~')]
    return value


def references(document):
    # Do this before any third-party validator: it must never fetch remote references.
    for _, value in walk(document):
        if isinstance(value, dict) and '$ref' in value:
            resolve(document, value)


def operations(document):
    return {method.upper() + ' ' + path: operation
            for path, item in document.get('paths', {}).items()
            for method, operation in resolve(document, item).items() if method in METHODS}


def validate_manifest(value, kind):
    from jsonschema import Draft202012Validator, FormatChecker

    schema = load(ROOT / 'contracts/api/schemas' / (kind + '.schema.json'))
    Draft202012Validator.check_schema(schema)
    errors = [finding('MANIFEST', pointer(e.absolute_path), e.validator)
              for e in Draft202012Validator(schema, format_checker=FormatChecker()).iter_errors(value)]
    if not errors and kind == 'retirement':
        from datetime import datetime

        window = value['window']
        if datetime.fromisoformat(window['start'].replace('Z', '+00:00')) >= datetime.fromisoformat(
                window['end'].replace('Z', '+00:00')):
            errors.append(finding('MANIFEST', '/window', 'invalid_window'))
        ids = [asset['id'] for asset in value['assets']]
        if len(ids) != len(set(ids)):
            errors.append(finding('MANIFEST', '/assets', 'duplicate_asset_id'))
    return errors


def validate_openapi(document):
    from openapi_spec_validator import OpenAPIV30SpecValidator

    if not isinstance(document, dict) or document.get('openapi') not in ('3.0.0', '3.0.1', '3.0.2', '3.0.3'):
        raise ValueError('unsupported_openapi_version')
    references(document)
    return [finding('DOC-01', pointer(e.absolute_path), 'invalid_openapi')
            for e in OpenAPIV30SpecValidator(document).iter_errors()]
