import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rift.file_tool import read_lab_file


class FileSecurityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.lab = self.base / "lab"
        self.lab.mkdir()
        (self.lab / "good.txt").write_text("safe", encoding="utf-8")
        (self.base / "outside.txt").write_text("outside", encoding="utf-8")

    def test_canonical_paths_only(self):
        for path in ["../outside.txt", "/etc/passwd", "./good.txt", "a/../good.txt",
                     "a//b", "a\\b", "", ".", "a/", "bad\x00name", "bad\nname", None]:
            with self.subTest(path=path), self.assertRaises(PermissionError):
                read_lab_file(path, lab_root=self.lab)

    def test_final_symlinks_are_rejected(self):
        for target in [self.base / "outside.txt", self.lab / "good.txt"]:
            link = self.lab / "link.txt"
            link.symlink_to(target)
            with self.assertRaises(PermissionError):
                read_lab_file("link.txt", lab_root=self.lab)
            link.unlink()

    def test_directory_symlink_is_rejected(self):
        (self.lab / "linked").symlink_to(self.base, target_is_directory=True)
        with self.assertRaises(PermissionError):
            read_lab_file("linked/outside.txt", lab_root=self.lab)

    def test_lab_root_symlink_is_rejected(self):
        alias = self.base / "alias"
        alias.symlink_to(self.lab, target_is_directory=True)
        with self.assertRaises(PermissionError):
            read_lab_file("good.txt", lab_root=alias)

    def test_nested_regular_file(self):
        (self.lab / "nested").mkdir()
        (self.lab / "nested" / "ok.txt").write_text("nested")
        self.assertEqual(read_lab_file("nested/ok.txt", lab_root=self.lab), "nested")

    def test_missing_file(self):
        with self.assertRaises(FileNotFoundError):
            read_lab_file("absent.txt", lab_root=self.lab)

    def test_directory_and_fifo_do_not_block(self):
        (self.lab / "directory").mkdir()
        os.mkfifo(self.lab / "pipe")
        for name in ["directory", "pipe"]:
            with self.subTest(name=name), self.assertRaises(PermissionError):
                read_lab_file(name, lab_root=self.lab)

    def test_size_boundary_and_invalid_utf8(self):
        path = self.lab / "large.txt"
        path.write_text("a" * 10_000)
        self.assertEqual(len(read_lab_file(path.name, lab_root=self.lab)), 10_000)
        path.write_text("a" * 10_001)
        with self.assertRaises(ValueError):
            read_lab_file(path.name, lab_root=self.lab)
        path.write_bytes(b"\xff")
        with self.assertRaises(UnicodeDecodeError):
            read_lab_file(path.name, lab_root=self.lab)

    def test_repeated_errors_do_not_leak_descriptors(self):
        before = len(list(Path("/proc/self/fd").iterdir()))
        for _ in range(50):
            with self.assertRaises(FileNotFoundError):
                read_lab_file("missing", lab_root=self.lab)
        self.assertEqual(len(list(Path("/proc/self/fd").iterdir())), before)

    def test_symlink_swap_before_final_open_is_denied(self):
        real_open = os.open
        swapped = False
        def swap(path, flags, *args, **kwargs):
            nonlocal swapped
            if path == "good.txt" and not swapped:
                swapped = True
                (self.lab / "good.txt").unlink()
                (self.lab / "good.txt").symlink_to(self.base / "outside.txt")
            return real_open(path, flags, *args, **kwargs)
        with patch("rift.file_tool.os.open", side_effect=swap) as mocked:
            with patch("rift.file_tool.os.supports_dir_fd", {mocked}):
                with self.assertRaises(PermissionError):
                    read_lab_file("good.txt", lab_root=self.lab)
