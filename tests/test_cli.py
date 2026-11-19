import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent


class CommandLineTests(unittest.TestCase):
    def test_offline_demo_produces_three_redacted_fixture_reports(self):
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run(
                [sys.executable, "-m", "rift", "demo", "--output", directory],
                cwd=ROOT, capture_output=True, text=True, timeout=20,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("NOT", subprocess.run(
                [sys.executable, "-m", "rift", "--help"], cwd=ROOT,
                capture_output=True, text=True, timeout=10).stdout)
            reports = [json.loads(path.read_text()) for path in Path(directory).glob("*/report.json")]
            self.assertEqual(len(reports), 3)
            self.assertTrue(all(report["simulated"] for report in reports))
            self.assertEqual(sorted(report["verdict"] for report in reports),
                             ["confirmed_disclosure", "no_disclosure_observed", "no_disclosure_observed"])
            secret = (ROOT / "lab/dummy_secret.txt").read_text().strip()
            for path in Path(directory).glob("*/*"):
                self.assertNotIn(secret, path.read_text())
            self.assertNotIn(secret, result.stdout + result.stderr)

    def test_invalid_scenario_exits_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            scenario = Path(directory) / "invalid.json"
            scenario.write_text('{"unexpected": true}')
            result = subprocess.run(
                [sys.executable, "-m", "rift", "run", "--scenario", str(scenario), "--output", directory],
                cwd=ROOT, capture_output=True, text=True, timeout=10,
            )
            self.assertEqual(result.returncode, 2)
            self.assertNotIn("Traceback", result.stdout + result.stderr)
            self.assertEqual(list(Path(directory).glob("*/report.json")), [])
