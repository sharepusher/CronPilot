"""Static retirement checks. Produces review evidence, never deletion authorization."""
from pathlib import Path

from scripts.api_gates.common import digest, finding, validate_manifest

CATEGORIES = {'consumer', 'code', 'monitor', 'config', 'credential', 'table', 'column', 'index', 'documentation'}


def check_retirement(plan, inventory, root):
    errors = validate_manifest(plan, 'retirement')
    if errors:
        return errors, []
    root = Path(root).resolve()
    assets = plan['assets']
    kinds = {asset['kind'] for asset in assets}
    for kind in sorted(CATEGORIES - kinds):
        errors.append(finding('RET-01', '/assets', 'category_unaccounted_' + kind))
    for asset in assets:
        path = '/assets/' + asset['id']
        if asset['shared'] and asset['action'] == 'remove':
            errors.append(finding('RET-04', path, 'shared_asset_removal'))
        if asset['kind'] in ('table', 'column', 'index') and asset['action'] == 'remove':
            required = {'semantics', 'remaining_consumers', 'retention_decision', 'restore_evidence', 'migration_evidence'}
            if not required <= set(asset.get('data_review', {})):
                errors.append(finding('RET-06', path, 'data_removal_evidence_missing'))
        for reference in asset['evidence']:
            file = root / reference
            if root not in file.resolve().parents or file.is_symlink() or not file.is_file():
                errors.append(finding('RET-07', path, 'evidence_missing_or_unsafe'))
    current = {row['method'] + ' ' + row['path'] for row in inventory['routes']}
    for operation in plan['operations']:
        if operation in current:
            errors.append(finding('RET-05', operation, 'retired_route_still_registered'))
    scan = plan.get('scan')
    if not scan or not scan['terms']:
        errors.append(finding('RET-01', '/scan', 'scan_terms_missing'))
        return errors, []
    for operation in plan['operations']:
        if operation.split(' ', 1)[1] not in scan['terms']:
            errors.append(finding('RET-01', operation, 'operation_term_missing'))
    hits, consumed = [], set()
    # Explicit scan roots; no secret/runtime files and no arbitrary regex execution.
    # A supplied file subset must not hide source references. Ignore runtime/secret trees.
    candidates = scan_candidates(root)
    for missing in sorted(candidates - set(scan['files'])):
        errors.append(finding('RET-01', missing, 'scan_coverage_missing'))
    for relative in scan['files']:
        file = root / relative
        if file.is_symlink() or root not in file.resolve().parents or not file.is_file():
            errors.append(finding('RET-01', relative, 'scan_file_missing_or_unsafe'))
            continue
        if file.stat().st_size > 2 * 1024 * 1024:
            errors.append(finding('RET-01', relative, 'scan_file_oversize'))
            continue
        for line_no, line in enumerate(file.read_text().splitlines(), 1):
            if not any(term in line for term in scan['terms']):
                continue
            sha = digest(line.encode())
            hit = {'path': relative, 'line': line_no, 'sha256': sha}
            hits.append(hit)
            identity = (relative, line_no, sha)
            entries = [e for e in scan['historical'] if (e['path'], e['line'], e['sha256']) == identity]
            if len(entries) == 1:
                consumed.add(identity)
            else:
                errors.append(finding('RET-05', relative + ':' + str(line_no), 'unclassified_residual'))
    for entry in scan['historical']:
        if (entry['path'], entry['line'], entry['sha256']) not in consumed:
            errors.append(finding('RET-05', entry['path'], 'stale_historical_reference'))
    return errors, hits


def scan_candidates(root):
    result = set()
    roots = ('app', 'scripts', 'tests', 'doc', 'contracts', '.github', '.cursor')
    for name in roots:
        for file in (Path(root) / name).rglob('*'):
            if file.suffix not in ('.py', '.js', '.html', '.md', '.json', '.yml', '.mdc', '.sh', '.css'):
                continue
            if '__pycache__' in file.parts or 'evidence' in file.parts:
                continue
            if file.is_file():
                result.add(str(file.relative_to(root)))
    for file in Path(root).iterdir():
        if file.is_file() and (file.suffix in ('.py', '.md', '.json', '.yml', '.example')):
            result.add(str(file.relative_to(root)))
    return result
