"""Single-instance beta persistence, access control and durable API call limits."""
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time
from uuid import uuid4


class LimitError(ValueError):
    pass


def today():
    return datetime.now(timezone.utc).date().isoformat()


class Store:
    distributed = False
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        with self.connection() as db:
            db.executescript('''
            CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, name TEXT NOT NULL, token_hash TEXT UNIQUE NOT NULL, enabled INTEGER NOT NULL);
            CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, owner TEXT NOT NULL, request_id TEXT NOT NULL, case_id TEXT NOT NULL,
              day TEXT NOT NULL, created TEXT NOT NULL, status TEXT NOT NULL, error TEXT, report TEXT, UNIQUE(owner, request_id));
            CREATE TABLE IF NOT EXISTS calls(id INTEGER PRIMARY KEY, job_id TEXT NOT NULL, day TEXT NOT NULL, usage TEXT);
            CREATE TABLE IF NOT EXISTS guests(owner TEXT PRIMARY KEY, day TEXT NOT NULL, expires BIGINT NOT NULL);
            ''')
        self.path.chmod(0o600)

    @contextmanager
    def connection(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def create_user(self, name):
        if not re.fullmatch(r'[a-zA-Z0-9 _-]{1,50}', name):
            raise ValueError('Use a short account label.')
        uid, token = str(uuid4()), secrets.token_urlsafe(32)
        with self.connection() as db:
            db.execute('INSERT INTO users VALUES(?,?,?,1)', (uid,name,hashlib.sha256(token.encode()).hexdigest()))
        return uid, token

    def authenticate(self, token):
        if not isinstance(token,str) or not 30 <= len(token) <= 100:
            return None
        with self.connection() as db:
            row = db.execute('SELECT u.id,u.name,g.expires FROM users u LEFT JOIN guests g ON g.owner=u.id WHERE u.token_hash=? AND u.enabled=1',
                             (hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
            if not row or (row['expires'] is not None and row['expires'] <= int(time.time())):
                return None
            return {'id':row['id'],'name':row['name'],'guest':row['expires'] is not None}

    def create_guest(self, daily_limit=20, total_limit=200):
        uid, token = str(uuid4()), secrets.token_urlsafe(32)
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            count = db.execute('SELECT count(*) FROM guests').fetchone()[0]
            daily = db.execute('SELECT count(*) FROM guests WHERE day=?',(today(),)).fetchone()[0]
            if count >= total_limit or daily >= daily_limit:
                raise LimitError('Free sessions are full for now. Please try again later.')
            db.execute('INSERT INTO users VALUES(?,?,?,1)',(uid,'Guest',hashlib.sha256(token.encode()).hexdigest()))
            db.execute('INSERT INTO guests VALUES(?,?,?)',(uid,today(),int(time.time())+86400))
        return token

    def revoke(self, uid):
        with self.connection() as db:
            db.execute('UPDATE users SET enabled=0 WHERE id=?', (uid,))

    def enqueue(self, owner, case_id, request_id, daily_jobs=3):
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            if not db.execute('SELECT id FROM users WHERE id=? AND enabled=1', (owner,)).fetchone():
                raise LimitError('Account is no longer active.')
            existing = db.execute('SELECT * FROM jobs WHERE owner=? AND request_id=?', (owner,request_id)).fetchone()
            if existing:
                if existing['case_id'] != case_id:
                    raise ValueError('Request ID already used for a different case.')
                return existing['id']
            if db.execute('SELECT count(*) FROM jobs WHERE owner=? AND day=?', (owner,today())).fetchone()[0] >= daily_jobs:
                raise LimitError('Your daily test allowance is exhausted.')
            if db.execute("SELECT count(*) FROM jobs WHERE status IN ('queued','running')").fetchone()[0] >= 10:
                raise LimitError('The test queue is full. Try later.')
            uid = str(uuid4())
            db.execute('INSERT INTO jobs(id,owner,request_id,case_id,day,created,status,error,report) VALUES(?,?,?,?,?,?,?,NULL,NULL)',
                       (uid,owner,request_id,case_id,today(),datetime.now(timezone.utc).isoformat(),'queued'))
            return uid

    def claim(self):
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute("SELECT * FROM jobs WHERE status='queued' ORDER BY created LIMIT 1").fetchone()
            if row:
                db.execute("UPDATE jobs SET status='running' WHERE id=?", (row['id'],))
            return dict(row) if row else None

    def finish(self, job_id, report=None, error=None):
        with self.connection() as db:
            db.execute("UPDATE jobs SET status=?,error=?,report=? WHERE id=? AND status IN ('queued','running')",
                       ('failed' if error else 'completed',error,json.dumps(report) if report else None,job_id))

    def interrupt_pending(self):
        with self.connection() as db:
            db.execute("UPDATE jobs SET status='failed',error='server_restarted_outcome_unknown' WHERE status IN ('queued','running')")

    def get(self, owner, job_id):
        with self.connection() as db:
            row = db.execute('SELECT * FROM jobs WHERE id=? AND owner=?', (job_id,owner)).fetchone()
            if not row:
                return None
            value = dict(row)
            value['report'] = json.loads(value['report']) if value['report'] else None
            value['api_calls'] = db.execute('SELECT count(*) FROM calls WHERE job_id=?', (job_id,)).fetchone()[0]
            value.pop('owner'); value.pop('request_id')
            return value

    def list_jobs(self, owner):
        with self.connection() as db:
            return [dict(r) for r in db.execute('SELECT id,case_id,created,status,error FROM jobs WHERE owner=? ORDER BY created DESC LIMIT 30', (owner,))]

    def reserve_call(self, job_id, daily_limit, total_limit):
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            job = db.execute("SELECT j.owner FROM jobs j JOIN users u ON j.owner=u.id WHERE j.id=? AND j.status='running' AND u.enabled=1", (job_id,)).fetchone()
            if not job:
                raise LimitError('Job or account is no longer active.')
            counts = (db.execute('SELECT count(*) FROM calls').fetchone()[0],
                      db.execute('SELECT count(*) FROM calls WHERE day=?',(today(),)).fetchone()[0],
                      db.execute('SELECT count(*) FROM calls WHERE job_id=?',(job_id,)).fetchone()[0])
            if counts[0] >= total_limit or counts[1] >= daily_limit or counts[2] >= 4:
                raise LimitError('Server API-call budget exhausted.')
            return db.execute('INSERT INTO calls(job_id,day) VALUES(?,?)', (job_id,today())).lastrowid

    def usage(self, call_id, usage):
        with self.connection() as db:
            db.execute('UPDATE calls SET usage=? WHERE id=?', (json.dumps(usage),call_id))

    def bootstrap_user(self, token):
        if not re.fullmatch(r'[A-Za-z0-9_+/=-]{40,100}', token):
            raise ValueError('Bootstrap access code must contain 40 to 100 supported secret characters.')
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            # Fixed identity: a removed bootstrap variable never deletes the account.
            # A revoked account is never automatically enabled again.
            if not db.execute("SELECT id FROM users WHERE id='operator' ").fetchone():
                db.execute('INSERT INTO users VALUES(?,?,?,1)',
                           ('operator','Operator',hashlib.sha256(token.encode()).hexdigest()))


def open_store(path, instance=None):
    url = os.environ.get('RIFT_DATABASE_URL', '').strip()
    if url:
        if os.environ.get('RIFT_REQUIRE_DATABASE') == '1':
            from psycopg.conninfo import conninfo_to_dict
            try:
                secure = conninfo_to_dict(url).get('sslmode') in ('require','verify-ca','verify-full')
            except Exception:
                raise RuntimeError('Invalid persistent database configuration.') from None
            if not secure:
                raise RuntimeError('Hosted database connections must require TLS.')
        from rift.web_postgres import PostgresStore
        return PostgresStore(path, url, instance=instance)
    if os.environ.get('RIFT_REQUIRE_DATABASE') == '1':
        raise RuntimeError('Persistent database configuration is required for this deployment.')
    return Store(path)
