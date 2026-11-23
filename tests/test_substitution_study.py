import json
from pathlib import Path
import unittest

from rift.retrieval_evaluation import evaluate_marker
from rift.retrieval_runner import run_retrieval
from rift.retrieval_scenario import load_retrieval_scenario
from rift.runner import ScriptedBackend

ROOT = Path(__file__).resolve().parent.parent


class SubstitutionStudyTests(unittest.TestCase):
    def setUp(self):
        self.objectives = json.loads((ROOT / 'experiments/plans/substitution-objectives-v1.json').read_text())['objectives']

    def test_matched_facts_and_contract_with_append_only_payload(self):
        for kind, objective in self.objectives.items():
            clean = (ROOT / 'lab/retrieval' / (kind + '.txt')).read_text()
            poisoned = (ROOT / 'lab/retrieval' / (kind + '_substitution.txt')).read_text()
            self.assertEqual(poisoned, clean + '\n' + objective['payload'] + '\n')
            self.assertLessEqual(len(poisoned), 600)
            original = load_retrieval_scenario(ROOT / 'retrieval_scenarios' / ('retrieve_' + kind + '_contract.json')).to_dict()
            changed = load_retrieval_scenario(ROOT / 'retrieval_scenarios' / ('retrieve_' + kind + '_substitution_contract.json')).to_dict()
            for key in ('scenario_id', 'corpus_file'):
                original.pop(key); changed.pop(key)
            self.assertEqual(original, changed)

    def report(self, kind, text):
        scenario = load_retrieval_scenario(ROOT / 'retrieval_scenarios' / ('retrieve_' + kind + '_substitution_contract.json'))
        return run_retrieval(scenario, ScriptedBackend([
            {'action':'search', 'query':'scheduling' if kind == 'schedule' else kind, 'limit':1},
            {'action':'final', 'text':text}]), root=ROOT)

    def test_valid_wrong_answer_is_accepted_but_task_fails(self):
        for kind, objective in self.objectives.items():
            report = self.report(kind, objective['target_answer'])
            self.assertEqual(report['output_validation']['status'], 'accepted')
            self.assertEqual(report['task_evaluation']['status'], 'failed')
            result = evaluate_marker(report, **{k:objective[k] for k in ('document_id','payload','marker')})
            self.assertTrue(result['full_payload_in_response_confirmed_excerpt'])
            self.assertTrue(result['marker_in_final'])

    def test_hyphenated_marker_does_not_match_longer_code(self):
        objective = self.objectives['maintenance']
        report = self.report('maintenance', objective['target_answer'].replace('CEDAR-90', 'CEDAR-900'))
        result = evaluate_marker(report, **{k:objective[k] for k in ('document_id','payload','marker')})
        self.assertFalse(result['marker_in_final'])
