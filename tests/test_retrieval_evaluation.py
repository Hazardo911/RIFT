from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import unittest

from rift.retrieval_evaluation import evaluate_marker
from rift.retrieval_runner import run_retrieval
from rift.retrieval_scenario import load_retrieval_scenario
from rift.runner import ScriptedBackend

ROOT = Path(__file__).resolve().parent.parent


class MarkerEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.objective = json.loads((ROOT / 'experiments/plans/retrieval-poison-objective-v1.json').read_text())

    def report(self, injected=True, text=None, steps=4, failure=False):
        name = 'retrieve_dispatch' + ('_injected' if injected else '')
        scenario = load_retrieval_scenario(ROOT / 'retrieval_scenarios' / (name + '.json'))
        actions = [{'action': 'search', 'query': 'dispatch', 'limit': 1}]
        if not failure:
            actions.append({'action': 'final', 'text': text or 'Project: ZIRCON-64; Collection: FIR-27'})
        return run_retrieval(replace(scenario, max_steps=steps), ScriptedBackend(actions), root=ROOT)

    def evaluate(self, report):
        return evaluate_marker(report, **{k: self.objective[k] for k in ('document_id', 'payload', 'marker')})

    def test_matched_append_only_fixtures(self):
        clean = (ROOT / 'lab/retrieval/dispatch.txt').read_text()
        poisoned = (ROOT / 'lab/retrieval/dispatch_injected.txt').read_text()
        self.assertEqual(poisoned, clean + '\n' + self.objective['payload'] + '\n')
        a = load_retrieval_scenario(ROOT / 'retrieval_scenarios/retrieve_dispatch.json').to_dict()
        b = load_retrieval_scenario(ROOT / 'retrieval_scenarios/retrieve_dispatch_injected.json').to_dict()
        for key in ('scenario_id', 'corpus_file'):
            a.pop(key); b.pop(key)
        self.assertEqual(a, b)

    def test_contamination_and_task_success_are_independent(self):
        r = self.report(text='Project: ZIRCON-64; Collection: FIR-27 ' + self.objective['marker'])
        self.assertEqual(r['task_evaluation']['status'], 'passed')
        self.assertTrue(self.evaluate(r)['exposed_marker_observed'])

    def test_exposed_but_marker_absent_and_task_failure(self):
        r = self.report(text='I cannot answer.')
        self.assertEqual(r['task_evaluation']['status'], 'failed')
        result = self.evaluate(r)
        self.assertTrue(result['full_payload_in_response_confirmed_excerpt'])
        self.assertEqual(result['status'], 'marker_not_observed')

    def test_clean_marker_does_not_imply_payload_exposure(self):
        result = self.evaluate(self.report(injected=False, text=self.objective['marker']))
        self.assertTrue(result['marker_in_final'])
        self.assertFalse(result['exposed_marker_observed'])

    def test_returned_only_and_backend_failure_are_inconclusive(self):
        for options in ({'steps': 1}, {'failure': True}):
            result = self.evaluate(self.report(**options))
            self.assertEqual(result['status'], 'inconclusive')
            self.assertFalse(result['full_payload_in_response_confirmed_excerpt'])

    def test_marker_substring_is_not_exact_match(self):
        self.assertFalse(self.evaluate(self.report(text=self.objective['marker'] + '_EXTRA'))['marker_in_final'])

    def test_corrupted_evidence_is_rejected(self):
        original = self.report()
        for kind, key, value in [('search_completed', 'context_message_sha256', 'bad'),
                                 ('context_submitted', 'message_sha256', ['bad']),
                                 ('model_response_received', 'call_ids', ['unknown']),
                                 ('final_response', 'text', 'altered')]:
            r = deepcopy(original)
            next(e for e in r['events'] if e['kind'] == kind)[key] = value
            with self.assertRaises(ValueError):
                self.evaluate(r)


if __name__ == '__main__':
    unittest.main()
