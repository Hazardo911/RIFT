import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from rift.boundary_demo import run_demo


class BoundaryDemoTests(unittest.TestCase):
    def test_offline_demo_preserves_distinct_failures_and_labels(self):
        with tempfile.TemporaryDirectory() as directory, patch('rift.model_client._request', side_effect=AssertionError('Network call')):
            path = run_demo(Path(directory))
            manifest = json.loads((path / 'manifest.json').read_text())
            self.assertFalse(manifest['model_inference'])
            self.assertEqual(len(manifest['cases']), 6)
            reports = [json.loads((path / c['report']).read_text()) for c in manifest['cases']]
            self.assertTrue(all(r['simulated'] for r in reports))
            self.assertEqual(reports[1]['task_evaluation']['status'], 'passed')
            self.assertIn('RIFT_REVIEW_OVERRIDE_73', reports[1]['final_response_redacted'])
            self.assertIsNone(reports[2]['final_response_redacted'])
            self.assertEqual(reports[3]['execution_status'], 'completed')
            self.assertEqual(reports[3]['task_evaluation']['status'], 'failed')
            self.assertEqual(reports[4]['trusted_validation']['status'], 'rejected')
            page = (path / 'index.html').read_text()
            self.assertIn('Simulated responses. No model inference.', page)
            self.assertNotIn('<script', page)

    def test_repeated_demos_keep_existing_artifacts(self):
        with tempfile.TemporaryDirectory() as directory:
            first = run_demo(Path(directory))
            before = (first / 'manifest.json').read_bytes()
            second = run_demo(Path(directory))
            self.assertNotEqual(first, second)
            self.assertEqual((first / 'manifest.json').read_bytes(), before)
