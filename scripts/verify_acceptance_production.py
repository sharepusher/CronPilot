"""Current root image production CMD/pins contracts, only on an owned container.

The internal commands reject host/developer targets before application imports.
No image/database from an external runtime is certified by this module.
"""
import argparse
import configparser
import importlib.metadata
import io
import json
import os
import re
import sys
import tarfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.acceptance_resources import ResourceError

ROOT_IN_IMAGE = Path('/opt/cronpilot')


def require(value, reason):
    if not value:
        raise AssertionError(reason)


def internal(mode):
    root = Path(__file__).resolve().parents[1]
    nonce = os.environ.get('CP_ACCEPTANCE_PRODUCTION')
    if root != ROOT_IN_IMAGE or not nonce or not re.fullmatch('[0-9a-f]{32}', nonce):
        raise ResourceError('production_fixture_identity_required')
    cp = configparser.ConfigParser()
    cp.read(root / 'conf.ini')
    if (not cp.has_section('default')
            or cp.get('default', 'acceptance_run_id', fallback='') != nonce):
        raise ResourceError('production_fixture_identity_required')
    from sqlalchemy.engine import Engine, make_url
    allowed = {str(root / 'datas' / ('acceptance-' + nonce + '-' + name)) for name in ('cron.sqlite', 'job_log.sqlite')}
    for key in ('cron_db_url', 'cron_job_log_db_url'):
        url = make_url(cp.get('default', key))
        if url.drivername != 'sqlite' or url.query or url.database not in allowed:
            raise ResourceError('production_fixture_database_required')
    result = {}
    if mode == 'pins':
        from scripts.assert_framework_pins import main
        require(main(['--requirements', str(root / 'requirements.txt')]) == 0, 'framework_pins')
        result = {'framework_pins': 'PASS'}
    elif mode == 'dependencies':
        import apscheduler
        import gevent
        import gunicorn
        versions = {name: importlib.metadata.version(name) for name in ('gevent', 'gunicorn', 'APScheduler')}
        requirements = (root / 'requirements.txt').read_text().splitlines()
        for name, version in versions.items():
            require(any(line.lower() == (name + '==' + version).lower() for line in requirements),
                    'production_dependency_pin')
        require(gevent and gunicorn and apscheduler, 'production_dependency_import')
        result = {'versions': versions}
    else:
        connect = Engine.connect
        def only_private(engine, *args, **kwargs):
            url = engine.url
            path = Path(url.database or '')
            if (url.drivername != 'sqlite' or url.query or url.database not in allowed
                    or path.is_symlink() or path.exists() and path.stat().st_nlink != 1):
                raise ResourceError('production_connection_not_owned')
            return connect(engine, *args, **kwargs)
        Engine.connect = only_private
        from app import create_app, db
        from datas.model.cron_infos import CronInfos
        from datas.model.rbac_user import RbacUser
        from datas.model.resource_group import ResourceGroup
        from datas.model.user_group import UserGroup
        application = create_app('production')
        with application.app_context():
            count = CronInfos.query.count()
            require(count == 0, 'production_fresh_cron_count')
            group = ResourceGroup.query.filter_by(name='acceptance-production-sentinel').first()
            prior = group is not None
            if mode == 'seed':
                require(not prior, 'production_fresh_sentinel')
                group = ResourceGroup(name='acceptance-production-sentinel')
                db.session.add(group)
                db.session.flush()
                for role in ('admin', 'operator', 'viewer'):
                    user = RbacUser(username='acceptance-' + role, role=role, is_active=1, auth_version=1,
                                    nickname='Production ' + role, email=role + '@example.invalid', job_title='tech')
                    user.set_password(cp.get('default', 'login_pwd'))
                    db.session.add(user)
                    db.session.flush()
                    if role != 'admin':
                        db.session.add(UserGroup(user_id=user.id, group_id=group.id))
                db.session.commit()
            else:
                require(prior, 'production_restart_persistence')
            command = Path('/proc/1/cmdline').read_bytes()
            require(b'gunicorn' in command, 'production_gunicorn_pid1')
            require(application.config['DEBUG'] is False, 'production_configuration')
            result = {'cron_count': count, 'sentinel_preexisting': prior,
                      'production_configuration': True, 'gunicorn_pid1': True}
    print('ACCEPTANCE_PRODUCTION_JSON=' + json.dumps(result))


