"""Lifecycle composition/failure controls. Real app/container runs require explicit CLI."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from scripts import verify_acceptance as controller
from scripts.acceptance_resources import OwnedContainer, OwnedWorkspace, ResourceError

ROOT = Path(__file__).resolve().parents[1]


class TestOwnedLocalLifecycle(unittest.TestCase):
    def test_conflicting_selection_rejected_before_allocating(self):
        for args in (['--local-only', '--with-compose'], ['--local-only', '--docker-fresh'],
                     ['--local-only', '--docker-only'], ['--codex', '--docker-only']):
            with self.subTest(args=args), patch.object(controller, 'OwnedWorkspace') as allocate, contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(controller.main(args), 2)
                allocate.assert_not_called()

    def test_primary_failure_and_cleanup_error_both_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder).resolve()
            fake = root / 'repo'
            fake.mkdir()
            (fake / 'config.py').write_text('# snapshot')
            output = root / 'result'
            owner = OwnedWorkspace()
            try:
                with patch.object(controller, 'ROOT', fake), patch.object(controller, 'OwnedWorkspace', return_value=owner), \
                        patch.object(controller, 'local', side_effect=AssertionError('controlled')), \
                        patch.object(owner, 'close', side_effect=ResourceError('controlled_cleanup')), contextlib.redirect_stdout(io.StringIO()):
                    code = controller.main(['--profile', 'golden', '--output-dir', str(output)])
                value = json.loads((output / 'result.json').read_text())
                self.assertEqual(code, 2)
                self.assertEqual(value['primary_error'], 'AssertionError')
                self.assertEqual(value['cleanup_error'], 'controlled_cleanup')
                self.assertEqual(value['cleanup'], 'ERROR')
            finally:
                owner.close()

    def test_cancel_code_preserved_and_owned_workspace_removed(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder).resolve() / 'result'
            source = Path(folder).resolve() / 'source'
            source.mkdir()
            (source / 'config.py').write_text('# isolated lifecycle fixture')
            owner = OwnedWorkspace()
            with patch.object(controller, 'ROOT', source), patch.object(controller, 'OwnedWorkspace', return_value=owner), \
                    patch.object(controller, 'local', side_effect=InterruptedError(15)), \
                    contextlib.redirect_stdout(io.StringIO()):
                code = controller.main(['--profile', 'golden', '--output-dir', str(output)])
            self.assertEqual(code, 143)
            self.assertFalse(owner.root.exists())
            self.assertEqual(json.loads((output / 'result.json').read_text())['cleanup'], 'PASS')

    def test_local_only_never_selects_docker(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder).resolve() / 'result'
            source = Path(folder).resolve() / 'source'
            source.mkdir()
            (source / 'config.py').write_text('# isolated lifecycle fixture')
            def passed(owner, result, profile, target):
                result['scenes'].append({'id': 'positive', 'required': True, 'status': 'PASS'})
            with patch.object(controller, 'ROOT', source), patch.object(controller, 'local', passed), patch.object(controller, 'installation'), \
                    patch.object(controller, 'unit_gate'), patch.object(controller, 'OwnedContainer') as docker, \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(controller.main(['--local-only', '--output-dir', str(output)]), 0)
                docker.assert_not_called()

    def test_required_not_run_never_total_pass(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder).resolve() / 'result'
            source = Path(folder).resolve() / 'source'
            source.mkdir()
            (source / 'config.py').write_text('# isolated lifecycle fixture')
            with patch.object(controller, 'ROOT', source), patch('scripts.verify_lifecycle_contracts.verify', return_value=[
                {'id': 'lifecycle.container_runtime', 'required': True, 'status': 'NOT_RUN'},
            ]), contextlib.redirect_stdout(io.StringIO()):
                code = controller.main(['--profile', 'lifecycle', '--output-dir', str(output)])
            self.assertEqual(code, 2)
            self.assertEqual(json.loads((output / 'result.json').read_text())['status'], 'NOT_RUN')

    def test_four_wrappers_are_only_readonly_selection_and_exec(self):
        for name in ('verify_all', 'verify_golden_path', 'verify_docker_compose', 'verify_cronpilot_docker_mac'):
            text = (ROOT / ('scripts/' + name + '.sh')).read_text()
            self.assertIn('exec "$PYTHON"', text)
            for forbidden in ('trap ', 'docker ', 'stop_local', 'restart_local', 'rm ', 'cp ', 'chmod ', 'cronpilot_load_runtime'):
                self.assertNotIn(forbidden, text)


class TestOwnedComposeLifecycle(unittest.TestCase):
    """Transport doubles calibrate ownership refusal; these are not Docker evidence."""
    def setUp(self):
        self.owner = OwnedWorkspace()
        self.addCleanup(self.owner.close)
        self.c = OwnedContainer.__new__(OwnedContainer)
        self.c.owner, self.c.daemon = self.owner, 'daemon-owned'
        self.c.container_id, self.c.image_id = 'sha-container-owned', 'sha-image-owned'
        self.c.name = 'cp-acceptance-' + self.owner.nonce
        self.c.compose, self.c.networks, self.c.events = False, [], []
        self.c.creation_intent = True
        self.info = {'Id': self.c.container_id, 'Image': self.c.image_id, 'Name': '/' + self.c.name,
                     'Config': {'Labels': {'cronpilot.acceptance.nonce': self.owner.nonce}},
                     'Mounts': [{'Source': str(self.owner.root), 'Destination': '/owned'}],
                     'HostConfig': {'PortBindings': {'5860/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '0'}]}}}
        self.c._call = Mock(return_value='daemon-owned')
        self.c._json = Mock(return_value=[self.info])

    def test_positive_identity_and_independent_mismatch_refusals(self):
        self.c.verify()
        for section, key, bad in ((self.info, 'Image', 'other'), (self.info, 'Id', 'other'),
                                   (self.info['Config']['Labels'], 'cronpilot.acceptance.nonce', 'other'),
                                   (self.info['Mounts'][0], 'Source', '/developer/datas')):
            old = section[key]
            section[key] = bad
            with self.subTest(key=key), self.assertRaises(ResourceError):
                self.c.verify()
            section[key] = old
        self.c._call.return_value = 'other-daemon'
        with self.assertRaisesRegex(ResourceError, 'daemon_changed'):
            self.c.verify()

    def test_preexisting_name_is_never_adopted_during_failure_cleanup(self):
        self.c.container_id = None
        self.c.creation_intent = False
        with self.assertRaisesRegex(ResourceError, 'name_preexisting'):
            self.c.create({})
        self.c.close()
        self.c._json.assert_not_called()
        self.assertFalse(any(call.args[0] == 'rm' for call in self.c._call.call_args_list))

    def test_cleanup_wrong_identity_never_rm(self):
        self.c.reconcile = Mock()
        self.info['Image'] = 'other'
        with self.assertRaisesRegex(ResourceError, 'identity_changed'):
            self.c.close()
        self.assertFalse(any(call.args[0] == 'rm' for call in self.c._call.call_args_list))

    def test_cleanup_uses_exact_verified_id(self):
        self.c.reconcile = Mock()
        ident = self.c.container_id
        self.c.close()
        self.c._call.assert_any_call('rm', '-f', ident)
        self.assertFalse(any('prune' in c.args or 'down' in c.args for c in self.c._call.call_args_list))

    def test_external_network_attachment_refuses_network_removal(self):
        self.c.container_id = None
        self.c.reconcile = Mock()
        self.c.networks = ['owned-network']
        self.c._json.return_value = [{'Id': 'owned-network', 'Labels': {'cronpilot.acceptance.nonce': self.owner.nonce},
                                      'Containers': {'external': {}}}]
        with self.assertRaisesRegex(ResourceError, 'network_not_owned_or_not_empty'):
            self.c.close()
        self.assertFalse(any(c.args[:2] == ('network', 'rm') for c in self.c._call.call_args_list))


class TestComposeVariableTransport(unittest.TestCase):
    def test_compose_model_escapes_container_variables_before_host_interpolation(self):
        owner = OwnedWorkspace()
        try:
            container = OwnedContainer.__new__(OwnedContainer)
            container.owner, container.image_id = owner, 'sha-image-owned'
            container.name = 'cp-acceptance-' + owner.nonce
            container.daemon = 'controlled-owned-daemon'
            container.compose, container.container_id, container.events = True, 'sha-container', []
            container.check_daemon = Mock()
            container.verify = Mock()
            container.reconcile = Mock()
            container._call = Mock(return_value='')
            container.create({})
            model = json.loads((owner.root / 'compose.json').read_text())
            command = model['services']['acceptance']['entrypoint'][-1]
            self.assertIn('"$$py"', command)
            self.assertNotIn('"$py"', command)
            self.assertEqual(model['services']['acceptance']['ports'][0]['host_ip'], '127.0.0.1')
            self.assertEqual(model['services']['acceptance']['volumes'][0]['source'], str(owner.root))
        finally:
            owner.close()


def verify_real_lifecycle(owner, output):
    """Explicit-only real process faults. No application/socket runs in discovery.

    The observer records real allocations/children and injects phase failures;
    it never replaces resource ownership, cleanup or HTTP assertions.
    Outer source/config/data sentinels are disposable and owned by this driver.
    """
    import hashlib
    import os
    import signal
    import sqlite3
    import sys
    import time

    source = owner.work
    observer = source / 'acceptance-observer.py'
    observer.write_text('''import json,os,sys,time
from pathlib import Path
from scripts import verify_acceptance as c, acceptance_resources as r
mode,journal,target=sys.argv[1:]
owners=[]
init,spawn,close,local=r.OwnedWorkspace.__init__,r.OwnedWorkspace.spawn,r.OwnedWorkspace.close,c.local
clock=time.monotonic

def record(value):
    with open(journal,'a') as stream:stream.write(json.dumps(value)+'\\n')
def observed_init(self):
    init(self);owners.append(self);record({'root':str(self.root)})
def observed_spawn(self,argv,*args,**kwargs):
    if mode=='startup_fail':argv=['/acceptance-deliberately-missing-executable']
    if mode=='restart_fail' and self.children:argv=['/acceptance-deliberately-missing-executable']
    child=spawn(self,argv,*args,**kwargs);record({'child':child.pid,'root':str(self.root)})
    if mode=='ready_timeout':
        ticks=[clock()]
        def accelerated():ticks[0]+=100;return ticks[0]
        c.time.monotonic=accelerated
    return child
def observed_close(self,*args,**kwargs):
    if mode=='primary_cleanup_fail':
        for item in self.children:
            if item['child'] is not None:self.stop(item['child'])
        raise r.ResourceError('controlled_cleanup_failure')
    return close(self,*args,**kwargs)
def observed_local(*args,**kwargs):
    local(*args,**kwargs)
    if mode=='primary_cleanup_fail':raise AssertionError('controlled_primary_failure')
r.OwnedWorkspace.__init__,r.OwnedWorkspace.spawn,r.OwnedWorkspace.close=observed_init,observed_spawn,observed_close
c.local=observed_local
try:code=c.main(['--profile','golden','--output-dir',target])
finally:
    c.time.monotonic=clock
    for owner in owners:
        if not owner.closed:close(owner)
    record({'recovery_complete':all(not o.root.exists() for o in owners)})
raise SystemExit(code)
''')
    data = source / 'datas' / 'external-sentinel.sqlite'
    with sqlite3.connect(str(data)) as connection:
        connection.execute('CREATE TABLE precious(value TEXT)')
        connection.execute("INSERT INTO precious VALUES ('outside-controller-database')")
    data.chmod(0o640)
    def digest(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()
    expected_db, expected_mode = digest(data), data.stat().st_mode & 0o777
    config = source / 'conf.ini'
    pidfile = source / 'datas' / 'local-server.pid'
    pidfile.write_text('external-sentinel-pid')
    scenes = []
    modes = ('config_exists', 'config_missing', 'config_concurrent', 'interrupt_ready', 'terminate_initializing',
             'startup_fail', 'restart_fail', 'ready_timeout', 'primary_cleanup_fail')
    for mode in modes:
        if config.exists():
            config.unlink()
        if mode != 'config_missing':
            config.write_text('[default]\nlogin_pwd=outer-fixture-never-use\n')
            config.chmod(0o600)
        expected_config = config.read_bytes() if config.exists() else None
        journal = owner.root / (mode + '.jsonl')
        target = output / ('process-' + mode)
        child = owner.spawn([sys.executable, '-B', str(observer), mode, str(journal), str(target)], controller.environment())
        deadline = time.monotonic() + 180
        sent = False
        while child.poll() is None:
            records = []
            if journal.exists():
                for line in journal.read_text().splitlines():
                    try:
                        records.append(json.loads(line))
                    except ValueError:
                        pass
            allocated = [r['root'] for r in records if 'root' in r]
            spawned = any('child' in r for r in records)
            ready = allocated and (Path(allocated[-1]) / 'ready.json').exists()
            if not sent and spawned:
                if mode == 'config_concurrent':
                    config.write_text('[default]\nlogin_pwd=concurrent-fixture-preserved\n')
                    expected_config = config.read_bytes()
                    sent = True
                elif mode == 'terminate_initializing' or mode == 'interrupt_ready' and ready:
                    child.send_signal(signal.SIGTERM if mode == 'terminate_initializing' else signal.SIGINT)
                    sent = True
            if time.monotonic() > deadline:
                owner.stop(child)
                raise ResourceError('explicit_lifecycle_case_timeout')
            time.sleep(.05)
        observed = json.loads((target / 'result.json').read_text())
        records = [json.loads(line) for line in journal.read_text().splitlines()]
        roots = {r['root'] for r in records if 'root' in r}
        valid = bool(roots) and all(not Path(p).exists() for p in roots)
        valid = valid and digest(data) == expected_db and data.stat().st_mode & 0o777 == expected_mode
        valid = valid and (config.read_bytes() if config.exists() else None) == expected_config
        valid = valid and pidfile.read_text() == 'external-sentinel-pid'
        if mode == 'interrupt_ready':
            valid = valid and child.returncode == 130 and observed['cleanup'] == 'PASS'
        elif mode == 'terminate_initializing':
            valid = valid and child.returncode == 143 and observed['cleanup'] == 'PASS'
        elif mode == 'primary_cleanup_fail':
            valid = valid and child.returncode == 2 and observed['primary_error'] == 'AssertionError' \
                and observed['cleanup_error'] == 'controlled_cleanup_failure' and observed['cleanup'] == 'ERROR'
        elif mode in ('startup_fail', 'restart_fail', 'ready_timeout'):
            valid = valid and child.returncode == 2 and observed['status'] == 'ERROR' and observed['cleanup'] == 'PASS'
        else:
            valid = valid and child.returncode == 0 and observed['status'] == 'PASS' and observed['cleanup'] == 'PASS'
        scene = {'id': 'process.' + mode, 'required': True, 'status': 'PASS' if valid else 'FAIL',
                 'observed_exit': child.returncode, 'observed_status': observed['status'],
                 'observed_cleanup': observed['cleanup'], 'outer_config_database_pid_preserved': bool(valid),
                 'boundary': 'real private source/file SQLite/child handles; phase faults injected by observation wrapper'}
        scenes.append(scene)
        if not valid:
            break
    if len(scenes) != len(modes):
        scenes.append({'id': 'process.remaining', 'required': True, 'status': 'NOT_RUN'})
    (output / 'process-scenes.json').write_text(json.dumps(scenes, indent=2))
    return scenes
