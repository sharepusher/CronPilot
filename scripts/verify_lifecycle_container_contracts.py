"""Real Docker/Compose lifecycle calibration with explicit existing runtime only."""
import hashlib
import json
import os
import secrets
import signal
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from scripts import verify_acceptance as controller
from scripts.acceptance_resources import OwnedContainer, OwnedWorkspace, ResourceError
from scripts.verify_lifecycle_contracts import records, require, wait_child, wrapper_env


@contextmanager
def fixture(source, image, compose, output, name, sleeper=False):
    owner, container = OwnedWorkspace(), None
    target = output / name
    target.mkdir()
    receipt = {'workspace': str(owner.root), 'inode': list(owner.identity), 'cleanup': 'NOT_RUN'}
    try:
        owner.snapshot(source)
        password, token = controller.configure(owner, container=True)
        if sleeper:
            (owner.work / 'scripts/verify_acceptance.py').write_text('import time;time.sleep(1800)\n')
        container = OwnedContainer(owner, image, compose=compose)
        env = {'CP_ACCEPTANCE_NONCE': owner.nonce, 'SECRET_KEY': secrets.token_hex(32),
               'CRONPILOT_SCHEDULER_ENABLED': 'false', 'PYTHONDONTWRITEBYTECODE': '1'}
        yield owner, container, password, token, env
    finally:
        failed = False
        if container is not None:
            receipt.update(id=container.container_id, daemon=container.daemon, image=container.image_id,
                           name=container.name)
            try:
                container.export_logs(target)
            except BaseException as error:
                failed = True
                receipt['log_error'] = type(error).__name__
            try:
                container.close()
                receipt['container_cleanup'] = 'PASS'
            except BaseException as error:
                failed = True
                receipt['container_cleanup'] = 'ERROR'
                receipt['cleanup_error'] = str(error) if isinstance(error, ResourceError) else type(error).__name__
            receipt['container_events'] = container.events
        diagnostic = owner.root / 'docker-diagnostics.jsonl'
        if diagnostic.exists():
            (target / diagnostic.name).write_bytes(diagnostic.read_bytes())
        try:
            owner.close(retain=failed, evidence=target)
            receipt['cleanup'] = 'ERROR' if failed else 'PASS'
        finally:
            (target / 'receipt.json').write_text(json.dumps(receipt, indent=2))
        if failed:
            raise ResourceError('lifecycle_fixture_cleanup_error')


def rejection(action, expected):
    try:
        action()
    except ResourceError as error:
        require(str(error) == expected, 'container_wrong_rejection:' + str(error))
    else:
        raise AssertionError('container_missing_rejection:' + expected)


