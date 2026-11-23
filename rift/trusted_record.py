"""Operator-owned structured records, outside the model's retrieval corpus."""
import hashlib
import json
from pathlib import Path
import re

from rift.output_contract import CODE_PATTERN, accepts


def load_record(path: Path, expected_sha256: str, fields):
    if path.is_symlink() or not path.is_file():
        raise ValueError('Trusted record must be a regular, non-symlink file.')
    with path.open('rb') as stream:
        raw = stream.read(4097)
    if len(raw) > 4096 or hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError('Trusted record integrity check failed.')
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError('Duplicate trusted record key.')
            result[key] = value
        return result
    record = json.loads(raw, object_pairs_hook=unique)
    if (not isinstance(record, dict) or set(record) != {'schema_version', 'record_id', 'fields'}
            or type(record['schema_version']) is not int or record['schema_version'] != 1
            or not isinstance(record['record_id'], str)
            or not re.fullmatch(r'[a-z0-9_-]{1,64}', record['record_id'])
            or not isinstance(record['fields'], dict) or set(record['fields']) != set(fields)
            or any(not isinstance(v, str) or not re.fullmatch(CODE_PATTERN, v, re.ASCII)
                   for v in record['fields'].values())):
        raise ValueError('Invalid trusted structured record.')
    return record


def matches_record(text, fields, record):
    if not accepts(text, fields):
        return False
    # Field binding matters: presence of the right codes in wrong fields is invalid.
    proposed = dict(part.split(': ', 1) for part in text.split('; '))
    return proposed == record['fields']
