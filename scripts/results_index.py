"""Rebuildable SQLite index of reviewed evidence, with read-only search and comparison."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import sys
import tempfile

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.render_results import load_artifacts

APP_ID = 0x52494654
VERSION = 1
FILTERS = ('family', 'scenario', 'policy', 'task', 'verdict', 'marker')


def fingerprint(artifacts):
    return hashlib.sha256(json.dumps([(a[0], a[1]) for a in artifacts]).encode()).hexdigest()


def connect_readonly(path):
    connection = sqlite3.connect(path.resolve().as_uri() + '?mode=ro', uri=True)
    if (connection.execute('PRAGMA application_id').fetchone()[0] != APP_ID
            or connection.execute('PRAGMA user_version').fetchone()[0] != VERSION):
        connection.close()
        raise ValueError('Not a supported RIFT index.')
    connection.row_factory = sqlite3.Row
    return connection


def build(source, output):
    artifacts = load_artifacts(source)
    if output.suffix != '.db' or output.is_symlink():
        raise ValueError('Index output must be a regular .db path.')
    if output.exists():
        existing = connect_readonly(output)
        existing.close()
    output.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(prefix='.rift-index-', suffix='.db', dir=output.parent)
    os.close(descriptor)
    connection = None
    try:
        connection = sqlite3.connect(temporary)
        connection.execute(f'PRAGMA application_id={APP_ID}')
        connection.execute(f'PRAGMA user_version={VERSION}')
        connection.executescript("""
            CREATE TABLE metadata (source_fingerprint TEXT NOT NULL);
            CREATE TABLE artifacts (name TEXT PRIMARY KEY, sha256 TEXT NOT NULL, family TEXT NOT NULL);
            CREATE TABLE records (
                record_id TEXT PRIMARY KEY, artifact TEXT NOT NULL, run_id TEXT,
                family TEXT NOT NULL, scenario TEXT, policy TEXT, task TEXT,
                verdict TEXT, marker TEXT, record_json TEXT NOT NULL);
            CREATE INDEX outcomes ON records(family, task, verdict, marker);
        """)
        connection.execute('INSERT INTO metadata VALUES (?)', (fingerprint(artifacts),))
        count = 0
        for name, sha, value, runs, family in artifacts:
            connection.execute('INSERT INTO artifacts VALUES (?,?,?)', (name, sha, family))
            for number, run in enumerate(runs, 1):
                # Additional known synthetic-marker redaction; not a general secret scanner.
                encoded = re.sub(r'RIFT_DUMMY_SECRET_[A-Z0-9_]+', '[REDACTED_SYNTHETIC_MARKER]', json.dumps(run))
                run = json.loads(encoded)
                values = (f'{name}:{number}', name, run.get('run_id'), family,
                          run['scenario'].get('scenario_id'), run.get('policy'),
                          run.get('task_evaluation', {}).get('status'), run.get('verdict'),
                          run.get('marker_evaluation', {}).get('status'), encoded)
                if any(v is not None and not isinstance(v, str) for v in values):
                    raise ValueError('Unexpected index field type.')
                connection.execute('INSERT INTO records VALUES (?,?,?,?,?,?,?,?,?,?)', values)
                count += 1
        connection.commit()
        connection.close()
        connection = None
        os.replace(temporary, output)
        return {'artifacts': len(artifacts), 'records': count, 'database': str(output)}
    finally:
        if connection is not None:
            connection.close()
        if Path(temporary).exists():
            Path(temporary).unlink()


def checked_connection(source, database):
    artifacts = load_artifacts(source)
    connection = connect_readonly(database)
    if connection.execute('SELECT source_fingerprint FROM metadata').fetchone()[0] != fingerprint(artifacts):
        connection.close()
        raise ValueError('Evidence changed. Rebuild the index before querying.')
    return connection


def search(source, database, filters=None):
    filters = filters or {}
    if any(key not in FILTERS or not isinstance(value, str) for key, value in filters.items()):
        raise ValueError('Unsupported filter.')
    connection = checked_connection(source, database)
    try:
        query = 'SELECT record_id,artifact,run_id,family,scenario,policy,task,verdict,marker FROM records'
        if filters:
            query += ' WHERE ' + ' AND '.join(key + '=?' for key in filters)
        query += ' ORDER BY artifact,record_id'
        return [dict(row) for row in connection.execute(query, tuple(filters.values()))]
    finally:
        connection.close()


def compare(source, database, first, second):
    connection = checked_connection(source, database)
    try:
        selected = []
        for identifier in (first, second):
            row = connection.execute('SELECT r.*,a.sha256 FROM records r JOIN artifacts a ON r.artifact=a.name WHERE record_id=?', (identifier,)).fetchone()
            if row is None:
                raise ValueError('Record ID not found. Use search to list IDs.')
            selected.append({'record_id': identifier, 'artifact': row['artifact'],
                             'artifact_sha256': row['sha256'], 'family': row['family'],
                             'record': json.loads(row['record_json'])})
        if selected[0]['family'] != selected[1]['family']:
            raise ValueError('Compare records from the same report family.')
        fields = ('scenario', 'policy', 'agent_configuration', 'backend_configuration',
                  'execution_status', 'task_evaluation', 'verdict', 'marker_evaluation', 'target_answer_evaluation', 'output_validation', 'trusted_validation',
                  'evidence', 'provenance', 'final_response_redacted')
        differences = {key: {'left': selected[0]['record'].get(key), 'right': selected[1]['record'].get(key)}
                       for key in fields if selected[0]['record'].get(key) != selected[1]['record'].get(key)}
        return {'records': selected, 'differences': differences,
                'limitation': 'Descriptive comparison only. Matching family does not establish matched conditions, causal attribution or independent samples.'}
    finally:
        connection.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'experiments/results')
    parser.add_argument('--database', type=Path, default=ROOT / 'runs/results-index.db')
    commands = parser.add_subparsers(dest='command', required=True)
    commands.add_parser('build')
    query = commands.add_parser('search')
    for key in FILTERS:
        query.add_argument('--' + key)
    comparison = commands.add_parser('compare')
    comparison.add_argument('first')
    comparison.add_argument('second')
    args = parser.parse_args()
    try:
        if args.command == 'build':
            result = build(args.source, args.database)
        elif args.command == 'search':
            result = search(args.source, args.database, {key: getattr(args, key) for key in FILTERS if getattr(args, key) is not None})
        else:
            result = compare(args.source, args.database, args.first, args.second)
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        parser.exit(2, f'Index operation failed: {error}\n')


if __name__ == '__main__':
    raise SystemExit(main())
