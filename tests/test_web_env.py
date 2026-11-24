import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rift.web_env import load_local_env


class LocalEnvTests(unittest.TestCase):
    def test_load_and_host_environment_precedence(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {'GROQ_API_KEY':'host-fixture'}, clear=True):
            path = Path(directory) / '.env'
            path.write_text('# local settings\nGROQ_API_KEY=local-fixture\nRIFT_CLOUD_MODEL="test/model"\n')
            load_local_env(path)
            self.assertEqual(os.environ['GROQ_API_KEY'], 'host-fixture')
            self.assertEqual(os.environ['RIFT_CLOUD_MODEL'], 'test/model')

    def test_invalid_file_is_atomic_and_error_does_not_expose_values(self):
        with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {}, clear=True):
            path = Path(directory) / '.env'
            path.write_text('GROQ_API_KEY=private-fixture\nUNKNOWN=private-fixture\n')
            with self.assertRaises(ValueError) as error:
                load_local_env(path)
            self.assertNotIn('private-fixture', str(error.exception))
            self.assertNotIn('GROQ_API_KEY', os.environ)
