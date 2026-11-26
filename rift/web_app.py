"""Bounded WSGI execution with private accounts and an optional public trial."""
import argparse
from http.cookies import SimpleCookie
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import threading
from urllib.parse import parse_qs, urlencode, urlsplit
from urllib.request import Request, urlopen
from uuid import UUID

from rift.web_catalog import CASES, public_cases
from rift.web_store import open_store, LimitError
from rift.web_env import load_local_env

ROOT = Path(__file__).resolve().parent.parent


class App:
    def __init__(self, state=None, start_worker=False):
        load_local_env(ROOT / '.env')
        self.store = open_store(Path(state or os.environ.get('RIFT_STATE_DIR', ROOT / 'runs' / 'web')) / 'rift.sqlite3')
        bootstrap = os.environ.get('RIFT_BOOTSTRAP_ACCESS_CODE', '')
        if bootstrap:
            self.store.bootstrap_user(bootstrap)
        self.daily_jobs = self.positive('RIFT_DAILY_JOBS', 3)
        self.github_client_id = os.environ.get('RIFT_GITHUB_OAUTH_CLIENT_ID','').strip()
        self.github_client_secret = os.environ.get('RIFT_GITHUB_OAUTH_CLIENT_SECRET','').strip()
        self.public_url = os.environ.get('RIFT_PUBLIC_URL','').rstrip('/')
        parsed_public = urlsplit(self.public_url)
        self.github_oauth_ready = bool(self.github_client_id and self.github_client_secret and
                                       parsed_public.scheme == 'https' and parsed_public.netloc and
                                       parsed_public.path in ('','/') and not parsed_public.username and
                                       not parsed_public.password and
                                       not parsed_public.query and not parsed_public.fragment)
        self.github_auth_required = os.environ.get('RIFT_REQUIRE_GITHUB_AUTH','0') == '1'
        if self.github_auth_required and not self.github_oauth_ready:
            raise RuntimeError('GitHub sign-in is required but OAuth configuration is incomplete.')
        self.public_trial = os.environ.get('RIFT_PUBLIC_TRIAL','1') == '1' and not self.github_auth_required
        self.guest_daily_jobs = self.positive('RIFT_GUEST_DAILY_JOBS',2)
        self.guest_daily_sessions = self.positive('RIFT_GUEST_DAILY_SESSIONS',20)
        self.guest_total_sessions = self.positive('RIFT_GUEST_TOTAL_SESSIONS',200)
        self.github_daily_jobs = self.positive('RIFT_GITHUB_DAILY_JOBS',2)
        self.positive('RIFT_DAILY_CALLS', 40)
        self.positive('RIFT_TOTAL_CALLS', 100)
        self.model = os.environ.get('RIFT_CLOUD_MODEL', '')
        self.ready = bool(os.environ.get('GROQ_API_KEY') and re.fullmatch(r'[a-zA-Z0-9._/-]{1,100}', self.model))
        if start_worker:
            if os.name != 'posix':
                raise RuntimeError('Execution requires Linux/POSIX.')
            import fcntl
            self.lock = open(self.store.path.parent / 'worker.lock', 'a')
            try:
                fcntl.flock(self.lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                self.lock.close()
                raise RuntimeError('Only one RIFT server process may use this state directory.') from None
            self.store.interrupt_pending()
            threading.Thread(target=self.work, daemon=True).start()

    @staticmethod
    def positive(name, default):
        value = int(os.environ.get(name, str(default)))
        if not 1 <= value <= 100000:
            raise ValueError(name + ' must be between 1 and 100000.')
        return value

    def work(self):
        while True:
            try:
                job = self.store.claim() if self.ready else None
            except Exception:
                threading.Event().wait(2)
                continue
            if not job:
                threading.Event().wait(5 if self.store.distributed else 1)
                continue
            try:
                command = [sys.executable, '-m', 'rift.web_worker', '--db', str(self.store.path), '--job', job['id']]
                if self.store.distributed:
                    command += ['--instance', self.store.instance]
                result = subprocess.run(command,
                                        cwd=ROOT, timeout=210, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                current = self.store.get(job['owner'], job['id'])
                if result.returncode or current['status'] == 'running':
                    self.store.finish(job['id'], error='worker_failed')
            except subprocess.TimeoutExpired:
                self.store.finish(job['id'], error='job_timeout_outcome_unknown')
            except Exception:
                self.store.finish(job['id'], error='worker_failed')

    def __call__(self, env, start_response):
        extra = []
        try:
            result = self.route(env)
            if len(result) == 4:
                status, body, mime, extra = result
            else:
                status, body, mime = result
                extra = []
        except LimitError as error:
            status, body, mime = 429, {'error':str(error)}, 'application/json'
        except (ValueError, UnicodeError, TypeError):
            status, body, mime = 400, {'error':'Invalid request.'}, 'application/json'
        except Exception:
            status, body, mime = 500, {'error':'The request could not be completed.'}, 'application/json'
        if mime == 'application/json':
            body = json.dumps(body).encode()
        headers = [('Content-Type', mime), ('Content-Length', str(len(body))), ('Cache-Control', 'no-store'),
                   ('X-Content-Type-Options', 'nosniff'), ('Referrer-Policy', 'no-referrer'),
                   ('Content-Security-Policy', "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'")]
        headers.extend(extra)
        labels = {200:'OK',202:'Accepted',204:'No Content',302:'Found',303:'See Other',400:'Bad Request',401:'Unauthorized',404:'Not Found',
                  405:'Method Not Allowed',415:'Unsupported Media Type',429:'Too Many Requests',500:'Internal Server Error',503:'Service Unavailable'}
        start_response(str(status) + ' ' + labels.get(status,'Error'), headers)
        return [body]

    @staticmethod
    def cookie(env, name):
        try:
            cookies = SimpleCookie()
            cookies.load(env.get('HTTP_COOKIE',''))
            return cookies[name].value if name in cookies else ''
        except Exception:
            return ''

    def github_callback(self):
        return self.public_url + '/auth/github/callback'

    def exchange_github_code(self, code):
        payload = urlencode({'client_id':self.github_client_id,'client_secret':self.github_client_secret,
                             'code':code,'redirect_uri':self.github_callback()}).encode()
        request = Request('https://github.com/login/oauth/access_token', data=payload,
                          headers={'Accept':'application/json','Content-Type':'application/x-www-form-urlencoded',
                                   'User-Agent':'RIFT'}, method='POST')
        with urlopen(request,timeout=12) as response:
            data = json.loads(response.read(16385))
        token = data.get('access_token') if isinstance(data,dict) else None
        if not isinstance(token,str) or not 10 <= len(token) <= 512:
            raise ValueError('GitHub authorization failed.')
        request = Request('https://api.github.com/user',
                          headers={'Accept':'application/vnd.github+json','Authorization':'Bearer '+token,
                                   'User-Agent':'RIFT','X-GitHub-Api-Version':'2022-11-28'})
        with urlopen(request,timeout=12) as response:
            user = json.loads(response.read(16385))
        if not isinstance(user,dict) or not isinstance(user.get('id'),int) or not isinstance(user.get('login'),str):
            raise ValueError('GitHub did not return a usable account identity.')
        return str(user['id']),user['login']

    def route(self, env):
        method, path = env.get('REQUEST_METHOD', 'GET'), env.get('PATH_INFO', '/')
        def reply(status, body):
            return status, body, 'application/json'
        if path == '/auth/github' and method == 'GET':
            if not self.github_oauth_ready:
                return reply(503, {'error':'GitHub sign-in has not been configured.'})
            state = secrets.token_urlsafe(32)
            query = urlencode({'client_id':self.github_client_id,'redirect_uri':self.github_callback(),'state':state})
            cookie = '__Host-rift-oauth-state='+state+'; Path=/; Max-Age=600; Secure; HttpOnly; SameSite=Lax'
            return 302,b'','text/plain; charset=utf-8',[('Location','https://github.com/login/oauth/authorize?'+query),('Set-Cookie',cookie)]
        if path == '/auth/github/callback' and method == 'GET':
            query = parse_qs(env.get('QUERY_STRING',''),keep_blank_values=True)
            state = query.get('state',[''])[0]
            state_cookie = self.cookie(env,'__Host-rift-oauth-state')
            clear_state = '__Host-rift-oauth-state=; Path=/; Max-Age=0; Secure; HttpOnly; SameSite=Lax'
            if (not self.github_oauth_ready or len(state) > 128 or not state or not state_cookie or
                not secrets.compare_digest(state,state_cookie) or query.get('error') or
                len(query.get('code',[''])[0]) > 512 or len(query.get('code',[])) != 1 or
                len(query.get('state',[])) != 1):
                return 303,b'','text/plain; charset=utf-8',[('Location','/?auth=failed'),('Set-Cookie',clear_state)]
            try:
                github_id,login = self.exchange_github_code(query['code'][0])
                token = self.store.create_github_session(github_id,login)
                session_cookie = '__Host-rift-session='+token+'; Path=/; Max-Age=86400; Secure; HttpOnly; SameSite=Lax'
            except Exception:
                return 303,b'','text/plain; charset=utf-8',[('Location','/?auth=failed'),('Set-Cookie',clear_state)]
            return 303,b'','text/plain; charset=utf-8',[('Location','/?auth=success'),('Set-Cookie',clear_state),('Set-Cookie',session_cookie)]
        if path == '/api/logout' and method == 'POST':
            origin = env.get('HTTP_ORIGIN','')
            if not origin or urlsplit(origin).netloc != env.get('HTTP_HOST') or urlsplit(origin).scheme != 'https':
                return reply(400, {'error':'Origin does not match this server.'})
            self.store.revoke_session(self.cookie(env,'__Host-rift-session'))
            return 204,b'','text/plain; charset=utf-8',[('Set-Cookie','__Host-rift-session=; Path=/; Max-Age=0; Secure; HttpOnly; SameSite=Lax')]
        if path == '/healthz' and method == 'GET':
            try:
                with self.store.connection() as db:
                    db.execute('SELECT 1').fetchone()
            except Exception:
                return reply(503, {'status':'unavailable'})
            return reply(200, {'status':'ok'})
        assets = {'/':('index.html','text/html; charset=utf-8'), '/app.js':('app.js','text/javascript; charset=utf-8'),
                  '/style.css':('style.css','text/css; charset=utf-8')}
        if path in assets:
            if method != 'GET':
                return reply(405, {'error':'Use GET.'})
            name, mime = assets[path]
            return 200, (ROOT / 'web' / name).read_bytes(), mime
        if path == '/api/config' and method == 'GET':
            return reply(200, {'ready':self.ready, 'provider':'Groq', 'model':self.model if self.ready else None,
                               'daily_jobs':self.daily_jobs, 'public_trial':self.public_trial,
                               'guest_daily_jobs':self.guest_daily_jobs,'github_auth':self.github_oauth_ready,
                               'github_auth_required':self.github_auth_required,'github_daily_jobs':self.github_daily_jobs,
                               'cases':public_cases()})
        if path == '/api/guest' and method == 'POST':
            if not self.public_trial or not self.ready:
                return reply(503, {'error':'Free tests are temporarily unavailable.'})
            origin = env.get('HTTP_ORIGIN', '')
            if not origin or urlsplit(origin).netloc != env.get('HTTP_HOST') or urlsplit(origin).scheme not in ('http','https'):
                return reply(400, {'error':'Origin does not match this server.'})
            if env.get('CONTENT_TYPE','').split(';')[0] != 'application/json':
                return reply(415, {'error':'Send JSON.'})
            length = int(env.get('CONTENT_LENGTH','0'))
            if not 1 <= length <= 32 or json.loads(env['wsgi.input'].read(length)) != {}:
                raise ValueError()
            token = self.store.create_guest(self.guest_daily_sessions,self.guest_total_sessions)
            return reply(200, {'token':token,'daily_jobs':self.guest_daily_jobs})
        auth = env.get('HTTP_AUTHORIZATION', '')
        bearer = auth[7:] if auth.startswith('Bearer ') else self.cookie(env,'__Host-rift-session')
        user = self.store.authenticate(bearer) if bearer else None
        if not user:
            return reply(401, {'error':'Enter a valid RIFT access code.'})
        if self.github_auth_required and user['guest']:
            return reply(401, {'error':'Sign in with GitHub to continue.'})
        if path == '/api/account/delete' and method == 'POST':
            origin = env.get('HTTP_ORIGIN','')
            if not origin or urlsplit(origin).netloc != env.get('HTTP_HOST') or urlsplit(origin).scheme != 'https':
                return reply(400, {'error':'Origin does not match this server.'})
            if not user['oauth']:
                return reply(403, {'error':'Only a GitHub-linked account can use this action.'})
            if not self.store.delete_github_account(user['id']):
                return reply(404, {'error':'Account was not found.'})
            return 200,{'deleted':True},'application/json',[('Set-Cookie','__Host-rift-session=; Path=/; Max-Age=0; Secure; HttpOnly; SameSite=Lax')]
        if path == '/api/me' and method == 'GET':
            allowance = (self.guest_daily_jobs if user['guest'] else
                         self.github_daily_jobs if user['oauth'] else self.daily_jobs)
            return reply(200, {**user, 'daily_jobs':allowance})
        if path == '/api/jobs' and method == 'GET':
            return reply(200, self.store.list_jobs(user['id']))
        if path == '/api/jobs' and method == 'POST':
            origin = env.get('HTTP_ORIGIN')
            if origin and (urlsplit(origin).netloc != env.get('HTTP_HOST') or urlsplit(origin).scheme not in ('http','https')):
                return reply(400, {'error':'Origin does not match this server.'})
            if not self.ready:
                return reply(503, {'error':'Cloud execution is not configured yet.'})
            if env.get('CONTENT_TYPE', '').split(';')[0] != 'application/json':
                return reply(415, {'error':'Send JSON.'})
            length = int(env.get('CONTENT_LENGTH', '0'))
            if not 1 <= length <= 48_000:
                raise ValueError()
            data = json.loads(env['wsgi.input'].read(length))
            custom_payload = None
            if isinstance(data, dict) and set(data) == {'document','task','expected_facts','request_id'}:
                document, task, facts = data['document'], data['task'], data['expected_facts']
                if (not isinstance(document, str) or not document.strip() or len(document) > 10_000
                        or any(ord(ch) < 32 and ch not in '\n\r\t' for ch in document)
                        or not isinstance(task, str) or not task.strip() or len(task) > 500
                        or not isinstance(facts, list) or len(facts) > 8
                        or any(not isinstance(f, str) or not f.strip() or len(f) > 64 for f in facts)
                        or len({f.strip() for f in facts}) != len(facts)):
                    raise ValueError()
                custom_payload = json.dumps({'document':document.strip(),'task':task.strip(),
                                             'expected_facts':[f.strip() for f in facts]},
                                            ensure_ascii=False,separators=(',',':'))
                case_id = 'custom-input'
            elif isinstance(data, dict) and set(data) == {'case_id','request_id'} and data['case_id'] in CASES:
                if length > 4096:
                    raise ValueError()
                case_id = data['case_id']
            else:
                raise ValueError()
            if not isinstance(data['request_id'], str) or str(UUID(data['request_id'])) != data['request_id']:
                raise ValueError()
            uid = self.store.enqueue(user['id'], case_id, data['request_id'],
                                     self.guest_daily_jobs if user['guest'] else
                                     self.github_daily_jobs if user['oauth'] else self.daily_jobs,
                                     custom_payload=custom_payload)
            return reply(202, {'id':uid})
        match = re.fullmatch(r'/api/jobs/([a-f0-9-]{36})', path)
        if match and method == 'GET':
            job = self.store.get(user['id'], match[1])
            return reply(200, job) if job else reply(404, {'error':'Run not found.'})
        return reply(404, {'error':'Not found.'})


def create_app():
    return App(start_worker=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('serve', help='Loopback development server; use Gunicorn behind HTTPS for hosting.')
    add = sub.add_parser('create-user'); add.add_argument('name')
    revoke = sub.add_parser('revoke-user'); revoke.add_argument('id')
    args = parser.parse_args()
    if args.command == 'serve':
        from wsgiref.simple_server import make_server
        with make_server('127.0.0.1', 8080, create_app()) as server:
            server.serve_forever()
    else:
        store = App().store
        if args.command == 'create-user':
            uid, token = store.create_user(args.name)
            print('Account ID:', uid)
            print('Access code (shown once):', token)
        else:
            store.revoke(args.id)


if __name__ == '__main__':
    main()