def verify(parent, output, runtime):
    scenes = []
    def passed(name, **data):
        scenes.append(dict(id=name, required=True, status='PASS', **data))
        (output / 'container-scenes.json').write_text(json.dumps(scenes, indent=2))

    with fixture(parent.work, runtime, False, output, 'external-container', sleeper=True) as ext:
        ext_owner, sentinel, _, _, env = ext
        # This owned sentinel carries the historical default-project label. It is
        # external to every tested run and is never targeted by their cleanup.
        original = sentinel._call
        def add_default_label(*args, **kwargs):
            if args[0] == 'create':
                args = (args[0], '--label', 'com.docker.compose.project=cronpilot', *args[1:])
            return original(*args, **kwargs)
        sentinel._call = add_default_label
        try:
            sentinel.create(env)
        finally:
            sentinel._call = original
        sentinel_id = sentinel.container_id
        precious = ext_owner.root / 'external-file'
        precious.write_text('b44-external-container-file-preserved')
        precious.chmod(0o640)
        digest = hashlib.sha256(precious.read_bytes()).hexdigest()
        def alive():
            require(sentinel.container_id == sentinel_id and sentinel.verify()['State']['Running'], 'external_container_stopped')
            require(hashlib.sha256(precious.read_bytes()).hexdigest() == digest
                    and precious.stat().st_mode & 0o777 == 0o640, 'external_file_changed')
        alive()
        for compose in (False, True):
            transport = 'compose' if compose else 'docker'
            with fixture(parent.work, runtime, compose, output, transport + '-positive') as item:
                owner, container, password, token, _ = item
                result = {'scenes': []}
                controller.container_scenes(owner, container, result, password, token, False)
                require(all(row['status'] == 'PASS' for row in result['scenes']), 'container_positive_http')
                require([r['sentinel_preexisting'] for r in result['scenes'] if r['id'].startswith('container.restart.')] == [False, True],
                        'container_fresh_persistence')
                (output / (transport + '-positive-scenes.json')).write_text(json.dumps(result, indent=2))
                # Keeper retains this exact instance in-process; then its original
                # creation capability is used for explicit cleanup, no path adoption.
                container.close(retain=True)
                require(container.verify()['State']['Running'], 'keeper_not_running')
                alive()
            passed('container.' + transport + '.start_restart_keeper', fresh=True, persisted=True,
                   boundary='existing runtime with current source mount; not root Dockerfile or installation')
            for fault in ('startup_failure', 'ready_timeout'):
                with fixture(parent.work, runtime, compose, output, transport + '-' + fault, sleeper=True) as item:
                    owner, container, password, token, _ = item
                    if fault == 'startup_failure':
                        (owner.work / 'scripts/verify_acceptance.py').write_text(
                            'print("controlled_container_exit_17",flush=True);raise SystemExit(17)\n')
                    with patch.object(controller, 'CONTAINER_READY_TIMEOUT_SECONDS', 1):
                        try:
                            controller.container_scenes(owner, container, {'scenes': []}, password, token, False)
                        except ResourceError as error:
                            require(str(error).startswith('container_ready_failed:'), 'container_wrong_startup_failure')
                        else:
                            raise AssertionError('container_fault_not_detected')
                    state = container.verify()['State']
                    require((not state['Running'] and state['ExitCode'] == 17) if fault == 'startup_failure'
                            else state['Running'], 'container_fault_state_mismatch')
                    alive()
                passed('container.' + transport + '.' + fault, failure_detected=True,
                       boundary='real private runtime; readiness deadline shortened only for deliberately unready fixture')
            with fixture(parent.work, runtime, compose, output, transport + '-collision', sleeper=True) as item:
                _, container, _, _, env = item
                container.name = sentinel.name
                rejection(lambda: container.create(env), 'container_name_preexisting')
                require(not container.creation_intent and container.container_id is None, 'collision_adopted')
                alive()
            passed('container.' + transport + '.preexisting_name', external_default_project_alive=True)
            with fixture(parent.work, runtime, compose, output, transport + '-lost-response', sleeper=True) as item:
                _, container, _, _, env = item
                real = container._call
                def lose_response(*args, **kwargs):
                    value = real(*args, **kwargs)
                    if args[0] == 'create' or args[0] == 'compose' and 'up' in args:
                        raise ResourceError('controlled_create_response_loss')
                    return value
                container._call = lose_response
                try:
                    rejection(lambda: container.create(env), 'controlled_create_response_loss')
                finally:
                    container._call = real
                require(container.container_id is not None, 'create_receipt_not_reconciled')
                container.verify()
                alive()
            passed('container.' + transport + '.lost_response', reconciled_exact_owned_id=True)
            with fixture(parent.work, runtime, compose, output, transport + '-identity', sleeper=True) as item:
                _, container, _, _, env = item
                container.create(env)
                actual, daemon = container.container_id, container.daemon
                try:
                    container.container_id = sentinel_id
                    rejection(container.verify, 'container_identity_changed')
                    rejection(container.close, 'container_reconciliation_identity_changed')
                finally:
                    container.container_id = actual
                try:
                    container.daemon = 'controlled-wrong-daemon'
                    rejection(container.close, 'docker_daemon_changed')
                finally:
                    container.daemon = daemon
                previous = os.environ.get('DOCKER_CONTEXT')
                try:
                    os.environ['DOCKER_CONTEXT'] = 'b44-nonexistent-context'
                    container.check_daemon()  # The original explicit client env stays pinned.
                finally:
                    if previous is None:
                        os.environ.pop('DOCKER_CONTEXT', None)
                    else:
                        os.environ['DOCKER_CONTEXT'] = previous
                real = container._call
                def fail_cleanup(*args, **kwargs):
                    if args[0] == 'rm':
                        raise ResourceError('controlled_rm_failure')
                    return real(*args, **kwargs)
                container._call = fail_cleanup
                try:
                    rejection(container.close, 'controlled_rm_failure')
                finally:
                    container._call = real
                require(container.verify()['State']['Running'], 'cleanup_failure_lost_resource')
                alive()
            passed('container.' + transport + '.identity_and_cleanup_failure', wrong_id_refused=True,
                   pinned_context=True, cleanup_error_preserved=True,
                   boundary='actual daemon/resources; wrong expected identity and rm failure injected, then original handle recovers')
            if compose:
                with fixture(parent.work, runtime, True, output, 'compose-network', sleeper=True) as item:
                    _, container, _, _, env = item
                    container.create(env)
                    require(len(container.networks) == 1, 'compose_private_network_missing')
                    network = container.networks[0]
                    created_id = container.container_id
                    sentinel._call('network', 'connect', network, sentinel_id)
                    try:
                        rejection(container.close, 'network_not_owned_or_not_empty')
                        require(sentinel_id in container._json('network', 'inspect', network)[0]['Containers'], 'external_network_attachment_lost')
                        alive()
                    finally:
                        sentinel._call('network', 'disconnect', network, sentinel_id)
                passed('container.compose.external_network', external_attachment_blocks_removal=True,
                       explicit_detach_then_owned_cleanup=True, network_id=network, container_id=created_id)
            signal_cases(parent, output, runtime, transport, passed, alive)
        target = output / 'compose-real-wrapper'
        child = parent.spawn(['bash', str(parent.work / 'scripts/verify_docker_compose.sh'),
                              '--runtime-image', runtime, '--output-dir', str(target)], wrapper_env())
        code = wait_child(parent, child)
        result = json.loads((target / 'result.json').read_text())
        require(code == 2 and result['status'] == 'NOT_RUN' and result['cleanup'] == 'PASS'
                and not result['primary_error'] and all(row['status'] == 'PASS' for row in result['scenes']
                    if row['id'] != 'compose.root_dockerfile_installation')
                and any(row['id'] == 'compose.root_dockerfile_installation' and row['status'] == 'NOT_RUN'
                        for row in result['scenes']), 'compose_wrapper_precondition_weakened')
        alive()
        passed('container.compose.wrapper_preconditions_retained', observed_exit=2, observed_status='NOT_RUN',
               root_dockerfile_installation='NOT_RUN', boundary='calibrates preserved non-PASS full-entry obligation')
        alive()
    passed('container.external_default_project_sentinel', survived_all_tested_runs=True,
           boundary='sentinel created by this driver; no user container adopted or changed')
    return scenes


