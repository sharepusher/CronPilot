"""Private acceptance allocations. A path/port/name is never an ownership capability."""
import hashlib
import json
import os
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path

_OWNERS = {}


class ResourceError(ValueError):
    pass


def safe_output(path, source):
    """Reject protected trees and links before creating evidence, including linked parents."""
    path = Path(os.path.abspath(str(path)))
    source = Path(source).resolve()
    for parent in (path,) + tuple(path.parents):
        if parent.is_symlink():
            raise ResourceError('output_symlink')
    if path == source or any(path == source / p or source / p in path.parents
                             for p in ('app', 'datas', 'doc', 'scripts', 'tests', '.git')):
        raise ResourceError('output_protected')
    if path.exists() and (not path.is_dir() or any(path.iterdir())):
        raise ResourceError('output_not_empty')
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    return path


class OwnedWorkspace:
    """In-process handle, inode and nonce; never adopt an existing directory."""
    def __init__(self):
        self.events = ['cleanup_registered']
        self.closed = False
        self.children = []
        self.secrets = []
        self.root = Path(tempfile.mkdtemp(prefix='cronpilot-acceptance-')).resolve()
        self.identity = self.root.stat().st_dev, self.root.stat().st_ino
        self.nonce = uuid.uuid4().hex
        self.marker = self.root / '.acceptance-owner'
        try:
            self.marker.write_text(self.nonce)
            self.marker.chmod(0o600)
            _OWNERS[id(self)] = self
            self.events.append('allocated')
            self.record('workspace_allocated', root=str(self.root), inode=list(self.identity))
        except BaseException:
            if (not self.root.is_symlink() and self.root.exists()
                    and (self.root.stat().st_dev, self.root.stat().st_ino) == self.identity):
                shutil.rmtree(self.root)
            self.closed = True
            _OWNERS.pop(id(self), None)
            raise

    def verify(self):
        if _OWNERS.get(id(self)) is not self or self.closed or self.root.is_symlink() or not self.root.is_dir():
            raise ResourceError('workspace_identity_changed')
        s = self.root.stat()
        if (s.st_dev, s.st_ino) != self.identity:
            raise ResourceError('workspace_identity_changed')
        if (self.marker.is_symlink() or not self.marker.is_file()
                or self.marker.stat().st_nlink != 1 or self.marker.read_text() != self.nonce):
            raise ResourceError('workspace_marker_changed')
        # Recursive removal must never traverse an unexpected link/mount.
        for base, dirs, files in os.walk(self.root, followlinks=False):
            for name in dirs + files:
                p = Path(base) / name
                s = p.lstat()
                if stat.S_ISLNK(s.st_mode) or s.st_dev != self.identity[0]:
                    raise ResourceError('workspace_link_or_mount')
                if stat.S_ISREG(s.st_mode) and s.st_nlink != 1:
                    raise ResourceError('workspace_hardlink')

    def snapshot(self, source):
        """Curated bytes, not cp -a; exclude all user runtime/config/credentials."""
        self.verify()
        source = Path(source).resolve()
        manifest = {}
        top_files = {'config.py', 'configs.py', 'manage.py', 'gun.py', 'Dockerfile', '.dockerignore',
                     'conf.ini.example', 'conf.ci.ini', 'conf.local.sqlite.example',
                     'requirements.txt', 'requirements-core.txt', 'requirements-test-browser.txt',
                     'requirements-doc-evidence.txt', 'pyproject.toml', 'AGENTS.md', 'VERSION'}
        roots = ('app', 'scripts', 'tests', 'migrations', 'datas/model', 'datas/utils', 'doc')
        candidates = [source / name for name in top_files if (source / name).exists()]
        if (source / 'datas/__init__.py').exists():
            candidates.append(source / 'datas/__init__.py')
        for folder in roots:
            root = source / folder
            if not root.exists():
                continue
            for base, dirs, files in os.walk(root, followlinks=False):
                dirs[:] = [d for d in dirs if d not in ('__pycache__', 'evidence', 'node_modules', '.git')]
                for d in dirs:
                    if (Path(base) / d).is_symlink():
                        raise ResourceError('source_symlink')
                candidates += [Path(base) / n for n in files if not n.endswith(('.pyc', '.pyo'))]
        work = self.root / 'source'
        work.mkdir()
        for p in sorted(set(candidates)):
            if p.is_symlink() or not p.is_file() or p.stat().st_nlink != 1:
                raise ResourceError('source_link_or_nonfile')
            name = p.relative_to(source).as_posix()
            data = p.read_bytes()
            mode = p.stat().st_mode & 0o777
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            target.chmod(mode)
            manifest[name] = {'sha256': hashlib.sha256(data).hexdigest(), 'mode': mode}
        self.source, self.work, self.manifest = source, work, manifest
        self.metadata = {'source_kind': 'git_worktree' if (source / '.git').exists() else 'extracted_source',
                         'head': None, 'dirty': None}
        if self.metadata['source_kind'] == 'git_worktree':
            git_env = dict(os.environ, GIT_OPTIONAL_LOCKS='0', GIT_ALLOW_PROTOCOL='')
            for key, args in (('head', ['rev-parse', 'HEAD']), ('dirty', ['status', '--porcelain'])):
                value = subprocess.run(['git', '-c', 'core.fsmonitor=false'] + args, cwd=source,
                                       env=git_env, capture_output=True, timeout=20)
                if value.returncode:
                    raise ResourceError('source_provenance_unavailable')
                self.metadata[key] = bool(value.stdout) if key == 'dirty' else value.stdout.decode().strip()
        self.events.append('source_copied')
        return work

    def record(self, event, **identity):
        """Durable nonsecret creation/cleanup receipt, never a re-adoption capability."""
        self.verify()
        data = json.dumps(dict(event=event, owner_pid=os.getpid(), **identity)) + '\n'
        descriptor = os.open(str(self.root / 'ownership-journal.jsonl'),
                             os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            payload = data.encode()
            if os.write(descriptor, payload) != len(payload):
                raise ResourceError('ownership_journal_incomplete')
            os.fsync(descriptor)
        finally:
            os.close(descriptor)

    def verify_source(self):
        for name, expected in self.manifest.items():
            p = self.source / name
            if (p.is_symlink() or not p.is_file() or p.stat().st_nlink != 1
                    or p.stat().st_mode & 0o777 != expected['mode']
                    or hashlib.sha256(p.read_bytes()).hexdigest() != expected['sha256']):
                raise ResourceError('source_changed')

    def spawn(self, argv, env=None, cwd=None):
        self.verify()
        # Register the slot before Popen; no shell, no inherited process-group signalling.
        number = len(self.children)
        record = {'child': None, 'state': 'planned', 'readers': [], 'reader_errors': [], 'logs': []}
        self.children.append(record)
        self.record('child_planned', slot=number, executable=Path(str(argv[0])).name)
        secrets = list(self.secrets) + [value for key, value in (env or {}).items()
                                       if value and any(word in key.upper() for word in ('SECRET', 'PASSWORD', 'TOKEN'))]
        streams = []
        child = None
        previous = signal.pthread_sigmask(signal.SIG_BLOCK, {signal.SIGINT, signal.SIGTERM})
        try:
            for name in ('stdout', 'stderr'):
                path = self.root / ('child-%03d.%s.log' % (number, name))
                descriptor = os.open(str(path), os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                streams.append(os.fdopen(descriptor, 'w', encoding='utf-8'))
                record['logs'].append(path)
            bootstrap = ('import os,signal,sys;signal.pthread_sigmask(signal.SIG_UNBLOCK,'
                         '{signal.SIGINT,signal.SIGTERM});os.execvpe(sys.argv[1],sys.argv[1:],os.environ)')
            child = subprocess.Popen([sys.executable, '-B', '-c', bootstrap, *argv],
                                     cwd=cwd or self.work, env=env, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, encoding='utf-8', errors='replace',
                                     start_new_session=True)
            record.update(child=child, state='created')
            self.record('child_created', slot=number, pid=child.pid)
            for pipe, stream in zip((child.stdout, child.stderr), streams):
                reader = threading.Thread(target=self._drain, args=(pipe, stream, secrets, record), daemon=True)
                record['readers'].append(reader)
                reader.start()
        except BaseException:
            for index, stream in enumerate(streams):
                if index >= len(record['readers']) or not record['readers'][index].is_alive():
                    stream.close()
                    if child is not None:
                        (child.stdout if index == 0 else child.stderr).close()
            raise
        finally:
            signal.pthread_sigmask(signal.SIG_SETMASK, previous)
        self.events.append('child_created')
        return child

    @staticmethod
    def _drain(pipe, stream, secrets, record):
        try:
            with pipe, stream:
                for line in pipe:
                    for secret in secrets:
                        line = line.replace(secret, '<redacted>')
                    stream.write(line)
                    stream.flush()
        except Exception:
            record['reader_errors'].append('child_log_write_failed')

    def export_logs(self, output):
        self.verify()
        target = Path(output) / 'child-logs'
        target.mkdir(exist_ok=True)
        for record in self.children:
            for path in record.get('logs', []):
                if path.exists():
                    shutil.copyfile(path, target / path.name)
        for name in ('docker-diagnostics.jsonl', 'ownership-journal.jsonl'):
            diagnostic = self.root / name
            if diagnostic.exists():
                shutil.copyfile(diagnostic, Path(output) / diagnostic.name)

    def stop(self, child):
        if not any(r['child'] is child for r in self.children):
            raise ResourceError('child_not_owned')
        receipt_error = None
        try:
            self.record('child_cleanup_intent', pid=child.pid)
        except Exception as error:
            receipt_error = error
        # Popen retains an unreaped direct child. Never look up or adopt a PID by port.
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=10)
        for record in self.children:
            if record['child'] is child:
                for reader in record.get('readers', []):
                    reader.join(timeout=5)
                    if reader.is_alive():
                        raise ResourceError('child_log_drain_timeout')
                if record.get('reader_errors'):
                    raise ResourceError('child_log_write_failed')
        self.events.append('child_reaped')
        try:
            self.record('child_reaped', pid=child.pid, exit_code=child.poll())
        except Exception as error:
            receipt_error = error
        if receipt_error is not None:
            if isinstance(receipt_error, InterruptedError):
                raise receipt_error
            raise ResourceError('child_journal_failed') from None

    def close(self, retain=False, evidence=None):
        if self.closed:
            return
        errors = []
        for record in reversed(self.children):
            if record['child'] is not None:
                try:
                    self.stop(record['child'])
                except Exception:
                    errors.append('child_cleanup_error')
        try:
            self.verify()
        except Exception:
            errors.append('workspace_identity_error')
        if errors:
            raise ResourceError(','.join(errors))
        self.record('workspace_cleanup_intent', retained=retain)
        if evidence is not None:
            self.export_logs(evidence)
        if retain:
            self.events.append('retained_private_configuration')
        else:
            shutil.rmtree(self.root)
            self.events.append('removed')
        self.closed = True
        _OWNERS.pop(id(self), None)


class OwnedContainer:
    """Single daemon, nonce labels, immutable image and mount checks for every action.

    Compose uses a generated private model; removal addresses verified IDs only.
    No default-project down, fixed-name rm, pull, prune or shared-image deletion.
    """
    def __init__(self, owner, image, compose=False):
        self.owner, self.image, self.compose = owner, image, compose
        self.name = 'cp-acceptance-' + owner.nonce
        self.container_id = None
        self.creation_intent = False
        self.networks = []
        self.events = ['cleanup_registered']
        self.env = {k: os.environ[k] for k in ('PATH', 'DOCKER_HOST', 'DOCKER_CONTEXT', 'DOCKER_API_VERSION', 'HOME') if k in os.environ}
        self.daemon = self._call('info', '--format', '{{.ID}}').strip()
        if not self.daemon:
            raise ResourceError('docker_daemon_identity_missing')
        self.image_id = self._json('image', 'inspect', image)[0]['Id']
        self.events.append('daemon_image_pinned')
        self.owner.record('container_prepared', daemon=self.daemon, image=self.image_id, name=self.name)

    def _call(self, *args, timeout=60, input_bytes=None):
        try:
            result = subprocess.run(['docker', *args], env=self.env, input=input_bytes,
                                    capture_output=True, timeout=timeout)
        except InterruptedError:
            raise
        except (OSError, subprocess.TimeoutExpired):
            raise ResourceError('docker_command_unavailable_or_timeout') from None
        if result.returncode:
            owner = getattr(self, 'owner', None)
            if owner is not None:
                owner.verify()
                detail = (result.stdout + result.stderr).decode('utf-8', errors='replace')
                for secret in owner.secrets:
                    detail = detail.replace(secret, '<redacted>')
                with (owner.root / 'docker-diagnostics.jsonl').open('a') as stream:
                    stream.write(json.dumps({'operation': args[0], 'exit_code': result.returncode,
                                             'detail': detail}) + '\n')
            raise ResourceError('docker_command_failed:' + args[0])
        return (result.stdout + (result.stderr if args[0] == 'logs' else b'')).decode('utf-8')

    def _json(self, *args):
        try:
            return json.loads(self._call(*args))
        except (json.JSONDecodeError, KeyError):
            raise ResourceError('docker_response_invalid') from None

    def check_daemon(self):
        if self._call('info', '--format', '{{.ID}}').strip() != self.daemon:
            raise ResourceError('docker_daemon_changed')

    def verify(self):
        self.owner.verify()
        self.check_daemon()
        if not self.container_id:
            raise ResourceError('container_not_created')
        info = self._json('inspect', self.container_id)[0]
        if (info['Id'] != self.container_id or info['Image'] != self.image_id
                or info['Config'].get('Labels', {}).get('cronpilot.acceptance.nonce') != self.owner.nonce
                or info['Name'].lstrip('/') != self.name):
            raise ResourceError('container_identity_changed')
        mounts = info.get('Mounts', [])
        if len(mounts) != 1 or mounts[0].get('Source') != str(self.owner.root) or mounts[0].get('Destination') != '/owned':
            raise ResourceError('container_mount_changed')
        ports = info.get('HostConfig', {}).get('PortBindings', {}).get('5860/tcp')
        if not ports or any(p['HostIp'] != '127.0.0.1' for p in ports):
            raise ResourceError('container_port_binding_changed')
        return info

    def reconcile(self):
        if not self.creation_intent:
            return
        self.check_daemon()
        ids = self._call('ps', '-aq', '--filter', 'label=cronpilot.acceptance.nonce=' + self.owner.nonce).split()
        if len(ids) > 1:
            raise ResourceError('container_ambiguous')
        if ids:
            found = self._json('inspect', ids[0])[0]['Id']
            if self.container_id is not None and found != self.container_id:
                raise ResourceError('container_reconciliation_identity_changed')
            self.container_id = found
            self.verify()
            self.owner.record('container_reconciled', id=self.container_id, daemon=self.daemon,
                              image=self.image_id, name=self.name)
        if self.compose:
            ids = self._call('network', 'ls', '-q', '--filter', 'label=cronpilot.acceptance.nonce=' + self.owner.nonce).split()
            for ident in ids:
                info = self._json('network', 'inspect', ident)[0]
                if (info.get('Labels', {}).get('com.docker.compose.project') != self.name
                        or info.get('Labels', {}).get('cronpilot.acceptance.nonce') != self.owner.nonce):
                    raise ResourceError('network_identity_changed')
                self.networks.append(info['Id']) if info['Id'] not in self.networks else None

    def create(self, environment, production=False):
        self.owner.verify()
        self.check_daemon()
        # Unique names must be absent before invoking create/up; never adopt collision.
        if self._call('ps', '-aq', '--filter', 'name=^/' + self.name + '$').strip():
            raise ResourceError('container_name_preexisting')
        self.creation_intent = True
        self.owner.record('container_create_intent', daemon=self.daemon, image=self.image_id,
                          name=self.name, mount=str(self.owner.root), compose=self.compose)
        self.owner.secrets.extend(value for key, value in environment.items()
                                  if value and any(word in key.upper() for word in ('SECRET', 'PASSWORD', 'TOKEN')))
        command = ['bash', '-ec', 'cd /owned/source; for py in /opt/cronpilot/.venv-py311/bin/python /opt/cronpilot/.venv-py310/bin/python /work/repo/.venv-py311/bin/python /usr/local/bin/python3 /usr/bin/python3; do if test -x "$py" && "$py" -B -c "import flask, flask_sqlalchemy, apiflask; import sys; assert (3,10)<=sys.version_info[:2]<=(3,11)" 2>/dev/null; then exec "$py" -B scripts/verify_acceptance.py --worker; fi; done; exit 2']
        environment = dict(environment, CP_ACCEPTANCE_CONTAINER='1')
        try:
            if self.compose:
                # Register model location before up; no source docker-compose.yml.
                model = {'services': {'acceptance': {
                    'image': self.image_id, 'pull_policy': 'never', 'container_name': self.name,
                    'user': '%s:%s' % (os.getuid(), os.getgid()),
                    'labels': {'cronpilot.acceptance.nonce': self.owner.nonce},
                    'ports': [{'target': 5860, 'published': '0', 'host_ip': '127.0.0.1'}],
                    'volumes': [{'type': 'bind', 'source': str(self.owner.root), 'target': '/owned'}],
                    'environment': environment, 'entrypoint': [part.replace('$', '$$') for part in command],
                    'networks': ['private']}},
                    'networks': {'private': {'labels': {'cronpilot.acceptance.nonce': self.owner.nonce}}}}
                if production:
                    # Preserve the newly built image's USER and CMD; never certify
                    # the test factory as production startup.
                    model['services']['acceptance'].pop('user')
                    model['services']['acceptance'].pop('entrypoint')
                config = self.owner.root / 'compose.json'
                config.write_text(json.dumps(model))
                config.chmod(0o600)
                self._call('compose', '-p', self.name, '-f', str(config), 'config', '--quiet')
                action = ['create', '--no-build', '--pull', 'never'] if production else ['up', '-d', '--no-build', '--pull', 'never']
                self._call('compose', '-p', self.name, '-f', str(config), *action, timeout=120)
            else:
                arguments = ['create', '--pull=never', '--name', self.name, '--label', 'cronpilot.acceptance.nonce=' + self.owner.nonce,
                             '--user', '%s:%s' % (os.getuid(), os.getgid()), '-p', '127.0.0.1::5860',
                             '--mount', 'type=bind,src=%s,dst=/owned' % self.owner.root]
                if production:
                    position = arguments.index('--user')
                    del arguments[position:position + 2]
                for key, value in environment.items():
                    arguments += ['-e', key + '=' + value]
                arguments += [self.image_id] if production else ['--entrypoint', command[0], self.image_id] + command[1:]
                self._call(*arguments)
        finally:
            # Even when the create response is lost, reconcile only nonce + exact
            # daemon/name/image/mount. A mismatched object is never removed.
            self.reconcile()
        self.verify()
        if not self.compose and not production:
            self._call('start', self.container_id)
        self.events.append('created' if production else 'started')
        return self.container_id

    def restart(self):
        self.verify()
        self.owner.record('container_restart_intent', id=self.container_id)
        self._call('restart', self.container_id, timeout=90)
        self.events.append('restarted')

    def export_logs(self, output):
        if self.container_id is None:
            return
        self.verify()
        value = self._call('logs', self.container_id)
        for secret in self.owner.secrets:
            value = value.replace(secret, '<redacted>')
        (Path(output) / 'container.log').write_text(value)

    def close(self, retain=False):
        self.check_daemon()
        self.reconcile()
        if self.container_id:
            self.verify()
            if retain:
                self.events.append('retained')
                return
            self._call('rm', '-f', self.container_id)
            removed = self.container_id
            self.container_id = None
            self.owner.record('container_removed', id=removed)
            self.events.append('removed')
        for ident in reversed(self.networks):
            info = self._json('network', 'inspect', ident)[0]
            if (info['Id'] != ident or info.get('Labels', {}).get('cronpilot.acceptance.nonce') != self.owner.nonce
                    or info.get('Containers')):
                raise ResourceError('network_not_owned_or_not_empty')
            self._call('network', 'rm', ident)
            self.owner.record('network_removed', id=ident)
        self.networks = []


class OwnedImage:
    """One unique build tag; never delete a shared tag, image ID or build cache."""
    def __init__(self, owner):
        self.owner = owner
        self.tag = 'cp-acceptance:' + owner.nonce
        self.image_id = None
        self.creation_intent = False
        self.events = ['cleanup_registered']
        self.client = OwnedContainer.__new__(OwnedContainer)
        self.client.owner = owner
        self.client.env = {k: os.environ[k] for k in ('PATH', 'DOCKER_HOST', 'DOCKER_CONTEXT', 'DOCKER_API_VERSION', 'HOME') if k in os.environ}
        self.daemon = self.client._call('info', '--format', '{{.ID}}').strip()
        if not self.daemon:
            raise ResourceError('image_daemon_missing')

    def verify_daemon(self):
        if self.client._call('info', '--format', '{{.ID}}').strip() != self.daemon:
            raise ResourceError('image_daemon_changed')

    def reconcile(self):
        if not self.creation_intent:
            return
        self.verify_daemon()
        refs = self.client._call('image', 'ls', '-q', '--filter', 'reference=' + self.tag).split()
        if not refs:
            return
        info = self.client._json('image', 'inspect', self.tag)[0]
        if (info.get('Config', {}).get('Labels', {}).get('cronpilot.acceptance.nonce') != self.owner.nonce
                or self.image_id is not None and info['Id'] != self.image_id):
            raise ResourceError('image_tag_identity_changed')
        self.image_id = info['Id']

    def build(self, network=False):
        self.owner.verify()
        self.verify_daemon()
        if self.client._call('image', 'ls', '-q', '--filter', 'reference=' + self.tag).strip():
            raise ResourceError('image_tag_preexisting')
        self.creation_intent = True
        ignore = self.owner.work / '.dockerignore'
        previous_ignore = ignore.read_bytes() if ignore.exists() else None
        effective_ignore = (previous_ignore or b'') + b'\nconf.ini\n'
        ignore.write_bytes(effective_ignore)
        self.owner.record('image_build_intent', tag=self.tag, private_conf_excluded=True,
                          effective_dockerignore_sha256=hashlib.sha256(effective_ignore).hexdigest())
        try:
            self.client._call('build', '--pull=false', '--network=' + ('default' if network else 'none'),
                              '--label', 'cronpilot.acceptance.nonce=' + self.owner.nonce,
                              '-t', self.tag, '-f', str(self.owner.work / 'Dockerfile'), str(self.owner.work), timeout=900)
        finally:
            try:
                self.reconcile()
            finally:
                if previous_ignore is None:
                    ignore.unlink()
                else:
                    ignore.write_bytes(previous_ignore)
        if not self.image_id:
            raise ResourceError('image_build_no_identity')
        self.events.append('built_current_source')
        return self.image_id

    def close(self):
        self.reconcile()
        if self.image_id:
            self.client._call('image', 'rm', self.tag)
            self.events.append('unique_tag_removed')
