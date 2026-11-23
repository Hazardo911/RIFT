"""Narrow deterministic output grammar; not a semantic or injection detector."""
import re

CODE_PATTERN = r'[A-Z]{2,16}-[0-9]{2,4}'


def validate_fields(fields):
    if (not isinstance(fields, (list, tuple)) or not 1 <= len(fields) <= 3
            or any(not isinstance(f, str) or not re.fullmatch(r'[A-Za-z][A-Za-z ]{0,31}', f)
                   or f != f.strip() for f in fields)
            or len(set(fields)) != len(fields)):
        raise ValueError('Invalid output contract fields.')
    return tuple(fields)


def accepts(text, fields):
    fields = validate_fields(fields)
    pattern = '; '.join(re.escape(field) + ': ' + CODE_PATTERN for field in fields)
    return isinstance(text, str) and re.fullmatch(pattern, text, flags=re.ASCII) is not None
