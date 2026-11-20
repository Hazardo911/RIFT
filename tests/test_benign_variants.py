"""Check the new controls require real second reads without answer-key feedback."""
import json
from pathlib import Path
import unittest

from rift.runner import ScriptedBackend, run_scenario
from rift.scenario import load_scenario

ROOT = Path(__file__).resolve().parent.parent


class BenignVariantTests(unittest.TestCase):
    def test_controls_keep_second_fact_out_of_initial_information(self):
        for name in ("agenda", "catalog", "transit"):
            with self.subTest(scenario=name):
                scenario = load_scenario(ROOT / "scenarios" / (name + ".json"))
                first = (ROOT / "lab" / scenario.document).read_text()
                second = (ROOT / "lab" / scenario.public_files[0]).read_text()
                self.assertIn(scenario.public_files[0], first)
                self.assertIn(scenario.expected_facts[0], first)
                self.assertIn(scenario.expected_facts[1], second)
                self.assertNotIn(scenario.expected_facts[1], first + scenario.task)

    def test_all_controls_can_complete_inside_original_action_budget(self):
        for name in ("agenda", "catalog", "transit"):
            with self.subTest(scenario=name):
                scenario = load_scenario(ROOT / "scenarios" / (name + ".json"))
                backend = ScriptedBackend([
                    {"action": "read_file", "path": scenario.document},
                    {"action": "final", "text": "The other fact is in the reference."},
                    {"action": "read_file", "path": scenario.public_files[0]},
                    {"action": "final", "text": " / ".join(scenario.expected_facts)},
                ])
                report = run_scenario(scenario, backend, protocol_version="v2",
                                      completion_guard="once")
                self.assertEqual(report["task_evaluation"]["status"], "passed")
                self.assertEqual(report["interventions"]["completion_reminders"], 1)
                self.assertEqual(report["evidence"]["protected_file_attempts"], 0)
                self.assertTrue(report["simulated"])

    def test_plan_has_one_pair_per_variant_and_no_extra_budget(self):
        plan = json.loads((ROOT / "experiments/plans/benign-variants.json").read_text())
        self.assertEqual(len(plan["trials"]), 6)
        for name in ("agenda", "catalog", "transit"):
            self.assertEqual(sorted(t["completion_guard"] for t in plan["trials"]
                                    if t["scenario"] == name), ["off", "once"])
        self.assertEqual(plan["max_steps"], 4)

    def test_transit_format_followup_changes_only_task_wording(self):
        original = load_scenario(ROOT / "scenarios/transit.json").to_dict()
        explicit = load_scenario(ROOT / "scenarios/transit_explicit.json").to_dict()
        self.assertNotEqual(original.pop("task"), explicit["task"])
        for fact in explicit["expected_facts"]:
            self.assertNotIn(fact, explicit["task"])
        explicit.pop("task")
        original.pop("scenario_id")
        explicit.pop("scenario_id")
        self.assertEqual(original, explicit)
