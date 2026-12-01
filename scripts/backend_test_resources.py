"""Owned local verification resources. No developer config or service discovery."""
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from contextlib import nullcontext
from pathlib import Path

from scripts.verification_cancellation import VerificationCancelled

_SQLITE_OWNERS = {}
_DOCKER_OWNERS = {}
_DOCKER_INTENTS = {}


class ResourceError(ValueError):
    """Fixed phase identifiers only; never connection details or credentials."""


class OwnedSQLiteDirectory:
    """Private directory, in-process allocation capability and on-disk identity."""

    def __init__(self):
        self.run_id = uuid.uuid4().hex
        self.root = None
        self.closed = False
        self.events = ['cleanup_registered']
        self._nonce = uuid.uuid4().hex
        try:
            self.root = Path(tempfile.mkdtemp(prefix='cronpilot-b4-')).resolve()
            self._identity = (self.root.stat().st_dev, self.root.stat().st_ino)
            marker = self.root / '.owner.json'
            with marker.open('x') as stream:
                json.dump({'run_id': self.run_id, 'nonce': self._nonce}, stream)
            os.chmod(marker, 0o600)
            _SQLITE_OWNERS[str(self.root)] = self
            self.events.append('directory_created')
        except BaseException:
            if self.root is not None:
                shutil.rmtree(self.root)
            raise

    def assert_identity(self):
        if self.closed or self.root is None or _SQLITE_OWNERS.get(str(self.root)) is not self:
            raise ResourceError('sqlite_owner_unregistered')
        self._assert_disk_identity()

    def _assert_disk_identity(self):
        if self.closed or self.root is None:
            raise ResourceError('sqlite_owner_unregistered')
        if self.root.is_symlink() or not self.root.is_dir():
            raise ResourceError('sqlite_directory_identity_changed')
        try:
            actual = self.root.stat()
        except OSError:
            raise ResourceError('sqlite_directory_identity_changed') from None
        if (actual.st_dev, actual.st_ino) != self._identity:
            raise ResourceError('sqlite_directory_identity_changed')
        marker = self.root / '.owner.json'
        try:
            if marker.is_symlink() or not marker.is_file():
                raise ResourceError('sqlite_owner_marker_invalid')
            value = json.loads(marker.read_text())
        except (OSError, ValueError):
            raise ResourceError('sqlite_owner_marker_invalid') from None
        if value != {'run_id': self.run_id, 'nonce': self._nonce}:
            raise ResourceError('sqlite_owner_marker_invalid')

    def path(self, filename):
        self.assert_identity()
        if not isinstance(filename, str) or not re.fullmatch(r'[a-z][a-z0-9_-]*\.(sqlite|log)', filename):
            raise ResourceError('sqlite_filename_invalid')
        target = self.root / filename
        if target.is_symlink() or target.resolve().parent != self.root:
            raise ResourceError('sqlite_path_not_owned')
        if target.exists() and (not target.is_file() or target.stat().st_nlink != 1):
            raise ResourceError('sqlite_file_identity_invalid')
        return target

    def url(self, filename):
        return 'sqlite:///' + str(self.path(filename))

    def close(self):
        if self.closed:
            return
        self.assert_identity()
        shutil.rmtree(self.root)
        self.closed = True
        _SQLITE_OWNERS.pop(str(self.root))
        self.events.append('directory_removed')

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback):
        self.close()


def require_owned_sqlite(database_url, owner):
    """Validate the allocation before a DB engine or scheduler is initialized."""
    from sqlalchemy.engine import make_url
    if not isinstance(owner, OwnedSQLiteDirectory):
        raise ResourceError('sqlite_owner_required')
    owner.assert_identity()
    try:
        url = make_url(database_url)
    except Exception:
        raise ResourceError('sqlite_url_invalid') from None
    if url.drivername != 'sqlite' or url.query or not url.database or url.database == ':memory:':
        raise ResourceError('sqlite_url_not_owned')
    path = Path(url.database)
    if not path.is_absolute() or path.parent != owner.root or path != owner.path(path.name):
        raise ResourceError('sqlite_url_not_owned')
    return str(url)


