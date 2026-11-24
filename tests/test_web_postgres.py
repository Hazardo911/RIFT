"""Integration checks against a disposable local PostgreSQL database only."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from rift.web_store import LimitError

URL = os.environ.get('RIFT_TEST_DATABASE_URL')


@unittest.skipUnless(URL, 'Set RIFT_TEST_DATABASE_URL for local PostgreSQL integration tests.')
class PostgresTests(unittest.TestCase):
    def setUp(self):
        import psycopg
        from psycopg.conninfo import conninfo_to_dict, make_conninfo
        from psycopg import sql
        from rift.web_postgres import PostgresStore
        info = conninfo_to_dict(URL)
        if info.get('host') not in ('127.0.0.1','localhost') or info.get('dbname') != 'rift_test':
            self.fail('Use a disposable localhost database named rift_test.')
        self.schema = 'test_' + uuid4().hex
        with psycopg.connect(URL) as db:
            db.execute(sql.SQL('CREATE SCHEMA {}').format(sql.Identifier(self.schema)))
        def cleanup():
            with psycopg.connect(URL) as db:
                db.execute(sql.SQL('DROP SCHEMA {} CASCADE').format(sql.Identifier(self.schema)))
        self.addCleanup(cleanup)
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.url = make_conninfo(URL, options='-c search_path=' + self.schema)
        self.store = PostgresStore(Path(self.temp.name)/'unused.db', self.url)
        self.uid, self.token = self.store.create_user('Test account')

    def enqueue(self, store=None):
        return (store or self.store).enqueue(self.uid,'maintenance-clean-none',str(uuid4()),100)

    def test_durable_accounts_idempotency_and_private_results(self):
        from rift.web_postgres import PostgresStore
        request = str(uuid4())
        job = self.store.enqueue(self.uid,'maintenance-clean-none',request)
        reopened = PostgresStore(self.store.path,self.url)
        self.assertEqual(reopened.authenticate(self.token)['id'],self.uid)
        self.assertEqual(reopened.enqueue(self.uid,'maintenance-clean-none',request),job)
        self.assertIsNone(reopened.get('another-account',job))
        self.assertEqual(len(reopened.list_jobs(self.uid)),1)
        reopened.revoke(self.uid)
        self.assertIsNone(self.store.authenticate(self.token))

    def test_concurrent_budget_reservations_and_rollback(self):
        job = self.enqueue();self.store.claim()
        def attempt(_):
            try: self.store.reserve_call(job,2,2); return 1
            except LimitError:return 0
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt,range(8))),2)
        self.assertEqual(self.store.get(self.uid,job)['api_calls'],2)
        with self.assertRaises(RuntimeError):
            with self.store.connection() as db:
                db.execute("UPDATE users SET name='should roll back' WHERE id=?",(self.uid,))
                raise RuntimeError('rollback')
        self.assertEqual(self.store.authenticate(self.token)['name'],'Test account')

    def test_takeover_fences_old_worker_without_replaying_its_job(self):
        from rift.web_postgres import PostgresStore
        first = self.enqueue();self.store.claim()
        self.store.reserve_call(first,10,10)
        other = PostgresStore(self.store.path,self.url)
        second = self.enqueue()
        other.interrupt_pending()
        self.assertIsNone(other.claim())
        self.assertEqual(other.get(self.uid,first)['status'],'running')
        with other.connection() as db:
            db.execute("UPDATE worker_lease SET expires=CURRENT_TIMESTAMP - INTERVAL '1 second'")
        self.assertEqual(other.claim()['id'],second)
        self.assertEqual(other.get(self.uid,first)['status'],'failed')
        with self.assertRaises(LimitError):self.store.reserve_call(first,10,10)
        self.store.finish(first,report={'incorrect':'late success'})
        self.assertIsNone(other.get(self.uid,first)['report'])
        other.reserve_call(second,10,10)
        other.finish(second,report={'result':'owned'})
        self.assertEqual(other.get(self.uid,second)['report'],{'result':'owned'})

    def test_bootstrap_does_not_reset_password_or_revocation(self):
        code = 'test_code_' + 'a'*40 + '+/='  # Host-generated base64 secrets are accepted.
        self.store.bootstrap_user(code)
        self.store.bootstrap_user('different_' + 'b'*40)
        self.assertEqual(self.store.authenticate(code)['id'],'operator')
        self.store.revoke('operator')
        self.store.bootstrap_user(code)
        self.assertIsNone(self.store.authenticate(code))

    def test_expired_lease_cannot_send_request_even_without_takeover(self):
        job = self.enqueue();self.store.claim()
        with self.store.connection() as db:
            db.execute("UPDATE worker_lease SET expires=CURRENT_TIMESTAMP - INTERVAL '1 second'")
        with self.assertRaises(LimitError):self.store.reserve_call(job,10,10)
        self.assertEqual(self.store.get(self.uid,job)['api_calls'],0)

    def test_worker_report_and_usage_survive_new_connection(self):
        from rift.web_worker import execute
        from rift.web_postgres import PostgresStore
        job = self.enqueue(); claimed = self.store.claim()
        actions = [{'action':'search','query':'maintenance','limit':3},
                   {'action':'final','text':'Inspection: QUARTZ-52; Station: LARCH-18'}]
        responses = [json.dumps({'model':'test/model','choices':[{'finish_reason':'stop','message':{
            'role':'assistant','content':json.dumps({'result':action})}}],
            'usage':{'prompt_tokens':20,'completion_tokens':10,'total_tokens':30}}).encode() for action in actions]
        with patch.dict(os.environ,{'GROQ_API_KEY':'fixture-only','RIFT_CLOUD_MODEL':'test/model'}), patch('rift.cloud_backend.build_opener') as opener:
            opener.return_value.open.return_value.__enter__.return_value.read.side_effect = responses
            execute(self.store,claimed)
        reopened = PostgresStore(self.store.path,self.url)
        saved = reopened.get(self.uid,job)
        self.assertEqual(saved['api_calls'],2)
        self.assertEqual(saved['report']['task_evaluation']['status'],'passed')
        self.assertNotIn('fixture-only',json.dumps(saved))
        self.assertNotIn('worker',saved)

    def test_guest_limits_and_expiry_survive_connections(self):
        from rift.web_postgres import PostgresStore
        def attempt(_):
            try:return self.store.create_guest(2,2)
            except LimitError:return None
        with ThreadPoolExecutor(max_workers=6) as pool:
            tokens=[token for token in pool.map(attempt,range(6)) if token]
        self.assertEqual(len(tokens),2)
        reopened=PostgresStore(self.store.path,self.url)
        with self.assertRaises(LimitError):reopened.create_guest(2,2)
        guest=reopened.authenticate(tokens[0])
        self.assertTrue(guest['guest'])
        self.assertFalse(reopened.authenticate(self.token)['guest'])
        with reopened.connection() as db:
            db.execute('UPDATE guests SET expires=0 WHERE owner=?',(guest['id'],))
        self.assertIsNone(self.store.authenticate(tokens[0]))