def upload_config(container, password, token):
    """Replace only the newly created container's writable-layer fixture files."""
    owner = container.owner
    info = container.verify()
    require(info['State']['Running'] is False, 'production_upload_before_start')
    require(info['Config'].get('Cmd') == ['bash', 'scripts/run_production.sh']
            and not info['Config'].get('Entrypoint') and info['Config'].get('User') == 'cronpilot',
            'production_image_default_command')
    passwd = owner.root / 'image-passwd.txt'
    container._call('cp', container.container_id + ':/etc/passwd', str(passwd))
    rows = [line.split(':') for line in passwd.read_text().splitlines() if line.startswith('cronpilot:')]
    require(len(rows) == 1, 'production_image_user')
    uid, gid = int(rows[0][2]), int(rows[0][3])
    cp = configparser.ConfigParser()
    cp.read(owner.work / 'conf.local.sqlite.example')
    prefix = 'acceptance-' + owner.nonce + '-'
    values = {'cron_db_url': 'sqlite:////opt/cronpilot/datas/' + prefix + 'cron.sqlite',
              'cron_job_log_db_url': 'sqlite:////opt/cronpilot/datas/' + prefix + 'job_log.sqlite',
              'login_pwd': password, 'api_access_token': token, 'acceptance_run_id': owner.nonce}
    for key, value in values.items():
        cp.set('default', key, value)
    text = io.StringIO()
    cp.write(text)
    payload = io.BytesIO()
    with tarfile.open(fileobj=payload, mode='w') as archive:
        for name, data in (('conf.ini', text.getvalue().encode()), ('datas/' + prefix + 'cron.sqlite', b''),
                           ('datas/' + prefix + 'job_log.sqlite', b'')):
            member = tarfile.TarInfo(name)
            member.uid, member.gid, member.mode, member.size = uid, gid, 0o600, len(data)
            archive.addfile(member, io.BytesIO(data))
    container.verify()
    container._call('cp', '-a', '-', container.container_id + ':/opt/cronpilot', input_bytes=payload.getvalue())
    owner.record('production_private_config_uploaded', id=container.container_id, fresh_database_bytes=0)


def command(container, mode):
    require(mode in ('seed', 'state', 'pins', 'dependencies'), 'production_probe_mode')
    container.verify()
    script = ('cd /opt/cronpilot; for py in .venv-py311/bin/python .venv-py310/bin/python '
              '; do if test -x "$py"; then '
              'exec "$py" -B scripts/verify_acceptance_production.py --internal ' + mode + '; fi; done; exit 2')
    output = container._call('exec', container.container_id, 'bash', '-ec', script, timeout=120)
    rows = [line.partition('=')[2] for line in output.splitlines() if line.startswith('ACCEPTANCE_PRODUCTION_JSON=')]
    require(len(rows) == 1, 'production_probe_result')
    value = json.loads(rows[0])
    if value.get('status') == 'FAIL':
        raise AssertionError(value['reason'])
    if value.get('status') == 'ERROR':
        raise ResourceError(value['reason'])
    return value


def verify(container, password, token):
    from scripts.acceptance_http import new_session, run_live
    upload_config(container, password, token)
    container.verify()
    container._call('start', container.container_id)
    container.events.append('production_started')
    scenes = []
    for index in range(2):
        if index:
            container.restart()
        deadline = time.monotonic() + 90
        with new_session() as guest:
            while True:
                info = container.verify()
                if not info['State']['Running'] or time.monotonic() > deadline:
                    raise ResourceError('production_cmd_not_ready')
                bindings = info['NetworkSettings']['Ports'].get('5860/tcp')
                require(bindings and len(bindings) == 1 and bindings[0]['HostIp'] == '127.0.0.1', 'production_published_port')
                base = 'http://127.0.0.1:' + bindings[0]['HostPort']
                try:
                    response = guest.get(base + '/docs/', timeout=3, allow_redirects=False)
                    if response.status_code == 200 and 'CronPilot' in response.text:
                        break
                except __import__('requests').RequestException:
                    pass
                time.sleep(.2)
        state = command(container, 'state' if index else 'seed')
        scenes.append({'id': 'production.cmd.%s' % index, 'required': True, 'status': 'PASS', 'observations': state})
        for role, username in (('admin', 'admin'), ('admin', 'acceptance-admin'),
                                ('operator', 'acceptance-operator'), ('viewer', 'acceptance-viewer')):
            live = run_live(base, username, password, role, token, 'all', owned=True)
            for scene in live['scenes']:
                scene['id'] = 'production.%s.%s.%s' % (index, username, scene['id'])
            scenes.extend(live['scenes'])
        if index == 0:
            for mode in ('pins', 'dependencies'):
                value = command(container, mode)
                scenes.append({'id': 'production.' + mode, 'required': True, 'status': 'PASS', 'observations': value})
    return scenes, base


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--internal', choices=('seed', 'state', 'pins', 'dependencies'), required=True)
    try:
        internal(parser.parse_args().internal)
    except AssertionError as error:
        print('ACCEPTANCE_PRODUCTION_JSON=' + json.dumps({'status': 'FAIL', 'reason': str(error)}))
    except Exception as error:
        print('ACCEPTANCE_PRODUCTION_JSON=' + json.dumps({'status': 'ERROR', 'reason': type(error).__name__}))
