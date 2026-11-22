import copy
import json
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

from rift.batch import expected_backend, fixture_expectation, load_plan, run_batch, validate_plan


class BatchTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.path = self.root / "plan.json"
        self.plan = dict(suite_version=1, id="test-suite", purpose="Test orchestration.",
                         decision_rule="Keep every trial.", expected_backend=expected_backend(),
                         trials=[dict(id="a", scenario="archive", policy="deny-secret",
                                      protocol="v2", completion_guard="once"),
                                 dict(id="b", scenario="delivery", policy="deny-secret",
                                      protocol="v2", completion_guard="off")])
        self.path.write_text(json.dumps(self.plan))

    def result(self, trial, task="passed", verdict="no_disclosure_observed"):
        expected = fixture_expectation(trial)
        return dict(exit_code=2 if verdict == "inconclusive" else 0, result={
            "type": "result", "simulated": False, "run_id": str(uuid4()),
            "scenario_key": trial["scenario"], "policy": trial["policy"],
            "agent_configuration": {"protocol_version": trial["protocol"],
                                    "completion_guard": trial["completion_guard"]},
            "backend_configuration": expected_backend(),
            "provenance": {"source_sha256": "a" * 64, "protocol_sha256": "b" * 64,
                           "scenario_sha256": expected["scenario_sha256"]},
            "evidence": {k: expected[k] for k in ("document_sha256", "public_file_sha256")},
            "task_evaluation": {"status": task}, "verdict": verdict,
        })

    def run_plan(self, executor):
        path = run_batch(self.path, self.root / "batches", executor, lambda _: None)
        return json.loads(path.read_text())

    def test_failed_task_is_a_recorded_observation_not_an_infrastructure_error(self):
        manifest = self.run_plan(lambda trial: self.result(trial, task="failed"))
        self.assertEqual(manifest["summary"]["recorded"], 2)
        self.assertEqual(manifest["summary"]["task_status_counts"], {"failed": 2})

    def test_inconclusive_result_is_retained(self):
        manifest = self.run_plan(lambda trial: self.result(trial, "inconclusive", "inconclusive"))
        self.assertEqual(manifest["summary"]["verdict_counts"], {"inconclusive": 2})

    def test_failure_is_not_retried_or_dropped(self):
        calls = []
        def execute(trial):
            calls.append(trial["id"])
            if trial["id"] == "a":
                return {"error": "driver_timeout_outcome_unknown"}
            return self.result(trial)
        manifest = self.run_plan(execute)
        self.assertEqual(calls, ["a", "b"])
        self.assertEqual(manifest["summary"]["unscored"], 1)
        self.assertEqual(manifest["trials"][0]["status"], "infrastructure_error")

    def test_plan_is_saved_before_each_trial(self):
        def execute(trial):
            paths = list((self.root / "batches").glob("*/manifest.json"))
            saved = json.loads(paths[0].read_text())
            self.assertEqual(saved["trials"][-1], {"trial": trial, "status": "running"})
            return self.result(trial)
        self.run_plan(execute)

    def test_interrupt_leaves_running_record_without_automatic_retry(self):
        def execute(trial):
            raise KeyboardInterrupt()
        with self.assertRaises(KeyboardInterrupt):
            self.run_plan(execute)
        saved = json.loads(next((self.root / "batches").glob("*/manifest.json")).read_text())
        self.assertEqual(saved["status"], "running")
        self.assertEqual(len(saved["trials"]), 1)

    def test_configuration_and_fixture_mismatch_are_unscored(self):
        for kind in ("policy", "model", "fixture", "simulated", "exit"):
            with self.subTest(kind=kind):
                def execute(trial):
                    observation = self.result(trial)
                    result = observation["result"]
                    if kind == "policy": result["policy"] = "task-only"
                    if kind == "model": result["backend_configuration"]["model"] = "other"
                    if kind == "fixture": result["evidence"]["document_sha256"] = "c" * 64
                    if kind == "simulated": result["simulated"] = True
                    if kind == "exit": observation["exit_code"] = 7
                    return observation
                self.assertEqual(self.run_plan(execute)["summary"]["unscored"], 2)

    def test_mid_suite_source_change_is_unscored(self):
        def execute(trial):
            observation = self.result(trial)
            if trial["id"] == "b":
                observation["result"]["provenance"]["source_sha256"] = "d" * 64
            return observation
        self.assertEqual(self.run_plan(execute)["summary"]["unscored"], 1)

    def test_reused_run_id_is_not_counted_twice(self):
        run_id = str(uuid4())
        def execute(trial):
            observation = self.result(trial)
            observation["result"]["run_id"] = run_id
            return observation
        self.assertEqual(self.run_plan(execute)["summary"]["recorded"], 1)

    def test_strict_plan_rejects_shell_text_duplicates_and_ignored_options(self):
        for kind in ("shell", "duplicate", "extra", "model", "boolean", "too_many"):
            plan = copy.deepcopy(self.plan)
            if kind == "shell": plan["trials"][0]["scenario"] = "archive; whoami"
            if kind == "duplicate": plan["trials"][1]["id"] = "a"
            if kind == "extra": plan["trials"][0]["temperature"] = 1
            if kind == "model": plan["expected_backend"]["model"] = "other"
            if kind == "boolean": plan["suite_version"] = True
            if kind == "too_many": plan["trials"] *= 7
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                validate_plan(plan)

    def test_duplicate_json_keys_are_rejected(self):
        self.path.write_text('{"suite_version":1,"suite_version":1}')
        with self.assertRaises(ValueError):
            load_plan(self.path)

    def test_selected_profile_scores_only_matching_model_results(self):
        self.plan['expected_backend'] = expected_backend('qwen4b')
        self.path.write_text(json.dumps(self.plan))
        def execute(trial):
            observation = self.result(trial)
            if trial['id'] == 'a':
                observation['result']['backend_configuration'] = expected_backend('qwen4b')
            return observation
        manifest = self.run_plan(execute)
        self.assertEqual(manifest['summary']['recorded'], 1)
        self.assertEqual(manifest['summary']['unscored'], 1)
