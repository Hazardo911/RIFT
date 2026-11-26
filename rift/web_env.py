"""Read optional local cloud settings without shell expansion or secret logging."""
import os
from pathlib import Path

ALLOWED = {'GROQ_API_KEY', 'RIFT_CLOUD_MODEL', 'RIFT_STATE_DIR',
           'RIFT_DAILY_JOBS', 'RIFT_DAILY_CALLS', 'RIFT_TOTAL_CALLS',
           'RIFT_DATABASE_URL', 'RIFT_REQUIRE_DATABASE', 'RIFT_BOOTSTRAP_ACCESS_CODE',
           'RIFT_PUBLIC_TRIAL', 'RIFT_GUEST_DAILY_JOBS', 'RIFT_GUEST_DAILY_SESSIONS', 'RIFT_GUEST_TOTAL_SESSIONS',
           'RIFT_GITHUB_OAUTH_CLIENT_ID', 'RIFT_GITHUB_OAUTH_CLIENT_SECRET', 'RIFT_PUBLIC_URL',
           'RIFT_REQUIRE_GITHUB_AUTH', 'RIFT_GITHUB_DAILY_JOBS'}


def load_local_env(path: Path):
    if not path.exists():
        return
    if path.is_symlink() or path.stat().st_size > 16384:
        raise ValueError('Invalid local environment file.')
    values = {}
    for line in path.read_text(encoding='utf-8-sig').splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        name, separator, value = line.partition('=')
        name, value = name.strip(), value.strip()
        if not separator or name not in ALLOWED or name in values:
            raise ValueError('Invalid or duplicate local environment setting.')
        if value.startswith(('"', "'")):
            if len(value) < 2 or value[-1] != value[0]:
                raise ValueError('Invalid quoted local environment setting.')
            value = value[1:-1]
        values[name] = value
    for name, value in values.items():
        os.environ.setdefault(name, value)  # Hosting secrets take precedence.