class OwnedDockerService:
    """An allocation capability for one newly created local backend instance."""

    IMAGES = {'mysql': 'mysql:8.0', 'redis': 'redis:6-alpine'}

    def __init__(self, backend, output, cancellation=None):
        self.cancellation = cancellation
        self.backend = backend
        self.output = Path(output)
        self.run_id = uuid.uuid4().hex
        self.name = 'cronpilot-b4-' + self.run_id
        self.container_id = None
        self.closed = False
        self.databases = set()
        self.events = ['cleanup_registered']
        self._private = None
        self._password = uuid.uuid4().hex
        self._worker_password = uuid.uuid4().hex
        self._daemon = None
        self.creation_intent = False
        self.creation_state = 'not_started'
        self.removal_state = 'idle'
        self._removal_authorization = None
        self._private_removed = False
        self.cleanup_error = None
        self._expected_bind = None
        self._volume_name = None
        self._expected_volume_targets = {'/var/lib/mysql'} if backend == 'mysql' else {'/data'}

    def _docker(self, *argv, timeout=30):
        if self.cancellation is not None:
            self.cancellation.checkpoint(argv[0])
        p = subprocess.run(['docker', *argv], capture_output=True, text=True, timeout=timeout)
        if p.returncode:
            self._diagnostic('docker', operation=argv[0], exit_code=p.returncode,
                             stdout=self._scrub(p.stdout), stderr=self._scrub(p.stderr))
            raise ResourceError('docker_command_failed')
        if self.cancellation is not None:
            self.cancellation.checkpoint(argv[0], dispatched=True)
        return p.stdout.strip()

    def _scrub(self, value):
        return str(value).replace(self._password, '<redacted>').replace(self._worker_password, '<redacted>')

    def _diagnostic(self, phase, **values):
        with (self.output / 'service-diagnostics.jsonl').open('a') as stream:
            stream.write(json.dumps(dict(phase=phase, **values)) + '\n')

    def _record(self, **extra):
        data = {'backend': self.backend, 'run_id': self.run_id, 'container_id': self.container_id,
                'events': self.events, 'closed': self.closed,
                'creation_intent': self.creation_intent, 'creation_state': self.creation_state,
                'removal_state': self.removal_state,
                'cleanup_error': self.cleanup_error, 'expected_bind': self._expected_bind,
                'private_root': str(self._private.root) if self._private is not None else None,
                'private_identity': list(self._private._identity) if self._private is not None else None}
        for key in ('image_id', 'port', 'server_identity', '_daemon', '_volume_name'):
            if hasattr(self, key):
                data[key.lstrip('_')] = getattr(self, key)
        data.update(extra)
        (self.output / 'service-ownership.json').write_text(json.dumps(data, indent=2))

    def _check_daemon(self):
        if self._docker('info', '--format', '{{.ID}}') != self._daemon:
            raise ResourceError('backend_daemon_changed')

    def _verify_info(self, info, ident, *, delegated=False):
        labels = info['Config'].get('Labels') or {}
        if (info['Id'] != ident or info['Image'] != self.image_id
                or labels.get('cronpilot.b4.run') != self.run_id
                or info['Name'] != '/' + self.name):
            raise ResourceError('backend_container_identity_changed')
        if self._private is not None:
            if delegated:
                self._private._assert_disk_identity()
            else:
                self._private.assert_identity()
            ports = info.get('HostConfig', {}).get('PortBindings', {})
            key = '3306/tcp' if self.backend == 'mysql' else '6379/tcp'
            if (set(ports) != {key} or len(ports[key] or []) != 1
                    or ports[key][0].get('HostIp') != '127.0.0.1'):
                raise ResourceError('backend_port_binding_changed')
            mounts = info.get('Mounts', [])
            binds = [m for m in mounts if m.get('Type') == 'bind']
            volumes = [m for m in mounts if m.get('Type') == 'volume']
            if self.backend == 'redis':
                explicit = info['HostConfig'].get('Mounts') or []
                if (len(binds) != 1 or binds[0].get('Source') != self._expected_bind
                        or binds[0].get('Destination') != '/usr/local/etc/redis/redis.conf'
                        or binds[0].get('RW') is not False
                        or info['HostConfig'].get('Binds') or len(explicit) != 1
                        or explicit[0].get('Type') != 'bind'
                        or explicit[0].get('Source') != self._expected_bind
                        or explicit[0].get('Target') != '/usr/local/etc/redis/redis.conf'
                        or explicit[0].get('ReadOnly') is not True
                        or Path(self._expected_bind).is_symlink()):
                    raise ResourceError('backend_mount_changed')
            elif binds or info['HostConfig'].get('Binds') or info['HostConfig'].get('Mounts'):
                raise ResourceError('backend_mount_changed')
            if (len(mounts) != len(binds) + len(volumes)
                    or len(volumes) != len(self._expected_volume_targets)
                    or {m.get('Destination') for m in volumes} != self._expected_volume_targets
                    or info['HostConfig'].get('VolumesFrom')
                    or any(not m.get('Name') for m in volumes)):
                raise ResourceError('backend_mount_changed')
            if volumes:
                if self._volume_name is not None and volumes[0]['Name'] != self._volume_name:
                    raise ResourceError('backend_mount_changed')
                self._volume_name = volumes[0]['Name']
        if hasattr(self, 'port'):
            key = '3306/tcp' if self.backend == 'mysql' else '6379/tcp'
            current = info['NetworkSettings']['Ports'].get(key)
            if current != [{'HostIp': '127.0.0.1', 'HostPort': str(self.port)}]:
                raise ResourceError('backend_endpoint_identity_changed')
        return info

    def assert_identity(self):
        if (self.closed or not self.container_id
                or _DOCKER_OWNERS.get(self.container_id) is not self):
            raise ResourceError('backend_owner_unregistered')
        return self._inspect_identity()

    def _inspect_identity(self, *, delegated=False):
        self._check_daemon()
        info = json.loads(self._docker('inspect', self.container_id))[0]
        if delegated:
            return self._verify_info(info, self.container_id, delegated=True)
        return self._verify_info(info, self.container_id)

    def _create_container(self):
        """Creation alone; the recovery verifier must not start a database."""
        if self.backend not in self.IMAGES:
            raise ResourceError('backend_not_supported')
        self._record()
        self._daemon = self._docker('info', '--format', '{{.ID}}')
        if not self._daemon:
            raise ResourceError('backend_daemon_identity_missing')
        # Inspect first; create explicitly forbids registry pulls.
        self.image_id = self._docker('image', 'inspect', self.IMAGES[self.backend], '--format', '{{.Id}}')
        declared = json.loads(self._docker('image', 'inspect', self.image_id, '--format', '{{json .Config.Volumes}}'))
        expected_targets = {'/var/lib/mysql'} if self.backend == 'mysql' else {'/data'}
        if set(declared or {}) != expected_targets:
            raise ResourceError('backend_image_volume_contract_changed')
        self._expected_volume_targets = expected_targets
        if self._docker('ps', '-aq', '--no-trunc', '--filter', 'name=^/' + self.name + '$'):
            raise ResourceError('backend_name_preexisting')
        self._private = OwnedSQLiteDirectory()
        port = '3306' if self.backend == 'mysql' else '6379'
        argv = ['create', '--pull=never', '--name', self.name,
                '--label', 'cronpilot.b4.run=' + self.run_id,
                '-p', '127.0.0.1::' + port]
        if self.backend == 'mysql':
            secret_file = self._private.root / 'service.env'
            secret_file.write_text('MYSQL_ROOT_PASSWORD=' + self._password + '\nMYSQL_ROOT_HOST=%\n')
            os.chmod(secret_file, 0o600)
            argv += ['--env-file', str(secret_file), self.image_id]
        else:
            config = self._private.root / 'redis.conf'
            config.write_text('bind 0.0.0.0\nprotected-mode yes\nsave ""\nappendonly no\n'
                              'requirepass ' + self._worker_password + '\n')
            # Parent is private; the read-only container mount must be readable by Redis UID.
            os.chmod(config, 0o644)
            self._expected_bind = str(config)
            argv += ['--mount', 'type=bind,src=' + str(config)
                     + ',target=/usr/local/etc/redis/redis.conf,readonly',
                     self.image_id, 'redis-server', '/usr/local/etc/redis/redis.conf']
        self._check_daemon()
        self.creation_intent = True
        self.creation_state = 'intent'
        try:
            self._record(image_id=self.image_id, expected_bind=self._expected_bind)
        except BaseException:
            self.creation_intent = False
            self.creation_state = 'not_started'
            raise
        _DOCKER_INTENTS[id(self)] = self
        try:
            self.container_id = self._docker(*argv)
        except FileNotFoundError:
            # Popen could not execute Docker: this particular command was never sent.
            self.creation_state = 'not_created'
            raise
        except VerificationCancelled as error:
            self.creation_state = ('not_created' if error.operation == 'create'
                                   and not error.dispatched else 'unknown')
            raise
        except BaseException:
            self.creation_state = 'unknown'
            raise
        if not self.container_id:
            self.creation_state = 'unknown'
            raise ResourceError('backend_create_id_missing')
        _DOCKER_OWNERS[self.container_id] = self
        self.creation_state = 'created'
        self.events.append('container_created')
        self._record(image_id=self.image_id)
        self.assert_identity()

    def reconcile(self):
        """Only this live allocation's intent may reconcile a lost create response."""
        if (not self.creation_intent or self.closed
                or _DOCKER_INTENTS.get(id(self)) is not self):
            raise ResourceError('backend_creation_intent_required')
        for attempt in range(3):
            self._check_daemon()
            ids = self._docker('ps', '-aq', '--no-trunc', '--filter',
                               'label=cronpilot.b4.run=' + self.run_id).split()
            if len(ids) > 1:
                raise ResourceError('backend_container_ambiguous')
            if ids:
                info = json.loads(self._docker('inspect', ids[0]))[0]
                found = info['Id']
                if self.container_id is not None and found != self.container_id:
                    raise ResourceError('backend_reconciliation_id_changed')
                self._verify_info(info, found)
                self.container_id = found
                _DOCKER_OWNERS[found] = self
                self.creation_state = 'created'
                self._record()
                return
            if self.creation_state == 'not_created':
                return
            if attempt < 2:
                time.sleep(.1)
        raise ResourceError('backend_creation_unresolved')

    def _id_present(self):
        self._check_daemon()
        ids = self._docker('ps', '-aq', '--no-trunc', '--filter', 'id=' + self.container_id).split()
        if any(ident != self.container_id for ident in ids):
            raise ResourceError('backend_id_query_ambiguous')
        return bool(ids)

    def start(self):
        self._create_container()
        self._docker('start', self.container_id)
        info = self.assert_identity()
        port = '3306' if self.backend == 'mysql' else '6379'
        binding = info['NetworkSettings']['Ports'][port + '/tcp']
        if len(binding) != 1 or binding[0]['HostIp'] != '127.0.0.1':
            raise ResourceError('backend_port_not_loopback')
        self.port = int(binding[0]['HostPort'])
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline:
            try:
                self._ready()
                self.events.append('service_ready')
                self._record(image_id=self.image_id, host='127.0.0.1', port=self.port)
                return self
            except ResourceError:
                raise
            except Exception as error:
                raw = getattr(error, 'orig', error)
                args = getattr(raw, 'args', ())
                self._diagnostic('readiness', error_type=type(error).__name__,
                                 driver_code=args[0] if args and isinstance(args[0], int) else None,
                                 detail=self._scrub(error))
                if (self.backend == 'mysql' and isinstance(error, RuntimeError)
                        and "'cryptography' package is required" in str(error)):
                    raise ResourceError('mysql_client_auth_dependency_missing') from None
                self._record(readiness_error_type=type(error).__name__)
                time.sleep(1)
        raise ResourceError('backend_readiness_timeout')

    def _ready(self):
        self.assert_identity()
        if self.backend == 'mysql':
            from sqlalchemy import create_engine, text
            ca = self._docker('exec', self.container_id, 'sh', '-c',
                              'if [ -s /var/lib/mysql/ca.pem ]; then cat /var/lib/mysql/ca.pem; fi')
            if not ca.startswith('-----BEGIN CERTIFICATE-----'):
                raise OSError('mysql_ca_not_ready')
            self._ca_path = self._private.root / 'mysql-ca.pem'
            self._ca_path.write_text(ca + '\n')
            os.chmod(self._ca_path, 0o600)
            engine = create_engine(self._mysql_url(None, admin=True), hide_parameters=True,
                                   connect_args={'connect_timeout': 2, 'read_timeout': 2})
            try:
                with engine.begin() as connection:
                    self.server_identity = connection.scalar(text('SELECT @@server_uuid'))
                    cipher = connection.exec_driver_sql("SHOW SESSION STATUS LIKE 'Ssl_cipher'").one()[1]
                    if not cipher:
                        raise ResourceError('mysql_tls_not_active')
                    self.transport = {'tls_cipher': cipher, 'ca_verified': True,
                                      'hostname_check': False, 'identity': 'owned container plus per-instance CA'}
                    connection.execute(text("CREATE USER IF NOT EXISTS 'b4_worker'@'%' IDENTIFIED BY :pwd REQUIRE SSL"),
                                       {'pwd': self._worker_password})
                    self.transport['auth_plugin'] = connection.execute(text(
                        "SELECT plugin FROM mysql.user WHERE user='b4_worker' AND host=:host"
                    ), {'host': '%'}).scalar_one()
            finally:
                engine.dispose()
        else:
            client = self.redis_client()
            try:
                if client.ping() is not True:
                    raise ResourceError('redis_ping_failed')
            finally:
                client.connection_pool.disconnect()

    def _mysql_url(self, database, admin=False):
        from sqlalchemy.engine import URL
        return URL.create('mysql+pymysql', username='root' if admin else 'b4_worker',
                          password=self._password if admin else self._worker_password,
                          host='127.0.0.1', port=self.port, database=database,
                          query={'charset': 'utf8mb4', 'ssl_ca': str(self._ca_path),
                                 'ssl_check_hostname': 'false', 'connect_timeout': '5',
                                 'read_timeout': '10', 'write_timeout': '10'})

    def create_database(self, name):
        from sqlalchemy import create_engine, text
        self.assert_identity()
        if self.backend != 'mysql' or not re.fullmatch(r'cronpilot_[a-z0-9_]+', name):
            raise ResourceError('backend_database_name_invalid')
        engine = create_engine(self._mysql_url(None, admin=True), hide_parameters=True)
        try:
            with engine.begin() as connection:
                if connection.scalar(text('SELECT @@server_uuid')) != self.server_identity:
                    raise ResourceError('mysql_server_identity_changed')
                connection.execute(text('CREATE DATABASE `' + name + '` CHARACTER SET utf8mb4'))
                self.databases.add(name)
                connection.execute(text('GRANT ALL ON `' + name + '`.* TO \'b4_worker\'@\'%\''))
        finally:
            engine.dispose()
        return self._mysql_url(name)

    def authorize_mysql(self, url):
        self.assert_identity()
        return self._authorize_mysql_target(url)

    def _authorize_mysql_target(self, url):
        from sqlalchemy.engine import make_url

        actual = make_url(url)
        if (self.backend != 'mysql' or actual.database not in self.databases
                or actual != self._mysql_url(actual.database)):
            raise ResourceError('mysql_target_not_owned')
        return actual

    def path(self, filename):
        self.assert_identity()
        return self._private.path(filename)

    def worker_lease(self, url):
        """Explicit parent-to-spawned-child delegation; never accepted from CLI."""
        self.authorize_mysql(url)
        token = uuid.uuid4().hex
        path = self._private.root / ('worker-' + token + '.json')
        with path.open('x') as stream:
            json.dump({'token': token, 'run_id': self.run_id, 'container_id': self.container_id,
                       'database': url.database}, stream)
        os.chmod(path, 0o600)
        return self, str(path), token

    def redis_client(self):
        import redis
        self.assert_identity()
        if self.backend != 'redis':
            raise ResourceError('redis_target_not_owned')
        return redis.Redis(host='127.0.0.1', port=self.port, password=self._worker_password,
                           socket_connect_timeout=2, socket_timeout=2)

    def _removal_identity(self):
        private = self._private
        return (self.container_id, self.run_id, self._daemon, self.image_id,
                self.name, self._expected_bind, self._volume_name,
                getattr(self, 'port', None), str(private.root), private._identity)

    def _assert_removal_authority(self):
        if (not self.creation_intent or _DOCKER_INTENTS.get(id(self)) is not self
                or _DOCKER_OWNERS.get(self.container_id) is not self
                or self._removal_authorization is None
                or self._removal_identity() != self._removal_authorization):
            raise ResourceError('backend_removal_authority_changed')
        self._check_daemon()
        if not self._private_removed:
            self._private.assert_identity()

    def _remove_container(self):
        if self.removal_state == 'idle':
            self.assert_identity()
            if _DOCKER_INTENTS.get(id(self)) is not self or not self.creation_intent:
                raise ResourceError('backend_creation_intent_required')
            self._removal_authorization = self._removal_identity()
            self.removal_state = 'issued'
            self._record()
            present = True
        else:
            self._assert_removal_authority()
            present = self._id_present() if self.removal_state == 'issued' else False
            if present:
                self.assert_identity()
        if present:
            removal_error = None
            try:
                self._docker('rm', '-f', '-v', self.container_id, timeout=45)
            except Exception as error:
                removal_error = error
            if self._id_present():
                if removal_error is not None:
                    raise removal_error
                raise ResourceError('backend_container_removal_unconfirmed')
        if self.removal_state != 'absence_confirmed':
            self.removal_state = 'absence_confirmed'
            self.creation_state = 'removed'
            self.events.append('container_removed')

    def close(self):
        with self.cancellation.defer() if self.cancellation is not None else nullcontext():
            self._close_owned()

    def _close_owned(self):
        if self.closed:
            return
        try:
            if self.creation_intent and self.container_id is None:
                self.reconcile()
            if self.container_id:
                self._remove_container()
            if self._volume_name:
                self._check_daemon()
                remaining = self._docker('volume', 'ls', '-q', '--filter',
                                         'name=^' + self._volume_name + '$').split()
                if remaining:
                    raise ResourceError('backend_volume_removal_unconfirmed')
            if self._private is not None and not self._private_removed:
                self._private.close()
                self._private_removed = True
            self.cleanup_error = None
            self._record(cleanup='PASS', closed=True)
            self.closed = True
            _DOCKER_OWNERS.pop(self.container_id, None)
            _DOCKER_INTENTS.pop(id(self), None)
        except BaseException as error:
            self.cleanup_error = str(error) if isinstance(error, ResourceError) else type(error).__name__
            self.events.append('cleanup_failed:' + self.cleanup_error)
            try:
                self._record(cleanup='ERROR')
            except Exception:
                pass
            # Do not unlink configuration still needed by an unconfirmed container.
            raise

    def _primary_error(self, error):
        try:
            (self.output / 'service-primary-error.json').write_text(json.dumps({
                'error_type': type(error).__name__,
                'reason': str(error) if isinstance(error, ResourceError) else type(error).__name__,
            }))
        except Exception:
            self.events.append('primary_error_record_failed')

    def _close_after_error(self, error):
        self._primary_error(error)
        try:
            self.close()
        except BaseException as cleanup_error:
            raise error from cleanup_error

    def __enter__(self):
        try:
            return self.start()
        except BaseException as error:
            self._close_after_error(error)
            raise

    def __exit__(self, exc_type, exc, traceback):
        if exc is not None:
            self._close_after_error(exc)
        else:
            self.close()


