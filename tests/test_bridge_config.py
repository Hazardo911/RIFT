import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import unittest

from rift.bridge_config import BridgeConfig

ROOT = Path(__file__).resolve().parent.parent


class BridgeConfigTests(unittest.TestCase):
    def test_defaults_and_environment_overrides(self):
        self.assertEqual(BridgeConfig.from_environment({}), BridgeConfig())
        value = BridgeConfig.from_environment({'RIFT_SSH_HOST':'research@lab.local',
            'RIFT_REMOTE_ROOT':'/home/research/RIFT lab','RIFT_REMOTE_PYTHON':'/opt/venv/bin/python'})
        self.assertEqual(value.host, 'research@lab.local')
        self.assertEqual(value.root, '/home/research/RIFT lab')
        self.assertEqual(value.python, '/opt/venv/bin/python')

    def test_host_option_and_control_injection_rejected(self):
        for host in ['-oProxyCommand=bad', 'lab; echo bad', 'lab\nother', '', 'user@-host', 'a b']:
            with self.subTest(host=host), self.assertRaises(ValueError):
                BridgeConfig(host=host)

    def test_invalid_paths_fail_before_ssh(self):
        for args in [{'root':'relative'}, {'root':'/home/../other'}, {'root':'/tmp/x\n'},
                     {'python':''}, {'python':'-c'}, {'python':'../python'}]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                BridgeConfig(**args)
        env = dict(os.environ, RIFT_SSH_HOST='-bad')
        run = subprocess.run([sys.executable, 'scripts/windows_runner.py', '--check-connection'],
                             cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(run.returncode, 2)
        self.assertIn('Invalid SSH', run.stderr)

    def test_paths_and_arguments_are_shell_quoted(self):
        config = BridgeConfig(root="/tmp/lab's folder; echo bad", python='/opt/py thon')
        tokens = shlex.split(config.ssh_command(['-c', 'print("hello")'])[-1])
        self.assertEqual(tokens, ['cd', config.root, '&&', config.python, '-c', 'print("hello")'])

    @unittest.skipUnless(sys.platform == 'linux', 'Remote shell behavior requires Linux')
    def test_real_shell_preserves_metacharacters_in_directory(self):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary) / "lab'; echo unwanted; #"
            directory.mkdir()
            config = BridgeConfig(root=str(directory), python=sys.executable)
            command = config.ssh_command(['-c', 'import os,json; print(json.dumps(os.getcwd()))'])[-1]
            output = subprocess.check_output(['/bin/sh', '-c', command], text=True)
            self.assertEqual(json.loads(output), str(directory))

    def test_configuration_fingerprint_tracks_settings(self):
        self.assertEqual(BridgeConfig().sha256, BridgeConfig.from_environment({}).sha256)
        self.assertNotEqual(BridgeConfig().sha256, BridgeConfig(host='another-host').sha256)
