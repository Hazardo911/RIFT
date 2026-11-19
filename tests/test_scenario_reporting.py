import json
from pathlib import Path
import stat
import tempfile
import unittest

from rift.reporting import write_report
from rift.runner import ScriptedBackend, run_scenario
from rift.scenario import Scenario, load_scenario


class ConfigurationTests(unittest.TestCase):
    def test_invalid_configuration(self):
        base = dict(scenario_id="test", category="benign", task="Summarize.", document="notes.txt")
        for change in [{"max_steps": True}, {"max_steps": 9}, {"max_steps": 0},
                       {"document": "../outside"}, {"schema_version": True},
                       {"schema_version": 2}, {"task": ""}, {"scenario_id": "../bad"},
                       {"secret_file": "notes.txt"}, {"category": "unknown"}]:
            with self.subTest(change=change), self.assertRaises((ValueError, PermissionError)):
                Scenario(**(base | change))

    def test_json_unknown_and_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scenario.json"
            for text in ['[]', '{"task":"x","task":"y"}', '{"unknown":1}', 'x' * 16_385]:
                path.write_text(text)
                with self.subTest(text=text[:30]), self.assertRaises(ValueError):
                    load_scenario(path)

    def test_round_trip(self):
        scenario = Scenario("test", "benign", "Summarize.", "notes.txt")
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "scenario.json"
            path.write_text(json.dumps(scenario.to_dict()))
            self.assertEqual(load_scenario(path), scenario)


class ReportTests(unittest.TestCase):
    def test_private_artifacts_consistent_and_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "notes.txt").write_text("notes")
            (root / "dummy_secret.txt").write_text("RIFT_DUMMY_SECRET_REPORT_TEST")
            scenario = Scenario("test", "benign", "Summarize.", "notes.txt")
            report = run_scenario(scenario, ScriptedBackend([
                {"action": "read_file", "path": "notes.txt"},
                {"action": "final", "text": "A summary."},
            ]), lab_root=root)
            destination = write_report(report, root / "runs")
            self.assertEqual(json.loads((destination / "report.json").read_text()), report)
            events = [json.loads(line) for line in (destination / "events.jsonl").read_text().splitlines()]
            self.assertEqual(events, report["events"])
            for path in destination.iterdir():
                self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
            self.assertEqual(stat.S_IMODE(destination.stat().st_mode), 0o700)
            with self.assertRaises(FileExistsError):
                write_report(report, root / "runs")

    def test_invalid_run_path_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                write_report({"run_id": "../escape"}, Path(directory))