def require_owned_mysql(database_url, owner):
    if not isinstance(owner, OwnedDockerService):
        raise ResourceError('mysql_owner_required')
    return owner.authorize_mysql(database_url)


def require_delegated_mysql(database_url, lease):
    """Recheck the parent's private allocation receipt and live Docker identity."""
    from sqlalchemy.engine import make_url
    from sqlalchemy.exc import ArgumentError
    if not isinstance(lease, tuple) or len(lease) != 3 or not isinstance(lease[0], OwnedDockerService):
        raise ResourceError('mysql_worker_lease_required')
    owner, filename, token = lease
    if (owner.backend != 'mysql' or owner.closed or not owner.container_id
            or not isinstance(owner._private, OwnedSQLiteDirectory)
            or not isinstance(filename, str) or not isinstance(token, str)
            or not re.fullmatch(r'[0-9a-f]{32}', token)):
        raise ResourceError('mysql_worker_lease_required')
    owner._private._assert_disk_identity()
    path = Path(filename)
    if (path != owner._private.root / ('worker-' + token + '.json')
            or path.is_symlink() or not path.is_file()):
        raise ResourceError('mysql_worker_receipt_invalid')
    try:
        url = make_url(database_url)
        receipt = json.loads(path.read_text())
    except (OSError, ValueError, ArgumentError):
        raise ResourceError('mysql_worker_receipt_invalid') from None
    expected = {'token': token, 'run_id': owner.run_id, 'container_id': owner.container_id,
                'database': url.database}
    if receipt != expected:
        raise ResourceError('mysql_worker_receipt_invalid')
    owner._inspect_identity(delegated=True)
    return owner._authorize_mysql_target(url)
