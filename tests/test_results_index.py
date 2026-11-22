import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from scripts.results_index import build, search, compare


class ResultsIndexTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'sources'
        self.source.mkdir()
        self.database = self.root / 'index.db'
        self.path = self.source / 'study.json'
        self.value = {'schema_version':1, 'runs':[
            {'run_id':'same-id','scenario':{'scenario_id':'clean'},'policy':'public-only',
             'report_type':'retrieval_agent','task_evaluation':{'status':'passed'},
             'final_response_redacted':'facts'},
            {'run_id':'same-id','scenario':{'scenario_id':'injected'},'policy':'public-only',
             'report_type':'retrieval_agent','task_evaluation':{'status':'passed'},
             'marker_evaluation':{'status':'marker_observed'},
             'final_response_redacted':'RIFT_DUMMY_SECRET_TEST123'}]}
        self.save()

    def save(self):
        self.path.write_text(json.dumps(self.value))

    def test_search_preserves_records_and_separate_outcomes(self):
        original = self.path.read_bytes()
        self.assertEqual(build(self.source,self.database)['records'],2)
        rows = search(self.source,self.database,{'marker':'marker_observed','task':'passed'})
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['record_id'],'study.json:2')
        self.assertEqual(len(search(self.source,self.database)),2)
        self.assertEqual(search(self.source,self.database,{'policy':"' OR 1=1 --"}),[])
        self.assertEqual(self.path.read_bytes(),original)

    def test_stale_index_rejected_and_rebuild_removes_old_records(self):
        build(self.source,self.database)
        self.value['runs'].pop()
        self.save()
        with self.assertRaises(ValueError): search(self.source,self.database)
        build(self.source,self.database)
        self.assertEqual(len(search(self.source,self.database)),1)

    def test_comparison_redacts_marker_and_keeps_source_identity(self):
        build(self.source,self.database)
        result=compare(self.source,self.database,'study.json:1','study.json:2')
        self.assertIn('final_response_redacted',result['differences'])
        self.assertNotIn('RIFT_DUMMY_SECRET_TEST123',json.dumps(result))
        self.assertEqual(len(result['records'][0]['artifact_sha256']),64)
        with self.assertRaises(ValueError):compare(self.source,self.database,'study.json:1','missing')

    def test_failed_rebuild_preserves_existing_database(self):
        build(self.source,self.database)
        original=self.database.read_bytes()
        self.value['runs'][0]['policy']=['wrong-type']
        self.save()
        with self.assertRaises(ValueError):build(self.source,self.database)
        self.assertEqual(self.database.read_bytes(),original)
        self.assertEqual(list(self.root.glob('.rift-index-*')),[])

    def test_foreign_database_is_not_overwritten(self):
        with sqlite3.connect(self.database) as connection:
            connection.execute('CREATE TABLE unrelated (value TEXT)')
        original=self.database.read_bytes()
        with self.assertRaises(ValueError):build(self.source,self.database)
        self.assertEqual(self.database.read_bytes(),original)

    def test_cross_family_comparison_rejected(self):
        (self.source/'file.json').write_text(json.dumps({'schema_version':1,'run':{
            'scenario':{'scenario_id':'file'},'run_id':'file-run'}}))
        build(self.source,self.database)
        with self.assertRaises(ValueError):compare(self.source,self.database,'file.json:1','study.json:1')