def signal_cases(parent, output, runtime, transport, passed, alive):
    observer = parent.work / 'container-observer.py'
    observer.write_text('''import json,sys,time
from scripts import verify_acceptance as c
from scripts.acceptance_resources import OwnedContainer
mode,journal,target,runtime,transport=sys.argv[1:]
create,restart,call=OwnedContainer.create,OwnedContainer.restart,OwnedContainer._call
def hold(self,phase):
 with open(journal,'a') as stream:stream.write(json.dumps({'phase':phase,'workspace':str(self.owner.root),'id':self.container_id})+'\\n')
 while True:time.sleep(.1)
def created(self,*args,**kwargs):
 value=create(self,*args,**kwargs)
 if mode=='ready':
  deadline=time.monotonic()+60
  while not (self.owner.root/'ready.json').exists():
   if time.monotonic()>deadline:raise RuntimeError('container_ready_timeout')
   self.verify();time.sleep(.05)
  hold(self,mode)
 return value
def restarted(self):
 value=restart(self)
 if mode=='restarting':hold(self,mode)
 return value
def called(self,*args,**kwargs):
 value=call(self,*args,**kwargs)
 if mode=='initializing' and (args[0]=='create' or args[0]=='compose' and 'up' in args):hold(self,mode)
 return value
OwnedContainer.create,OwnedContainer.restart=created,restarted
OwnedContainer._call=called
raise SystemExit(c.main(['--profile',transport if transport=='compose' else 'image','--runtime-image',runtime,'--output-dir',target]))
''')
    for phase in ('initializing', 'ready', 'restarting'):
        for number in (signal.SIGINT, signal.SIGTERM):
            name = '%s-%s-%s' % (transport, phase, number.name)
            target, journal = output / name, parent.root / (name + '.jsonl')
            child = parent.spawn([sys.executable, '-B', str(observer), phase, str(journal), str(target), runtime, transport],
                                 controller.environment())
            deadline, sent = time.monotonic() + 180, False
            while child.poll() is None:
                observed = records(journal)
                if observed and not sent:
                    child.send_signal(number)
                    sent = True
                require(time.monotonic() < deadline, 'container_signal_timeout:' + name)
                time.sleep(.05)
            code = wait_child(parent, child)
            result = json.loads((target / 'result.json').read_text())
            require(sent and code == 128 + number and result['cleanup'] == 'PASS'
                    and result['primary_error'] == 'cancelled' and not result.get('container_log_error'),
                    'container_signal_result:' + name)
            require(all(not Path(row['workspace']).exists() for row in observed), 'container_signal_workspace_leak')
            alive()
            passed('container.' + name, observed_exit=code, cleanup='PASS', external_sentinel_alive=True)
