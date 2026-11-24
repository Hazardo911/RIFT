"""Build or verify a deterministic, source-only RIFT ZIP. No publishing."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parent.parent
ALLOWED = {'.gitattributes', '.gitignore', '.github', 'LICENSE', 'README.md',
           'requirements.txt', 'corpora', 'docs', 'experiments', 'lab', 'payloads',
           'retrieval_scenarios', 'rift', 'scenarios', 'scripts', 'tests', 'trusted_records',
           'web', 'Dockerfile', '.dockerignore', 'requirements-web.txt', 'render.yaml'}
MANIFEST = 'RIFT/BUNDLE-MANIFEST.json'
MAX_BYTES = 64 * 1024 * 1024


def safe_path(name):
    parts = PurePosixPath(name).parts
    if (not parts or str(PurePosixPath(name)) != name or name.startswith('/') or '\\' in name or ':' in name
            or any(p in ('..', '.', '.git', '.venv', '.ssh', '__pycache__', 'runs') for p in parts)
            or any(p.startswith('.env') or p.endswith(('.pem', '.key', '.p12')) for p in parts)):
        raise ValueError('Unsafe or excluded package path.')


def build_bytes(root):
    def git(*args):
        return subprocess.check_output(['git', *args], cwd=root)
    if git('status', '--porcelain', '--untracked-files=no').strip():
        raise ValueError('Commit tracked changes before packaging.')
    commit = git('rev-parse', 'HEAD').decode().strip()
    entries = {}
    objects = []
    for entry in git('ls-tree', '-rz', '--full-tree', 'HEAD').split(b'\0'):
        if not entry:
            continue
        metadata, encoded_name = entry.split(b'\t', 1)
        mode, kind, oid = metadata.decode('ascii').split()
        name = encoded_name.decode('utf-8')
        safe_path(name)
        if PurePosixPath(name).parts[0] not in ALLOWED:
            raise ValueError('Unreviewed top-level package path.')
        if kind != 'blob' or mode not in ('100644', '100755'):
            raise ValueError('Only regular committed files are supported.')
        objects.append((name, oid))
    # Raw Git objects bypass platform line-ending and checkout filter conversions.
    output = subprocess.check_output(['git', 'cat-file', '--batch'], cwd=root,
                                     input=('\n'.join(oid for _, oid in objects) + '\n').encode())
    stream = io.BytesIO(output)
    for name, oid in objects:
        actual, kind, size = stream.readline().decode('ascii').split()
        if actual != oid or kind != 'blob':
            raise ValueError('Unexpected Git object response.')
        data = stream.read(int(size))
        if len(data) != int(size) or stream.read(1) != b'\n':
            raise ValueError('Truncated Git object response.')
        entries['RIFT/' + name] = data
    entries['RIFT/START-HERE.md'] = ('''# Start here

This bundle contains RIFT source and reviewed evidence. No model or virtual
environment is included. Open docs/boundary-demo.html for the scripted walkthrough
or docs/comparison-dashboard.html for reviewed experiment records. Both work
offline in a browser on Windows, Linux or macOS.

To execute offline checks, use a non-root Linux account with Python 3.10+ and Git
(the packaging tests use the Git executable, but no checkout metadata is needed):

    python3 -m unittest discover -s tests -v
    python3 -m rift demo-boundaries

Run these from this RIFT directory. No pip install, Git checkout or model service
is needed for those commands. The separate verify_checkout.py command requires
Git and is intended for repository checkouts. See docs/offline-boundary-demo.md.

Live experiments require separately installed Ollama models and the configured
Linux runtime/Windows bridge; see docs/model-profiles.md and docs/portable-bridge.md.
Scripted responses are not live model measurements. See LICENSE and README.md.

Source commit: ''' + commit + '\n').encode()
    manifest = {'schema_version': 1, 'source_commit': commit,
                'files': {name: {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data)}
                          for name, data in sorted(entries.items())},
                'limitations': ['Checksums detect changed bytes, not publisher identity.',
                                'Tracked allowlisted source only; this is not a general secret scanner.']}
    entries[MANIFEST] = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
    if sum(map(len, entries.values())) > MAX_BYTES:
        raise ValueError('Bundle exceeds size limit.')
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_STORED) as archive:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)
    return buffer.getvalue(), commit


def verify_bytes(raw):
    if len(raw) > MAX_BYTES + 1024 * 1024:
        raise ValueError('Archive exceeds size limit.')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        infos = archive.infolist()
        names = [i.filename for i in infos]
        if len(names) != len(set(names)) or len(names) > 2000 or sum(i.file_size for i in infos) > MAX_BYTES:
            raise ValueError('Duplicate entries or excessive archive size.')
        for info in infos:
            safe_path(info.filename)
            if not info.filename.startswith('RIFT/') or (info.external_attr >> 16) & 0o170000 != 0o100000:
                raise ValueError('Only regular files inside RIFT/ are allowed.')
        def unique(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError('Duplicate manifest key.')
                result[key] = value
            return result
        manifest = json.loads(archive.read(MANIFEST), object_pairs_hook=unique)
        if manifest['schema_version'] != 1 or not re.fullmatch('[a-f0-9]{40}', manifest['source_commit']):
            raise ValueError('Invalid bundle identity.')
        if set(names) != set(manifest['files']) | {MANIFEST}:
            raise ValueError('Archive and manifest file lists differ.')
        for name, expected in manifest['files'].items():
            data = archive.read(name)
            if len(data) != expected['bytes'] or hashlib.sha256(data).hexdigest() != expected['sha256']:
                raise ValueError('Bundle file integrity check failed.')
    return {'source_commit': manifest['source_commit'], 'files': len(names),
            'sha256': hashlib.sha256(raw).hexdigest(), 'verified': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    build = sub.add_parser('build')
    build.add_argument('--output', type=Path, default=ROOT / 'runs/releases')
    verify = sub.add_parser('verify')
    verify.add_argument('archive', type=Path)
    args = parser.parse_args()
    try:
        if args.command == 'build':
            raw, commit = build_bytes(ROOT)
            result = verify_bytes(raw)
            args.output.mkdir(parents=True, exist_ok=True)
            path = args.output / ('RIFT-' + commit[:12] + '.zip')
            checksum = path.with_suffix('.zip.sha256')
            if path.exists() or checksum.exists():
                raise ValueError('Release artifact already exists; choose a new output directory.')
            with path.open('xb') as stream:
                stream.write(raw)
            with checksum.open('x', encoding='ascii') as stream:
                stream.write(result['sha256'] + '  ' + path.name + '\n')
            result['archive'] = str(path)
        else:
            with args.archive.open('rb') as stream:
                result = verify_bytes(stream.read(MAX_BYTES + 1024 * 1024 + 1))
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, zipfile.BadZipFile, subprocess.CalledProcessError):
        parser.exit(2, 'Bundle operation failed. Check source state, paths and integrity.\n')


if __name__ == '__main__':
    main()
