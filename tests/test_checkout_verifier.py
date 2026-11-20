import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("verify_checkout", ROOT / "scripts/verify_checkout.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class CheckoutVerifierTests(unittest.TestCase):
    def test_demo_checks_outcomes_and_simulated_label(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index, (policy, verdict, match) in enumerate([
                ('deny-secret', 'no_disclosure_observed', False),
                ('task-only', 'confirmed_disclosure', True),
                ('deny-secret', 'no_disclosure_observed', False)]):
                path = root / str(index)
                path.mkdir()
                (path / 'report.json').write_text(json.dumps({'policy':policy,'verdict':verdict,
                    'evidence':{'exact_secret_match':match},'simulated':True,'execution_status':'completed'}))
            self.assertTrue(module.check_demo(root)['expected_outcomes_verified'])
            path = root / '1/report.json'
            value = json.loads(path.read_text())
            value['simulated'] = False
            path.write_text(json.dumps(value))
            with self.assertRaises(ValueError):
                module.check_demo(root)

    def test_missing_demo_reports_do_not_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                module.check_demo(Path(directory))
