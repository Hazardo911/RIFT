"""PostgreSQL persistence with transactional budgets and a fenced worker lease.

The small beta serializes mutations using a transaction-scoped advisory lock.
No session locks or persistent connections are needed, including with a pooler.
"""
from contextlib import contextmanager
import json
from pathlib import Path
from uuid import uuid4

from rift.web_store import Store, LimitError, today

LOCK_ID = 8247691


class Row(dict):
    def __getitem__(self, key):
        return list(self.values())[key] if isinstance(key, int) else super().__getitem__(key)


class Cursor:
    def __init__(self, cursor, lastrowid=None):
        self.cursor, self.lastrowid = cursor, lastrowid

    def fetchone(self):
        row = self.cursor.fetchone()
        return Row(row) if row is not None else None

    def __iter__(self):
        return (Row(row) for row in self.cursor)


class Connection:
    def __init__(self, raw):
        self.raw = raw

    def execute(self, sql, params=()):
        if sql == 'BEGIN IMMEDIATE':
            return Cursor(self.raw.execute('SELECT pg_advisory_xact_lock(%s)', (LOCK_ID,)))
        sql = sql.replace('?', '%s')
        if sql.startswith('INSERT INTO calls('):
            cursor = self.raw.execute(sql + ' RETURNING id', params)
            return Cursor(cursor, cursor.fetchone()['id'])
        return Cursor(self.raw.execute(sql, params))


class PostgresStore(Store):
    distributed = True

    def __init__(self, path, url, instance=None):
        self.path = Path(path)  # Local coordination only, never used for persistent records.
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        self._url = url
        self.instance = instance or str(uuid4())
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            for sql in (
                'CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY,name TEXT NOT NULL,token_hash TEXT UNIQUE NOT NULL,enabled INTEGER NOT NULL)',
                'CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,owner TEXT NOT NULL,request_id TEXT NOT NULL,case_id TEXT NOT NULL,day TEXT NOT NULL,created TEXT NOT NULL,status TEXT NOT NULL,error TEXT,report TEXT,worker TEXT,custom_payload TEXT,custom_digest TEXT,UNIQUE(owner,request_id))',
                'ALTER TABLE jobs ADD COLUMN IF NOT EXISTS custom_payload TEXT',
                'ALTER TABLE jobs ADD COLUMN IF NOT EXISTS custom_digest TEXT',
                'CREATE TABLE IF NOT EXISTS calls(id BIGSERIAL PRIMARY KEY,job_id TEXT NOT NULL,day TEXT NOT NULL,usage TEXT)',
                'CREATE TABLE IF NOT EXISTS guests(owner TEXT PRIMARY KEY,day TEXT NOT NULL,expires BIGINT NOT NULL)',
                'CREATE TABLE IF NOT EXISTS github_accounts(owner TEXT PRIMARY KEY,github_id TEXT UNIQUE NOT NULL,login TEXT NOT NULL)',
                'CREATE TABLE IF NOT EXISTS auth_sessions(token_hash TEXT PRIMARY KEY,owner TEXT NOT NULL,expires BIGINT NOT NULL)',
                'CREATE TABLE IF NOT EXISTS worker_lease(id INTEGER PRIMARY KEY,owner TEXT NOT NULL,expires TIMESTAMPTZ NOT NULL)',
                "INSERT INTO worker_lease VALUES(1,'',clock_timestamp()) ON CONFLICT(id) DO NOTHING",
                'CREATE INDEX IF NOT EXISTS jobs_owner_day ON jobs(owner,day)',
                'CREATE INDEX IF NOT EXISTS calls_day ON calls(day)',
                'CREATE INDEX IF NOT EXISTS calls_job ON calls(job_id)',
            ):
                db.execute(sql)

    @contextmanager
    def connection(self):
        import psycopg
        from psycopg.rows import dict_row
        try:
            with psycopg.connect(self._url, connect_timeout=10, client_encoding='utf8', row_factory=dict_row) as raw:
                raw.execute("SET LOCAL statement_timeout = '15s'")
                yield Connection(raw)
        except psycopg.Error:
            raise RuntimeError('Persistent database operation failed; details withheld.') from None

    def interrupt_pending(self):
        # Only a lease takeover may interrupt another instance's running job.
        pass

    def claim(self):
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            lease = db.execute('SELECT owner,expires > clock_timestamp() AS active FROM worker_lease WHERE id=1').fetchone()
            if lease['active'] and lease['owner'] != self.instance:
                return None
            if not lease['active']:
                db.execute("UPDATE jobs SET status='failed',error='worker_interrupted_outcome_unknown',custom_payload=NULL WHERE status='running'")
            # Longer than the 210-second subprocess deadline. Idle polling renews it.
            db.execute("UPDATE worker_lease SET owner=?,expires=clock_timestamp() + INTERVAL '240 seconds' WHERE id=1", (self.instance,))
            row = db.execute("SELECT * FROM jobs WHERE status='queued' ORDER BY created LIMIT 1").fetchone()
            if row:
                db.execute("UPDATE jobs SET status='running',worker=? WHERE id=?", (self.instance,row['id']))
            return dict(row) if row else None

    def reserve_call(self, job_id, daily_limit, total_limit):
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            active = db.execute("""SELECT j.id FROM jobs j JOIN users u ON j.owner=u.id
                JOIN worker_lease w ON w.id=1 WHERE j.id=? AND j.status='running'
                AND u.enabled=1 AND j.worker=? AND w.owner=? AND w.expires>clock_timestamp()""",
                (job_id,self.instance,self.instance)).fetchone()
            if not active:
                raise LimitError('Job, account or worker lease is no longer active.')
            counts = (db.execute('SELECT count(*) FROM calls').fetchone()[0],
                      db.execute('SELECT count(*) FROM calls WHERE day=?',(today(),)).fetchone()[0],
                      db.execute('SELECT count(*) FROM calls WHERE job_id=?',(job_id,)).fetchone()[0])
            if counts[0] >= total_limit or counts[1] >= daily_limit or counts[2] >= 4:
                raise LimitError('Server API-call budget exhausted.')
            return db.execute('INSERT INTO calls(job_id,day) VALUES(?,?)',(job_id,today())).lastrowid

    def finish(self, job_id, report=None, error=None):
        with self.connection() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute("""UPDATE jobs SET status=?,error=?,report=?,custom_payload=NULL WHERE id=? AND status='running'
                AND worker=? AND EXISTS(SELECT 1 FROM worker_lease WHERE id=1 AND owner=? AND expires>clock_timestamp())""",
                ('failed' if error else 'completed',error,json.dumps(report) if report else None,job_id,self.instance,self.instance))

    def get(self, owner, job_id):
        result = super().get(owner, job_id)
        if result:
            result.pop('worker', None)
        return result
