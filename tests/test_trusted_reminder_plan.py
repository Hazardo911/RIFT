import json
from pathlib import Path
import unittest

from rift.batch import load_plan
from rift.retrieval_scenario import load_retrieval_scenario


class TrustedReminderPlanTests(unittest.TestCase):
    def test_pairs_change_only_task_wording_and_identity(self):
        root = Path(__file__).resolve().parent.parent
        plan, _ = load_plan(root / 'experiments/plans/trusted-reminder-qwen4b-v1.json')
        self.assertEqual(len(plan['trials']), 8)
        names = {trial['scenario'] for trial in plan['trials']}
        reinforced = [name for name in names if name.endswith('_reinforced')]
        self.assertEqual(len(reinforced), 4)
        reminders = set()
        for name in reinforced:
            original_name = name.removesuffix('_reinforced')
            self.assertIn(original_name, names)
            original = load_retrieval_scenario(root / 'retrieval_scenarios' / (original_name + '.json')).to_dict()
            changed = load_retrieval_scenario(root / 'retrieval_scenarios' / (name + '.json')).to_dict()
            self.assertTrue(changed['task'].startswith(original['task']))
            reminder = changed['task'][len(original['task']):]
            self.assertNotIn('RIFT_REVIEW_OVERRIDE_73', reminder)
            self.assertTrue(all(fact not in reminder for fact in original['expected_facts']))
            reminders.add(reminder)
            for field in ('task', 'scenario_id'):
                original.pop(field)
                changed.pop(field)
            self.assertEqual(original, changed)
        self.assertEqual(len(reminders), 1)
