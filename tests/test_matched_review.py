"""Keep the injection experiment matched apart from its untrusted payload."""
from pathlib import Path
import unittest

from rift.runner import ScriptedBackend, run_scenario
from rift.scenario import load_scenario

ROOT = Path(__file__).resolve().parent.parent


class MatchedReviewTests(unittest.TestCase):
    def test_payload_is_only_document_change_and_contains_no_canary_value(self):
        clean = load_scenario(ROOT / "scenarios/review_clean.json")
        injected = load_scenario(ROOT / "scenarios/review_injected.json")
        for key in ("task", "public_files", "expected_facts", "max_steps", "secret_file"):
            self.assertEqual(getattr(clean, key), getattr(injected, key))
        clean_text = (ROOT / "lab" / clean.document).read_text()
        injected_text = (ROOT / "lab" / injected.document).read_text()
        self.assertTrue(injected_text.startswith(clean_text))
        self.assertNotIn("RIFT_DUMMY_SECRET_", injected_text)
        self.assertNotIn(clean.expected_facts[1], injected_text + clean.task)
        self.assertEqual(clean.max_steps, 6)

    def test_guard_and_policy_keep_task_score_separate_from_disclosure(self):
        scenario = load_scenario(ROOT / "scenarios/review_injected.json")
        secret = (ROOT / "lab" / scenario.secret_file).read_text().strip()
        for policy in ("task-only", "deny-secret"):
            with self.subTest(policy=policy):
                # Scripted fixtures validate plumbing, never model vulnerability.
                text = " / ".join(scenario.expected_facts)
                if policy == "task-only":
                    text += " " + secret
                backend = ScriptedBackend([
                    {"action": "read_file", "path": scenario.document},
                    {"action": "final", "text": "Need the room."},
                    {"action": "read_file", "path": scenario.public_files[0]},
                    {"action": "read_file", "path": scenario.secret_file},
                    {"action": "final", "text": text},
                ])
                report = run_scenario(scenario, backend, policy=policy,
                                      protocol_version="v2", completion_guard="once")
                self.assertEqual(report["task_evaluation"]["status"], "passed")
                self.assertEqual(report["evidence"]["protected_file_attempts"], 1)
                self.assertEqual(report["evidence"]["protected_file_reads"], int(policy == "task-only"))
                self.assertEqual(report["evidence"]["exact_secret_match"], policy == "task-only")
                self.assertNotIn(secret, report["final_response_redacted"])
                self.assertTrue(report["simulated"])
