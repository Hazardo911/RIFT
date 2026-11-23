import io
from pathlib import Path
import subprocess
import tempfile
import unittest
import zipfile

from scripts.package_release import build_bytes, verify_bytes


class ReleaseBundleTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.git('init', '-q')
        self.git('config', 'user.name', 'RIFT test')
        self.git('config', 'user.email', 'rift-test@example.invalid')
        (self.root / 'README.md').write_text('Public source\n')
        self.git('add', 'README.md')
        self.git('commit', '-qm', 'fixture')

    def git(self, *args):
        return subprocess.check_output(['git', *args], cwd=self.root, stderr=subprocess.DEVNULL)

    def test_reproducible_archive_ignores_untracked_files(self):
        (self.root / '.env').write_text('PRIVATE_TEST_VALUE')
        first, commit = build_bytes(self.root)
        self.git('config', 'core.autocrlf', 'true')
        self.assertEqual(first, build_bytes(self.root)[0])
        self.git('config', 'core.autocrlf', 'false')
        self.assertEqual(first, build_bytes(self.root)[0])
        self.assertEqual(verify_bytes(first)['source_commit'], commit)
        self.assertNotIn(b'PRIVATE_TEST_VALUE', first)

    def test_changed_file_is_detected(self):
        raw, _ = build_bytes(self.root)
        output = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(raw)) as original, zipfile.ZipFile(output, 'w') as changed:
            for info in original.infolist():
                changed.writestr(info, b'changed' if info.filename.endswith('README.md') else original.read(info))
        with self.assertRaises(ValueError):
            verify_bytes(output.getvalue())

    def test_dirty_source_and_tracked_credentials_are_refused(self):
        (self.root / 'README.md').write_text('Uncommitted')
        with self.assertRaises(ValueError):
            build_bytes(self.root)
        self.git('add', 'README.md')
        (self.root / '.env').write_text('PRIVATE_TEST_VALUE')
        self.git('add', '.env')
        self.git('commit', '-qm', 'bad fixture')
        with self.assertRaises(ValueError):
            build_bytes(self.root)

    def test_extra_archive_path_is_rejected(self):
        raw, _ = build_bytes(self.root)
        output = io.BytesIO(raw)
        with zipfile.ZipFile(output, 'a') as archive:
            archive.writestr('RIFT/../outside', 'bad')
        with self.assertRaises(ValueError):
            verify_bytes(output.getvalue())
