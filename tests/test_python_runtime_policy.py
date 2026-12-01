"""Execute the shell selector in an owned directory; interpreter doubles are explicit."""
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class PythonRuntimePolicyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='cp-runtime-policy-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def interpreter(self, name, minor):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        # Run the production -c expression against a controlled version value.
        # Any attempt to bootstrap/install is a failure, not a simulated success.
        path.write_text('#!' + sys.executable + '\nimport sys\n'
                        'class Version(tuple):\n'
                        '    major = 3\n    minor = ' + str(minor) + '\n'
                        'sys.version_info = Version((3, ' + str(minor) + ', 0))\n'
                        'assert sys.argv[1] == "-c", "unexpected installation"\n'
                        'exec(sys.argv[2])\n')
        path.chmod(0o755)
        return str(path)

    def shell(self, expression, **overrides):
        env = dict(os.environ)
        for key in ('PY', 'CRONPILOT_PY_OVERRIDE'):
            env.pop(key, None)
        env.update(overrides)
        return subprocess.run(
            ['bash', '-c', 'source ' + shlex.quote(str(ROOT / 'scripts/lib/python.sh'))
             + '; ' + expression], cwd=self.root, env=env, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)

    def test_version_boundaries_execute_production_predicate(self):
        for minor in (8, 9, 10, 11, 12, 13):
            with self.subTest(minor=minor):
                py = self.interpreter('python-' + str(minor), minor)
                result = self.shell('cronpilot_python_ok ' + shlex.quote(py))
                self.assertEqual(result.returncode, 0 if minor in (10, 11) else 1)

    def test_explicit_old_python_cannot_hide_behind_new_venv(self):
        self.interpreter('.venv-py311/bin/python', 11)
        old = self.interpreter('old-python', 9)
        before = sorted(str(p.relative_to(self.root)) for p in self.root.rglob('*'))
        for key in ('PY', 'CRONPILOT_PY_OVERRIDE'):
            with self.subTest(key=key):
                result = self.shell('cronpilot_load_runtime', **{key: old})
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('3.10–3.11', result.stderr)
                self.assertEqual(result.stdout, '')
        self.assertEqual(before, sorted(str(p.relative_to(self.root)) for p in self.root.rglob('*')))

    def test_explicit_supported_python_wins_over_existing_venv(self):
        self.interpreter('.venv-py311/bin/python', 11)
        py = self.interpreter('chosen-python', 10)
        result = self.shell('cronpilot_resolve_runtime', PY=py)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), [py, '.venv-py310'])

    def test_old_venv_is_preserved_and_not_selected(self):
        self.interpreter('.venv-py38/bin/python', 8)
        self.interpreter('.venv-py39/bin/python', 9)
        result = self.shell('cronpilot_pick_existing_venv')
        self.assertEqual(result.returncode, 1)
        self.assertTrue((self.root / '.venv-py38/bin/python').is_file())
        self.assertTrue((self.root / '.venv-py39/bin/python').is_file())

    def test_current_interpreter_real_positive(self):
        result = self.shell('cronpilot_pick_python', PY=sys.executable)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), sys.executable)

    def test_install_entries_reject_explicit_old_python_without_mutation(self):
        script_root = self.root / 'checkout'
        for relative in ('lib/python.sh', 'venv_helpers.sh', 'os_detect.sh',
                         'bootstrap_venv.sh', 'install_core_deps.sh', 'cronpilot.sh',
                         'install_centos.sh', 'install_common.sh', 'install_ubuntu.sh',
                         'fix_broken_install.sh'):
            target = script_root / 'scripts' / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / 'scripts' / relative, target)
        commands = self.root / 'bin'
        commands.mkdir()
        for name in ('apt-get', 'yum', 'dnf', 'dpkg', 'sudo'):
            path = commands / name
            path.write_text('#!/bin/sh\necho forbidden-install >&2\nexit 99\n')
            path.chmod(0o755)
        identity = commands / 'id'
        identity.write_text('#!/bin/sh\necho 0\n')
        identity.chmod(0o755)
        old = self.interpreter('old-install-python', 8)
        env = dict(os.environ, PY=old, USER='owned', PATH=str(commands) + ':' + os.environ['PATH'])
        env.pop('CRONPILOT_PY_OVERRIDE', None)
        before = {str(p.relative_to(script_root)): p.read_bytes()
                  for p in script_root.rglob('*') if p.is_file()}
        for name, args in [('bootstrap_venv.sh', []), ('install_core_deps.sh', []),
                           ('cronpilot.sh', ['python']), ('install_centos.sh', []),
                           ('install_ubuntu.sh', []), ('fix_broken_install.sh', ['--install'])]:
            with self.subTest(entry=name):
                result = subprocess.run(['bash', str(script_root / 'scripts' / name), *args],
                                        env=env, text=True, capture_output=True, timeout=10)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('3.10–3.11', result.stderr)
                self.assertNotIn('forbidden-install', result.stderr)
        self.assertEqual(before, {str(p.relative_to(script_root)): p.read_bytes()
                                 for p in script_root.rglob('*') if p.is_file()})

    def test_ci_supported_matrix_matches_policy_and_rejection_job_remains(self):
        for name in ('unit-tests.yml', 'install-full.yml'):
            text = (ROOT / '.github/workflows' / name).read_text()
            self.assertIn("python-version: ['3.10', '3.11']", text)
            self.assertNotIn("['3.8', '3.9',", text)
        text = (ROOT / '.github/workflows/docker-install-verify.yml').read_text()
        self.assertIn('target: legacy-rejection', text)
        self.assertIn('target: ubuntu', text)

    def test_install_verifiers_keep_default_discovery_and_reject_missing_inputs(self):
        scripts = self.root / 'scripts'
        (scripts / 'lib').mkdir(parents=True)
        for name in ('verify_linux_install.sh', 'verify_install_flow.sh', 'lib/python.sh', 'os_detect.sh',
                     'install_linux.sh', 'install_ubuntu.sh', 'install_centos.sh', 'install_common.sh',
                     'check_python_all.sh', 'patch_readme_linux.sh', 'merge_release_notes_linux.sh',
                     'run_production.sh'):
            shutil.copy2(ROOT / 'scripts' / name, scripts / name)
        for name in ('INSTALL.md', 'README.md', 'RELEASE_NOTES.md', 'conf.ini.example'):
            shutil.copy2(ROOT / name, self.root / name)
        docs = self.root / 'doc/ops'
        docs.mkdir(parents=True)
        filenames = ('linux安装与运行.md', 'ubuntu安装与运行.md', 'centos安装与运行.md')
        for filename in filenames:
            (docs / filename).touch()
        (scripts / 'bootstrap_venv.sh').write_text('# bootstrap_venv.sh\n')
        (scripts / 'cronpilot.sh').write_text(
            'case "$1" in test) touch discovery-called ;; python) echo "Venv: fixture" ;; *) exit 97 ;; esac\n')
        bin_dir = self.root / f'.venv-py{sys.version_info.major}{sys.version_info.minor}' / 'bin'
        bin_dir.mkdir(parents=True)
        python = bin_dir / 'python'
        python.write_text('#!/bin/sh\n'
                          'if [ "$1" = "-m" ] && [ "$2" = "unittest" ]; then exit 0; fi\n'
                          'if [ "$2" = "import flask, pymysql" ]; then exit 0; fi\n'
                          'if [ "$2" = "import gevent" ]; then [ -z "$CP_TEST_MISSING_GEVENT" ]; exit $?; fi\n'
                          f'exec {shlex.quote(sys.executable)} "$@"\n')
        python.chmod(0o755)
        (bin_dir / 'gunicorn').symlink_to(python)
        flag = self.root / 'discovery-called'
        env = dict(os.environ, PATH=str(bin_dir) + os.pathsep + os.environ['PATH'],
                   CP_TEST_MISSING_GEVENT='')

        def run(name, *args, interpreter='python', **extra):
            return subprocess.run(['bash', str(scripts / name), *args], cwd=self.root,
                                  env=dict(env, CRONPILOT_PY_OVERRIDE=interpreter, **extra),
                                  text=True, capture_output=True, timeout=15)

        for name in ('verify_linux_install.sh', 'verify_install_flow.sh'):
            self.assertEqual(run(name, '--unknown').returncode, 2)
            for interpreter in ('python', str(python)):
                result = run(name, '--install-only', interpreter=interpreter)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn('完整单测由源码检出环境', result.stdout)
                self.assertFalse(flag.exists())
            result = run(name)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue(flag.exists())
            flag.unlink()
        (docs / filenames[0]).unlink()
        result = run('verify_linux_install.sh', '--install-only')
        self.assertEqual(result.returncode, 1)
        self.assertIn(f'FAIL missing doc/ops/{filenames[0]}', result.stdout)
        (bin_dir / 'gunicorn').unlink()
        result = run('verify_install_flow.sh', '--install-only', CP_TEST_MISSING_GEVENT='1')
        self.assertEqual(result.returncode, 1)
        self.assertIn('FAIL gevent in venv', result.stdout)
        self.assertIn('FAIL gunicorn in venv', result.stdout)
        self.assertFalse(flag.exists())
