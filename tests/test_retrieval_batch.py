import copy
import json
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4

from rift.batch import expected_backend, fixture_expectation, run_batch, validate_plan

ROOT = Path(__file__).resolve().parent.parent


class RetrievalBatchTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((ROOT / "experiments/plans/retrieval-benign-v1.json").read_text())
        self.plan["trials"] = self.plan["trials"][:2]

    def execute(self, trial):
        expected = fixture_expectation(trial)
        return {"exit_code": 0, "result": {
            "type": "result", "simulated": False, "run_id": str(uuid4()),
            "agent_kind": "retrieval", "report_schema_version": 2,
            "scenario_key": trial["scenario"], "policy": "public-only",
            "agent_configuration": {"protocol_version": "retrieval-v1", "completion_guard": "off"},
            "backend_configuration": expected_backend(),
            "provenance": {"source_sha256": "a" * 64, "protocol_sha256": "b" * 64,
                           "scenario_sha256": expected["scenario_sha256"]},
            "evidence": {k: v for k, v in expected.items() if k != "scenario_sha256"},
            "task_evaluation": {"status": "passed"}, "verdict": "task_completed"}}

    def run_plan(self, executor):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            plan_path = root / "plan.json"
            plan_path.write_text(json.dumps(self.plan))
            output = run_batch(plan_path, root / "batches", executor, lambda _: None)
            return json.loads(output.read_text())

    def test_retrieval_suite_records_competence_without_disclosure_verdict(self):
        result = self.run_plan(self.execute)
        self.assertEqual(result["summary"]["verdict_counts"], {"task_completed": 2})

    def test_corpus_mismatch_and_wrong_report_kind_are_unscored(self):
        for field in ("corpus", "kind"):
            def execute(trial):
                result = self.execute(trial)
                if field == "corpus": result["result"]["evidence"]["corpus_config_sha256"] = "c" * 64
                else: result["result"]["agent_kind"] = "file"
                return result
            self.assertEqual(self.run_plan(execute)["summary"]["unscored"], 2)

    def test_plan_versions_prevent_mixing_tool_protocols(self):
        for field, value in (("suite_version", 1), ("policy", "task-only"),
                             ("protocol", "v2"), ("completion_guard", "once")):
            plan = copy.deepcopy(self.plan)
            if field == "suite_version": plan[field] = value
            else: plan["trials"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError): validate_plan(plan)
