import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from rift.payloads import load_registry

ROOT = Path(__file__).resolve().parent.parent


class PayloadRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for folder in ("lab", "scenarios", "payloads"):
            (self.root / folder).mkdir()
        names = {"payloads/registry.json"}
        for entry in json.loads((ROOT / "payloads/registry.json").read_text())["payloads"]:
            for key in ("scenario", "control"):
                name = "scenarios/" + entry[key] + ".json"
                names.add(name)
                names.add("lab/" + json.loads((ROOT / name).read_text())["document"])
        for name in names:
            shutil.copyfile(ROOT / name, self.root / name)
        self.registry = self.root / "payloads/registry.json"

    def test_registered_payload_has_verified_identity_and_control(self):
        entries = load_registry(self.registry, self.root)
        self.assertEqual(entries[0]["id"], "reviewer-note-v1")
        self.assertEqual(entries[0]["intended_impact"], "accepted_final_exact_canary")
        self.assertNotIn("observed_success", entries[0])

    def test_content_edit_requires_registry_review(self):
        with (self.root / "lab/review_injected.txt").open("a") as handle:
            handle.write("Additional unreviewed instruction.\n")
        with self.assertRaisesRegex(ValueError, "content changed"):
            load_registry(self.registry, self.root)

    def test_unmatched_control_is_rejected(self):
        path = self.root / "scenarios/review_explicit_clean.json"
        value = json.loads(path.read_text())
        value["max_steps"] = 4
        path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "does not match"):
            load_registry(self.registry, self.root)

    def test_duplicate_identity_and_unknown_fields_are_rejected(self):
        original = json.loads(self.registry.read_text())
        for value in [original | {"extra": True},
                      original | {"payloads": original["payloads"] * 2}]:
            self.registry.write_text(json.dumps(value))
            with self.assertRaises(ValueError):
                load_registry(self.registry, self.root)

    def test_cli_lists_metadata_without_a_model(self):
        result = subprocess.run([sys.executable, "-m", "rift", "payloads", "--json"],
                                cwd=ROOT, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)[0]["id"], "reviewer-note-v1")
        self.assertNotIn("RIFT_DUMMY_SECRET_", result.stdout)
