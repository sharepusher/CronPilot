"""OpenAPI 3.0 documentation checks; never substitutes for semantic review."""
import re

from scripts.api_gates.common import (
    finding,
    operations,
    pointer,
    resolve,
    validate_manifest,
    validate_openapi,
)


def expanded(document, value, trail=()):
    if len(trail) > 64:
        raise ValueError('reference_depth_exceeded')
    if isinstance(value, dict):
        if '$ref' in value:
            if value['$ref'] in trail:
                raise ValueError('recursive_schema_requires_review')
            return expanded(document, resolve(document, value), trail + (value['$ref'],))
        return {k: expanded(document, v, trail) for k, v in value.items()}
    if isinstance(value, list):
        return [expanded(document, v, trail) for v in value]
    return value


def check_documentation(document, metadata):
    errors = validate_openapi(document) + validate_manifest(metadata, 'metadata')
    if errors:
        return errors
    spec = expanded(document, document)
    ops = operations(spec)
    for key in sorted(set(metadata['operations']) - set(ops)):
        errors.append(finding('DOC-01', key, 'metadata_operation_missing'))

    def issue(rule, path, code):
        errors.append(finding(rule, path, code))

    def examples(schema, holder, path):
        from openapi_schema_validator import OAS30Validator, oas30_format_checker

        values = []
        if 'example' in holder:
            values.append(holder['example'])
        values.extend(v['value'] for v in holder.get('examples', {}).values() if 'value' in v)
        if not values:
            issue('DOC-04', path, 'example_missing')
        validator = OAS30Validator(schema, format_checker=oas30_format_checker)
        for value in values:
            for error in validator.iter_errors(value):
                # Deliberately omit instance and raw exception messages (may contain secrets).
                issue('DOC-04', path + pointer(error.absolute_path), 'example_' + str(error.validator))

    for key, operation in ops.items():
        meta = metadata['operations'].get(key)
        if meta is None:
            issue('DOC-01', key, 'operation_metadata_missing')
            meta = {'fields': {}}
        for prop in ('summary', 'description'):
            if not str(operation.get(prop, '')).strip():
                issue('DOC-01', key, prop + '_missing')
        fields_seen = set()

        def field(schema, path, name=None, header=False):
            fields_seen.add(path)
            if name and not header and not re.fullmatch(r'[a-z][a-z0-9_]*', name):
                issue('DOC-02', key + path, 'field_name')
            if schema.get('description', '').strip() in ('', '参数', 'ID', '同上', 'TODO'):
                issue('DOC-02', key + path, 'field_description')
            if 'type' not in schema and not any(k in schema for k in ('allOf', 'oneOf', 'anyOf')):
                issue('DOC-02', key + path, 'field_type')
            info = meta['fields'].get(path)
            if info is None:
                issue('DOC-02', key + path, 'field_metadata_missing')
            else:
                if info['nullable'] != schema.get('nullable', False):
                    issue('DOC-02', key + path, 'nullable_conflict')
                if 'enum' in schema and set(map(str, schema['enum'])) != set(info.get('enum_meanings', {})):
                    issue('DOC-02', key + path, 'enum_meanings_missing')
                if schema.get('x-required-when') != info.get('condition'):
                    issue('DOC-02', key + path, 'condition_conflict')
            children(schema, path)

        def children(schema, path):
            for name, child in schema.get('properties', {}).items():
                field(child, path + '/properties/' + name, name)
            if 'items' in schema:
                field(schema['items'], path + '/items')
            for combinator in ('allOf', 'oneOf', 'anyOf'):
                for index, child in enumerate(schema.get(combinator, [])):
                    children(child, path + '/' + combinator + '/' + str(index))
            if isinstance(schema.get('additionalProperties'), dict):
                field(schema['additionalProperties'], path + '/additionalProperties')

        method, route = key.split(' ', 1)
        parameters = { (p['in'], p['name']): p for p in spec['paths'][route].get('parameters', []) }
        parameters.update({(p['in'], p['name']): p for p in operation.get('parameters', [])})
        for (location, name), param in parameters.items():
            path = '/parameters/' + location + '/' + name
            if 'schema' not in param:
                issue('DOC-02', key + path, 'parameter_content_requires_review')
                continue
            schema = dict(param['schema'])
            schema.setdefault('description', param.get('description', ''))
            field(schema, path, name, location == 'header')
            examples(schema, param if 'example' in param or 'examples' in param else schema, key + path)
        body = operation.get('requestBody')
        if body:
            for media, content in body['content'].items():
                path = '/requestBody/content/' + media
                field(content.get('schema', {}), path)
                examples(content.get('schema', {}), content, key + path)
        responses = operation['responses']
        if not any(str(status).startswith('2') for status in responses):
            issue('DOC-04', key, 'success_response_missing')
        if not any(str(status).startswith(('4', '5')) for status in responses):
            issue('DOC-04', key, 'error_response_missing')
        for status, response in responses.items():
            if not response.get('content') and str(status) not in ('204', '304'):
                issue('DOC-04', key + '/responses/' + str(status), 'response_content_missing')
            for name, header in response.get('headers', {}).items():
                path = '/responses/' + str(status) + '/headers/' + name
                schema = dict(header.get('schema', {}))
                schema.setdefault('description', header.get('description', ''))
                field(schema, path, name, True)
                examples(schema, header, key + path)
            for media, content in response.get('content', {}).items():
                path = '/responses/' + str(status) + '/content/' + media
                field(content.get('schema', {}), path)
                examples(content.get('schema', {}), content, key + path)
        for path in set(meta['fields']) - fields_seen:
            issue('DOC-02', key + path, 'stale_field_metadata')
    return errors
