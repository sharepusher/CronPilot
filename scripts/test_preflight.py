#!/usr/bin/env python3
"""Read-only repository/runtime preflight; never a test runner or resource allocator."""
import argparse
import hashlib
import importlib.metadata
import json
import os
import subprocess
import sys
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEPENDENCIES = ('Flask', 'SQLAlchemy', 'PyMySQL', 'requests')
SOURCE_ROOTS = ('app/', 'datas/model/', 'tests/', 'scripts/', '.github/workflows/', '.cursor/rules/')
SOURCE_SUFFIXES = {'.py', '.js', '.cjs', '.html', '.yml', '.mdc', '.sh', '.css', '.svg'}
SOURCE_FILES = {'AGENTS.md', '.gitignore', 'config.py', 'configs.py', 'requirements.txt', 'requirements-core.txt',
                'requirements-test-browser.txt', 'requirements-doc-evidence.txt', 'conf.ci.ini'}


class PreflightError(Exception):
    pass


def _git(root, *arguments):
    # status may otherwise refresh the index; partial repositories may lazily fetch.
    # Restrict this child only, preserving the user's Git configuration/environment.
    environment = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_ALLOW_PROTOCOL='')
    result = subprocess.run(['git', '-c', 'core.fsmonitor=false', *arguments], cwd=root,
                            env=environment, capture_output=True, timeout=30)
    if result.returncode:
        raise PreflightError('git_metadata_unavailable')
    return result.stdout.decode('utf-8')


def inspect_environment(root):
    """Read file bytes/installed distribution metadata, without importing the application."""
    root = root.resolve()
    if not (root / 'app/__init__.py').is_file() or not (root / 'conf.ci.ini').is_file():
        raise PreflightError('repository_prerequisites_missing')
    if not (3, 10) <= sys.version_info[:2] <= (3, 11):
        raise PreflightError('unsupported_python')
    if Path(_git(root, 'rev-parse', '--show-toplevel').strip()).resolve() != root:
        raise PreflightError('repository_root_mismatch')
    head = _git(root, 'rev-parse', 'HEAD').strip()
    _git(root, 'show', head + ':app/__init__.py')
    versions = {}
    for name in DEPENDENCIES:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            raise PreflightError('installed_dependency_missing:' + name) from None
    sources, source_modes = {}, {}
    for name in sorted(set(_git(root, 'ls-files', '-z', '--cached', '--others', '--exclude-standard').split('\0'))):
        if name not in SOURCE_FILES and not (
                name.startswith(SOURCE_ROOTS) and Path(name).suffix in SOURCE_SUFFIXES):
            continue
        path = root / name
        if path.is_symlink() or not path.is_file():
            raise PreflightError('source_missing_or_symlink')
        sources[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        source_modes[name] = path.stat().st_mode & 0o777
    return {'root': str(root), 'head': head, 'dirty': bool(_git(root, 'status', '--porcelain')),
            'python': sys.version.split()[0], 'dependencies': versions, 'source_sha256': sources,
            'source_modes': source_modes}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output-dir', type=Path, required=True, help='new or empty evidence directory')
    args = parser.parse_args(argv)
    output = args.output_dir.resolve()
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        print('ERROR: evidence_directory_not_empty', file=sys.stderr)
        return 2
    output.mkdir(parents=True, exist_ok=True)
    local_time = timezone(timedelta(hours=8))
    manifest = {'schema_version': 1, 'run_id': str(uuid.uuid4()),
                'started_at': datetime.now(local_time).isoformat(), 'timezone': 'Asia/Shanghai',
                'layer': 'preflight', 'scope': 'metadata_only', 'required': True,
                'command': ['scripts/test_preflight.py', '--root', str(args.root.resolve()),
                            '--output-dir', str(output)], 'cwd': str(Path.cwd()),
                'resource_targets': [], 'resource_targets_verified': False,
                'tests': {'executed': 0, 'status': 'NOT_RUN'},
                'boundary': 'No app imports, DB/network connections, dependency installs or service lifecycle.'}
    try:
        manifest['environment'] = inspect_environment(args.root)
        manifest.update(status='PASS', reason='preflight_complete', exit_code=0)
    except PreflightError as exc:
        manifest.update(status='NOT_RUN', reason=str(exc), exit_code=2)
    except Exception:
        manifest.update(status='ERROR', reason='preflight_internal_error', exit_code=2)
    manifest['finished_at'] = datetime.now(local_time).isoformat()
    (output / 'run-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n')
    print(json.dumps({key: manifest[key] for key in ('run_id', 'status', 'reason', 'exit_code')}))
    return manifest['exit_code']


if __name__ == '__main__':
    raise SystemExit(main())
