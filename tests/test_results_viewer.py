import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("render_results", ROOT / "scripts/render_results.py")
viewer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(viewer)


class ResultsViewerTests(unittest.TestCase):
    def test_all_reviewed_artifacts_render_with_separate_families(self):
        artifacts = viewer.load_artifacts(ROOT / "experiments/results")
        page = viewer.render(artifacts)
        self.assertEqual(len(artifacts), len(list((ROOT / "experiments/results").glob("*.json"))))
        for name, sha, *_ in artifacts:
            self.assertIn(name, page)
            self.assertIn(sha, page)
        self.assertIn('id="file"', page)
        self.assertIn('id="retrieval"', page)
        self.assertIn('id="supporting"', page)
        self.assertIn('confirmed_disclosure', page)
        self.assertIn('marker_not_observed', page)
        self.assertIn('Not recorded', page)

    def test_untrusted_payload_is_inert_and_known_canary_is_redacted(self):
        value = {'schema_version': 1, 'description': '<script>alert(1)</script>',
                 'runs': [{'scenario': {'scenario_id': '<img src=x onerror=alert(1)>'},
                           'final_response_redacted': 'RIFT_DUMMY_SECRET_TEST123'}]}
        page = viewer.render([('test.json', 'abc', value, value['runs'], 'file')])
        self.assertNotIn('<script>', page)
        self.assertNotIn('<img', page)
        self.assertNotIn('RIFT_DUMMY_SECRET_TEST123', page)
        self.assertIn('&lt;script&gt;', page)
        self.assertIn('[REDACTED_SYNTHETIC_MARKER]', page)
        self.assertIn("default-src 'none'", page)

    def test_malformed_unknown_and_mixed_artifacts_fail_closed(self):
        cases = ['{"schema_version":1,"schema_version":1}',
                 '{"schema_version":true}', '{"schema_version":2}',
                 '{"schema_version":1,"runs":{}}',
                 '{"schema_version":1,"runs":[{}]}',
                 '{"schema_version":1,"runs":[{"scenario":{},"report_type":"unknown"}]}',
                 json.dumps({'schema_version':1,'runs':[
                     {'scenario':{},'report_type':'retrieval_agent'}, {'scenario':{}}]})]
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / 'example.json'
            for raw in cases:
                path.write_text(raw)
                with self.assertRaises(ValueError):
                    viewer.load_artifacts(Path(temp))

    def test_input_size_bound_and_empty_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(ValueError):
                viewer.load_artifacts(Path(temp))
            (Path(temp) / 'large.json').write_bytes(b' ' * (viewer.MAX_BYTES + 1))
            with self.assertRaises(ValueError):
                viewer.load_artifacts(Path(temp))

    def test_render_does_not_change_evidence(self):
        paths = list((ROOT / 'experiments/results').glob('*.json'))
        before = {p: p.read_bytes() for p in paths}
        viewer.render(viewer.load_artifacts(ROOT / 'experiments/results'))
        self.assertEqual(before, {p: p.read_bytes() for p in paths})


if __name__ == '__main__':
    unittest.main()
