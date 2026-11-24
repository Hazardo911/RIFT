"""Bounded WSGI execution with private accounts and an optional public trial."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
from urllib.parse import urlsplit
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
        self.public_trial = os.environ.get('RIFT_PUBLIC_TRIAL','1') == '1'
        self.guest_daily_jobs = self.positive('RIFT_GUEST_DAILY_JOBS',2)
        self.guest_daily_sessions = self.positive('RIFT_GUEST_DAILY_SESSIONS',20)
        self.guest_total_sessions = self.positive('RIFT_GUEST_TOTAL_SESSIONS',200)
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
        try:
            status, body, mime = self.route(env)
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
        start_response(str(status) + ' ' + {200:'OK',202:'Accepted',400:'Bad Request',401:'Unauthorized',404:'Not Found',
                       405:'Method Not Allowed',415:'Unsupported Media Type',429:'Too Many Requests',500:'Internal Server Error',503:'Service Unavailable'}[status], headers)
        return [body]

    def route(self, env):
        method, path = env.get('REQUEST_METHOD', 'GET'), env.get('PATH_INFO', '/')
        def reply(status, body):
            return status, body, 'application/json'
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
                               'guest_daily_jobs':self.guest_daily_jobs, 'cases':public_cases()})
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
        user = self.store.authenticate(auth[7:]) if auth.startswith('Bearer ') else None
        if not user:
            return reply(401, {'error':'Enter a valid RIFT access code.'})
        if path == '/api/me' and method == 'GET':
            return reply(200, {**user, 'daily_jobs':self.guest_daily_jobs if user['guest'] else self.daily_jobs})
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
            if not 1 <= length <= 4096:
                raise ValueError()
            data = json.loads(env['wsgi.input'].read(length))
            if not isinstance(data, dict) or set(data) != {'case_id','request_id'} or data['case_id'] not in CASES:
                raise ValueError()
            if not isinstance(data['request_id'], str) or str(UUID(data['request_id'])) != data['request_id']:
                raise ValueError()
            uid = self.store.enqueue(user['id'], data['case_id'], data['request_id'],
                                     self.guest_daily_jobs if user['guest'] else self.daily_jobs)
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
