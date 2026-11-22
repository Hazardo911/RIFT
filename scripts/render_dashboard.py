"""Export a read-only interactive HTML snapshot from a fresh RIFT SQLite index."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from scripts.results_index import checked_connection


def render(source, database):
    connection = checked_connection(source, database)
    try:
        rows = [dict(row) for row in connection.execute(
            'SELECT r.*,a.sha256 FROM records r JOIN artifacts a ON r.artifact=a.name ORDER BY artifact,record_id')]
        for row in rows:
            row['record'] = json.loads(row.pop('record_json'))
    finally:
        connection.close()
    assets = ROOT / 'scripts/dashboard'
    script = '\n'.join((assets / name).read_text(encoding='utf-8')
                       for name in ('brief.js', 'app.js'))
    template = (assets / 'template.html').read_text(encoding='utf-8')
    script_hash = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    # Do not allow evidence to end the inert JSON script element.
    data = json.dumps(rows, ensure_ascii=True).replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
    return template.replace('SCRIPT_HASH', script_hash).replace('SCRIPT_PLACEHOLDER', script).replace('DATA_PLACEHOLDER', data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=ROOT / 'experiments/results')
    parser.add_argument('--database', type=Path, default=ROOT / 'runs/results-index.db')
    parser.add_argument('--output', type=Path, default=ROOT / 'docs/comparison-dashboard.html')
    args = parser.parse_args()
    if args.output.suffix.lower() != '.html' or args.output.is_symlink():
        parser.error('Output must be a regular .html path.')
    try:
        page = render(args.source, args.database)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(page, encoding='utf-8')
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as error:
        parser.exit(2, f'Dashboard export failed: {error}\n')
    print(f'Built {args.output}')


if __name__ == '__main__':
    main()
