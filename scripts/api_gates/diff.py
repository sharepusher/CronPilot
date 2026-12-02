"""Conservative directional diff: uncertainty requires review, never silent compatibility."""
from scripts.api_gates.common import finding, operations, pointer, validate_openapi
from scripts.api_gates.documentation import expanded


def compare_contracts(base, head, release_notes=''):
    errors = validate_openapi(base) + validate_openapi(head)
    if errors:
        return errors
    base, head = expanded(base, base), expanded(head, head)
    before, after = operations(base), operations(head)
    result = []
    fields_changed = False

    def visit(old, new, path):
        nonlocal fields_changed
        if old == new:
            return
        if isinstance(old, dict) and isinstance(new, dict):
            for key in sorted(set(old) | set(new)):
                at = path + (key,)
                if key in old and key in new and old[key] == new[key]:
                    continue
                if key in ('summary', 'description', 'example', 'examples'):
                    # Documentation changes still need semantic review, but not protocol breaking flags.
                    continue
                count_before = len(result)
                if key not in new:
                    result.append(finding('DOC-05', pointer(at), 'removed_requires_review'))
                elif key not in old:
                    result.append(finding('DOC-05', pointer(at), 'added_requires_review'))
                else:
                    visit(old[key], new[key], at)
                if len(result) > count_before and (
                        key == 'properties' or 'properties' in at or key in ('type', 'required', 'enum')):
                    fields_changed = True
        elif isinstance(old, list) and isinstance(new, list) and path[-1] not in ('required', 'enum'):
            for index in range(max(len(old), len(new))):
                if index >= len(old) or index >= len(new):
                    fields_changed = True
                    result.append(finding('DOC-05', pointer(path + (index,)), 'list_member_changed'))
                else:
                    visit(old[index], new[index], path + (index,))
        else:
            code = 'changed_requires_review'
            if path[-1] == 'required' and isinstance(old, list) and isinstance(new, list):
                code = 'required_set_changed'
            elif path[-1] == 'enum':
                code = 'request_enum_changed' if 'responses' not in path else 'response_enum_changed'
            elif path[-1] == 'default':
                code = 'default_changed'
            result.append(finding('DOC-05', pointer(path), code))
            if path[-1] in ('type', 'required', 'enum'):
                fields_changed = True

    for key in sorted(set(before) | set(after)):
        if key not in before:
            result.append(finding('DOC-05', key, 'operation_added_requires_review'))
        elif key not in after:
            result.append(finding('DOC-05', key, 'operation_removed_requires_review'))
        else:
            route = key.split(' ', 1)[1]
            # Include inherited parameters and global security, not only operation-local declarations.
            old, new = dict(before[key]), dict(after[key])
            for doc, op in ((base, old), (head, new)):
                op.setdefault('security', doc.get('security', []))
                op['path_parameters'] = doc['paths'][route].get('parameters', [])
            visit(old, new, (key,))
    if base.get('components', {}).get('securitySchemes') != head.get('components', {}).get('securitySchemes'):
        result.append(finding('DOC-05', '/components/securitySchemes', 'security_definition_changed'))
    if fields_changed and '⚠️ API Breaking Change' not in release_notes:
        result.append(finding('DOC-05', '/RELEASE_NOTES.md', 'breaking_change_marker_missing'))
    return result
