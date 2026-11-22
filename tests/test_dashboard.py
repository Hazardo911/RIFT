import base64
import hashlib
import json
from pathlib import Path
import re
import tempfile
import unittest

from scripts.results_index import build
from scripts.render_dashboard import render


class DashboardTests(unittest.TestCase):
    def test_hostile_data_remains_inert_and_script_hash_matches(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source';source.mkdir();database=root/'index.db'
            hostile='</script><img src=x onerror=alert(1)> SCRIPT_PLACEHOLDER'
            (source/'study.json').write_text(json.dumps({'schema_version':1,'runs':[
                {'scenario':{'scenario_id':'test'},'final_response_redacted':hostile}]}))
            build(source,database)
            page=render(source,database)
            self.assertNotIn('<img src=x',page)
            data=re.search(r'type="application/json">(.*?)</script>',page,re.S).group(1)
            self.assertEqual(json.loads(data)[0]['record']['final_response_redacted'],hostile)
            script=re.search(r'</script><script>(.*?)</script>',page,re.S).group(1)
            sha=base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
            self.assertIn("script-src 'sha256-"+sha+"'",page)
            self.assertNotIn('innerHTML',script)

    def test_export_rejects_stale_index(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);source=root/'source';source.mkdir();database=root/'index.db'
            path=source/'study.json';path.write_text('{"schema_version":1}')
            build(source,database)
            path.write_text('{"schema_version":1,"description":"changed"}')
            with self.assertRaises(ValueError):render(source,database)

    def test_real_records_export_without_changing_source(self):
        root=Path(__file__).resolve().parent.parent
        source=root/'experiments/results'
        before={p:p.read_bytes() for p in source.glob('*.json')}
        with tempfile.TemporaryDirectory() as directory:
            database=Path(directory)/'index.db';result=build(source,database)
            page=render(source,database)
            data=json.loads(re.search(r'type="application/json">(.*?)</script>',page,re.S).group(1))
            self.assertEqual(len(data),result['records'])
            self.assertTrue(any(r['marker']=='marker_observed' and r['task']=='passed' for r in data))
        self.assertEqual(before,{p:p.read_bytes() for p in before})
