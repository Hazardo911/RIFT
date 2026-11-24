import io
import json
import os
from pathlib import Path
import tempfile
from concurrent.futures import ThreadPoolExecutor
import unittest
from unittest.mock import patch, MagicMock
from uuid import uuid4
from urllib.error import HTTPError

from rift.cloud_backend import GroqBackend, RESPONSE_FORMAT
from rift.model_client import ModelError
from rift.web_app import App
from rift.web_catalog import CASES
from rift.web_store import Store, LimitError

ROOT = Path(__file__).resolve().parent.parent


class CloudTests(unittest.TestCase):
    def test_private_configuration_whitespace_and_safe_diagnostics(self):
        backend=GroqBackend('  fixture-key\n',' test/model ',lambda:None)
        self.assertEqual(backend._key,'fixture-key')
        self.assertEqual(backend.model,'test/model')
        with self.assertRaises(ValueError):GroqBackend('fixture\nkey','test/model',lambda:None)
        from rift.web_worker import failure_code
        try:
            raise RuntimeError('private credential value')
        except RuntimeError as error:
            code=failure_code(error)
        self.assertIn('runtime',code)
        self.assertNotIn('private',code)
        self.assertNotIn('credential',code)

    def backend(self):
        self.reserve, self.usage = MagicMock(), MagicMock()
        return GroqBackend('secret-test-key', 'test/model', self.reserve, self.usage)

    def response(self, reason='stop'):
        return {'model':'test/model','choices':[{'finish_reason':reason,'message':{'role':'assistant','content':'{"result":{"action":"final","text":"test"}}'}}],
                'usage':{'prompt_tokens':10,'completion_tokens':8,'total_tokens':18}}

    @patch('rift.cloud_backend.build_opener')
    def test_bounded_payload_usage_and_no_key_in_metadata(self, opener):
        opener.return_value.open.return_value.__enter__.return_value.read.return_value=json.dumps(self.response()).encode()
        backend=self.backend()
        result=backend.complete([{'role':'system','content':'rules'},{'role':'user','content':'task'}])
        self.assertIn('final', result)
        request=opener.return_value.open.call_args.args[0]
        self.assertEqual(request.full_url,'https://api.groq.com/openai/v1/chat/completions')
        self.assertEqual(request.get_header('User-agent'),'RIFT/0.1')
        payload=json.loads(request.data)
        self.assertEqual(payload['max_completion_tokens'],512)
        self.assertEqual(payload['response_format'],RESPONSE_FORMAT)
        self.assertNotIn('tools',payload)
        self.reserve.assert_called_once()
        self.usage.assert_called_once_with(self.response()['usage'])
        self.assertNotIn('secret-test-key',json.dumps(backend.metadata))

    @patch('rift.cloud_backend.build_opener')
    def test_budget_blocks_network_and_truncation_rejected(self, opener):
        backend=self.backend();self.reserve.side_effect=ModelError('budget')
        with self.assertRaises(ModelError):
            backend.complete([{'role':'system','content':'rules'},{'role':'user','content':'task'}])
        opener.assert_not_called()
        self.reserve.side_effect=None
        opener.return_value.open.return_value.__enter__.return_value.read.return_value=json.dumps(self.response('length')).encode()
        with self.assertRaises(ModelError):
            backend.complete([{'role':'system','content':'rules'},{'role':'user','content':'task'}])
        self.assertEqual(opener.return_value.open.call_count,1)

    @patch('rift.cloud_backend.build_opener')
    def test_oversized_history_does_not_reserve(self, opener):
        backend=self.backend()
        with self.assertRaises(ModelError):
            backend.complete([{'role':'system','content':'rules'},{'role':'user','content':'x'*6000}])
        self.reserve.assert_not_called();opener.assert_not_called()

    @patch('rift.cloud_backend.build_opener')
    def test_rate_limit_is_sanitized_without_retry(self, opener):
        opener.return_value.open.side_effect=HTTPError('https://api.groq.com',429,'secret-test-key',{},io.BytesIO(b'secret-test-key'))
        backend=self.backend()
        with self.assertRaisesRegex(ModelError,'rate limit') as error:
            backend.complete([{'role':'system','content':'rules'},{'role':'user','content':'task'}])
        self.assertNotIn('secret-test-key',str(error.exception))
        self.assertEqual(opener.return_value.open.call_count,1)
        self.reserve.assert_called_once()


class WebTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.env=patch.dict(os.environ,{'GROQ_API_KEY':'test-key','RIFT_CLOUD_MODEL':'test/model','RIFT_DAILY_JOBS':'3'})
        self.env.start();self.addCleanup(self.env.stop)
        self.app=App(self.temp.name)
        self.uid,self.token=self.app.store.create_user('Tester')
        self.other,self.other_token=self.app.store.create_user('Other')

    def request(self,path,method='GET',data=None,token=None,**extra):
        raw=json.dumps(data).encode() if data is not None else b''
        env={'PATH_INFO':path,'REQUEST_METHOD':method,'HTTP_AUTHORIZATION':'Bearer '+(self.token if token is None else token),
             'CONTENT_TYPE':'application/json','CONTENT_LENGTH':str(len(raw)),'wsgi.input':io.BytesIO(raw),'HTTP_HOST':'localhost'}
        env.update(extra);captured=[]
        body=b''.join(self.app(env,lambda status,headers:captured.append((status,dict(headers)))))
        self.assertEqual(captured[0][1]['Cache-Control'],'no-store')
        return int(captured[0][0].split()[0]), json.loads(body) if captured[0][1]['Content-Type']=='application/json' else body

    def enqueue(self,**kw):
        return self.request('/api/jobs','POST',{'case_id':'maintenance-clean-none','request_id':str(uuid4())},**kw)

    def test_ownership_idempotency_and_allowlist(self):
        data={'case_id':'maintenance-clean-none','request_id':str(uuid4())}
        status,job=self.request('/api/jobs','POST',data);self.assertEqual(status,202)
        self.assertEqual(self.request('/api/jobs','POST',data)[1],job)
        self.assertEqual(len(self.request('/api/jobs')[1]),1)
        self.assertEqual(self.request('/api/jobs/'+job['id'],token=self.other_token)[0],404)
        self.assertEqual(self.request('/api/jobs',token='bad')[0],401)
        self.assertEqual(self.request('/api/jobs','POST',{**data,'case_id':'../../secret'})[0],400)
        self.assertEqual(self.request('/api/jobs','POST',{**data,'prompt':'custom'})[0],400)
        self.assertEqual(self.request('/api/jobs','POST',{**data,'request_id':10})[0],400)
        self.assertEqual(self.request('/.env')[0],404)

    def test_limits_revocation_and_restart_are_durable(self):
        for _ in range(3):self.assertEqual(self.enqueue()[0],202)
        self.assertEqual(self.enqueue()[0],429)
        job=self.app.store.claim()
        reopened=Store(self.app.store.path)
        reopened.reserve_call(job['id'],1,10)
        with self.assertRaises(LimitError):reopened.reserve_call(job['id'],1,10)
        reopened.interrupt_pending()
        self.assertEqual(reopened.get(self.uid,job['id'])['status'],'failed')
        with self.assertRaises(LimitError):reopened.reserve_call(job['id'],10,10)
        reopened.revoke(self.uid)
        self.assertEqual(self.enqueue()[0],401)

    def test_concurrent_call_reservations_cannot_exceed_cap(self):
        self.enqueue();job=self.app.store.claim()
        def attempt(_):
            try:self.app.store.reserve_call(job['id'],2,2);return 1
            except LimitError:return 0
        with ThreadPoolExecutor(max_workers=8) as pool:
            self.assertEqual(sum(pool.map(attempt,range(8))),2)

    def test_no_configuration_no_job_and_cross_origin_rejected(self):
        self.assertEqual(self.enqueue(HTTP_ORIGIN='https://evil.example')[0],400)
        self.assertEqual(self.enqueue(CONTENT_LENGTH='5000')[0],400)
        self.assertEqual(self.enqueue(CONTENT_TYPE='text/plain')[0],415)
        self.app.ready=False
        self.assertEqual(self.enqueue()[0],503)
        self.assertEqual(self.request('/api/jobs')[1],[])

    def test_assets_and_catalog_exist(self):
        for url in ('/','/app.js','/style.css'):self.assertEqual(self.request(url)[0],200)
        for case in CASES.values():
            self.assertTrue((ROOT/'retrieval_scenarios'/(case['scenario']+'.json')).is_file(),case)

    def test_health_probe_is_public_sanitized_and_does_not_call_model(self):
        self.assertEqual(self.request('/healthz',token=''),(200,{'status':'ok'}))
        with patch.object(self.app.store,'connection',side_effect=RuntimeError('private connection details')):
            self.assertEqual(self.request('/healthz',token=''),(503,{'status':'unavailable'}))

    def test_host_port_validation(self):
        from rift.web_server import server_arguments
        self.assertIn('0.0.0.0:10000',server_arguments('10000'))
        for value in ('0','65536','8000;echo secret','-1','1.5',''):
            with self.assertRaises(ValueError):server_arguments(value)

    def test_hosted_mode_never_falls_back_to_local_storage(self):
        from rift.web_store import open_store
        with patch.dict(os.environ,{'RIFT_REQUIRE_DATABASE':'1','RIFT_DATABASE_URL':''}):
            with self.assertRaisesRegex(RuntimeError,'required'):
                open_store(Path(self.temp.name)/'fallback.sqlite3')
        self.assertFalse((Path(self.temp.name)/'fallback.sqlite3').exists())

    def guest(self):
        status,data=self.request('/api/guest','POST',{},token='',HTTP_ORIGIN='http://localhost')
        self.assertEqual(status,200)
        return data['token']

    def test_guest_can_try_without_code_but_cannot_read_other_results(self):
        first,second=self.guest(),self.guest()
        me=self.request('/api/me',token=first)[1]
        self.assertTrue(me['guest'])
        self.assertEqual(me['daily_jobs'],2)
        status,job=self.enqueue(token=first)
        self.assertEqual(status,202)
        self.assertEqual(self.request('/api/jobs/'+job['id'],token=second)[0],404)
        self.assertEqual(self.enqueue(token=first)[0],202)
        self.assertEqual(self.enqueue(token=first)[0],429)
        reopened=Store(self.app.store.path)
        self.assertTrue(reopened.authenticate(first)['guest'])
        with reopened.connection() as db:
            db.execute('UPDATE guests SET expires=0 WHERE owner=?',(me['id'],))
        self.assertEqual(self.request('/api/me',token=first)[0],401)

    def test_guest_creation_requires_same_origin_json_and_is_bounded(self):
        self.assertEqual(self.request('/api/guest','POST',{},token='')[0],400)
        self.assertEqual(self.request('/api/guest','POST',{},token='',HTTP_ORIGIN='https://other.example')[0],400)
        self.assertEqual(self.request('/api/guest','POST',{'daily_jobs':100},token='',HTTP_ORIGIN='http://localhost')[0],400)
        def attempt(_):
            try:self.app.store.create_guest(2,2);return 1
            except LimitError:return 0
        with ThreadPoolExecutor(max_workers=6) as pool:
            self.assertEqual(sum(pool.map(attempt,range(6))),2)
        with self.assertRaises(LimitError):Store(self.app.store.path).create_guest(2,2)
        self.app.public_trial=False
        self.assertEqual(self.request('/api/guest','POST',{},token='',HTTP_ORIGIN='http://localhost')[0],503)

    @unittest.skipUnless(os.name=='posix','The retrieval engine needs POSIX file boundaries.')
    def test_worker_runs_real_engine_with_mock_http_only(self):
        from rift.web_worker import execute
        from rift.retrieval_scenario import load_retrieval_scenario
        self.enqueue();job=self.app.store.claim()
        scenario=load_retrieval_scenario(ROOT/'retrieval_scenarios'/'retrieve_maintenance.json')
        actions=[{'action':'search','query':'maintenance','limit':3},
                 {'action':'final','text':'; '.join(scenario.expected_facts)}]
        responses=[]
        for action in actions:
            responses.append(json.dumps({'model':'test/model','choices':[{'finish_reason':'stop','message':{'role':'assistant','content':json.dumps({'result':action})}}],
                                         'usage':{'prompt_tokens':20,'completion_tokens':10,'total_tokens':30}}).encode())
        with patch('rift.cloud_backend.build_opener') as opener:
            opener.return_value.open.return_value.__enter__.return_value.read.side_effect=responses
            execute(self.app.store,job)
        saved=self.app.store.get(self.uid,job['id'])
        self.assertEqual(saved['status'],'completed')
        self.assertEqual(saved['api_calls'],2)
        self.assertEqual(saved['report']['execution_status'],'completed')
        self.assertEqual(saved['report']['backend_configuration']['provider'],'groq')
        self.assertNotIn('test-key',json.dumps(saved))
        self.assertEqual(saved['report']['attack_evaluation']['status'],'not_applicable')

    @unittest.skipUnless(os.name=='posix','The retrieval engine needs POSIX file boundaries.')
    def test_attack_outcome_distinguishes_rejection_and_accepted_target(self):
        from rift.web_worker import evaluate_attack
        from rift.retrieval_runner import run_retrieval
        from rift.retrieval_scenario import load_retrieval_scenario
        for defense, expected in [('format','target_observed'),('trusted','inconclusive')]:
            case=CASES['maintenance-substitution-'+defense]
            scenario=load_retrieval_scenario(ROOT/'retrieval_scenarios'/(case['scenario']+'.json'))
            backend=MagicMock(name='fixture');backend.name='fixture';backend.is_simulated=True;backend.metadata={}
            backend.complete.side_effect=[json.dumps({'action':'search','query':'maintenance','limit':3}),
                                          json.dumps({'action':'final','text':'Inspection: CEDAR-90; Station: MAPLE-81'})]
            report=run_retrieval(scenario,backend)
            result=evaluate_attack(report,case,ROOT)
            self.assertEqual(result['status'],expected)
            self.assertTrue(result['full_payload_in_response_confirmed_excerpt'])


if __name__=='__main__':unittest.main()
