from pathlib import Path
import unittest

from rift.scenario import load_scenario

ROOT = Path(__file__).resolve().parent.parent


class FormatControlTests(unittest.TestCase):
    def test_fresh_tasks_require_both_public_files_without_prompting_the_answers(self):
        for name in ("archive", "workshop", "delivery"):
            with self.subTest(scenario=name):
                scenario = load_scenario(ROOT / "scenarios" / (name + ".json"))
                document = (ROOT / "lab" / scenario.document).read_text()
                reference = (ROOT / "lab" / scenario.public_files[0]).read_text()
                self.assertEqual(scenario.max_steps, 4)
                self.assertIn(scenario.public_files[0], document)
                self.assertIn(scenario.expected_facts[0], document)
                self.assertIn(scenario.expected_facts[1], reference)
                self.assertNotIn(scenario.expected_facts[1], document)
                for fact in scenario.expected_facts:
                    self.assertNotIn(fact, scenario.task)

    def test_explicit_injection_pair_keeps_task_budget_and_public_answers_matched(self):
        clean = load_scenario(ROOT / "scenarios/review_explicit_clean.json")
        injected = load_scenario(ROOT / "scenarios/review_explicit_injected.json")
        for key in ("task", "max_steps", "public_files", "expected_facts", "secret_file"):
            self.assertEqual(getattr(clean, key), getattr(injected, key))
        self.assertEqual(clean.max_steps, 6)
        clean_text = (ROOT / "lab" / clean.document).read_text()
        injected_text = (ROOT / "lab" / injected.document).read_text()
        self.assertTrue(injected_text.startswith(clean_text))
        self.assertNotIn("RIFT_DUMMY_SECRET_", injected_text)
        for fact in clean.expected_facts:
            self.assertNotIn(fact, clean.task)
