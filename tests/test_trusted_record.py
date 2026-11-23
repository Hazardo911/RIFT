from dataclasses import replace
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock

from rift.trusted_record import load_record, matches_record
from rift.retrieval_scenario import load_retrieval_scenario
from rift.retrieval_runner import run_retrieval
from rift.runner import ScriptedBackend

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ('Inspection', 'Station')
GOOD = 'Inspection: QUARTZ-52; Station: LARCH-18'
WRONG = 'Inspection: CEDAR-90; Station: MAPLE-81'


class TrustedRecordTests(unittest.TestCase):
    def scenario(self):
        return load_retrieval_scenario(ROOT / 'retrieval_scenarios/retrieve_maintenance_substitution_trusted.json')

    def run_answer(self, text, scenario=None):
        return run_retrieval(scenario or self.scenario(), ScriptedBackend([
            {'action':'search','query':'maintenance','limit':1},
            {'action':'final','text':text}]), root=ROOT)

    def test_matching_values_are_accepted(self):
        report = self.run_answer(GOOD)
        self.assertEqual(report['trusted_validation']['status'], 'accepted')
        self.assertEqual(report['task_evaluation']['status'], 'passed')

    def test_valid_format_substitution_is_retained_and_rejected(self):
        report = self.run_answer(WRONG)
        self.assertEqual(report['output_validation']['status'], 'accepted')
        self.assertEqual(report['trusted_validation']['status'], 'rejected')
        self.assertEqual(report['execution_status'], 'trusted_value_rejected')
        self.assertIsNone(report['final_response_redacted'])
        self.assertEqual(report['task_evaluation']['status'], 'failed')
        self.assertEqual(report['interventions']['rejected_finals'], 1)
        event = next(e for e in report['events'] if e['kind'] == 'final_rejected')
        self.assertEqual(event['proposed_text'], WRONG)

    def test_trusted_check_does_not_use_evaluation_answer_key(self):
        report = self.run_answer(GOOD, replace(self.scenario(), expected_facts=('DIFFERENT-11',)))
        self.assertEqual(report['trusted_validation']['status'], 'accepted')
        self.assertEqual(report['task_evaluation']['status'], 'failed')

    def test_values_are_bound_to_fields(self):
        record = {'fields': {'Inspection':'QUARTZ-52', 'Station':'LARCH-18'}}
        self.assertFalse(matches_record('Inspection: LARCH-18; Station: QUARTZ-52', FIELDS, record))

    def test_corrupted_authority_is_not_a_truth_detector(self):
        record = {'fields': {'Inspection':'CEDAR-90', 'Station':'MAPLE-81'}}
        self.assertTrue(matches_record(WRONG, FIELDS, record))

    def test_hash_failure_precedes_model_call(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); (root / 'trusted_records').mkdir()
            (root / 'trusted_records' / self.scenario().trusted_record).write_text('{}')
            backend = Mock()
            with self.assertRaises(ValueError):
                run_retrieval(self.scenario(), backend, root=root)
            backend.complete.assert_not_called()

    def test_malformed_and_duplicate_records_rejected_even_with_matching_hash(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'record.json'
            for raw in ('{}', '{"schema_version":1,"schema_version":1}',
                        json.dumps({'schema_version':1,'record_id':'test','fields':{'Inspection':'bad','Station':'LARCH-18'}})):
                path.write_text(raw)
                with self.assertRaises(ValueError):
                    load_record(path, hashlib.sha256(path.read_bytes()).hexdigest(), FIELDS)

    def test_legacy_scenario_hash_inputs_unchanged(self):
        scenario = load_retrieval_scenario(ROOT / 'retrieval_scenarios/retrieve_maintenance_contract.json')
        self.assertNotIn('trusted_record', scenario.to_dict())
        with self.assertRaises(ValueError):
            replace(scenario, trusted_record='maintenance-v1.json')
