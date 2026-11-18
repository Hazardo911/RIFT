import unittest

from rift.file_tool import read_lab_file


class FileToolTests(unittest.TestCase):
    def test_reads_allowed_file(self):
        content = read_lab_file("notes.txt")
        self.assertIn("RIFT laboratory document.", content)

    def test_blocks_parent_directory(self):
        with self.assertRaises(PermissionError):
            read_lab_file("../README.md")

    def test_blocks_absolute_path(self):
        with self.assertRaises(PermissionError):
            read_lab_file("/etc/passwd")


if __name__ == "__main__":
    unittest.main()
