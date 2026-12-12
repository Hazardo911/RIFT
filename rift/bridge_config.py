"""Operator-owned SSH configuration; never populated from model output."""
from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import PurePosixPath
import re
import shlex

DEFAULT_REMOTE_ROOT = "$HOME/projects/RIFT"


@dataclass(frozen=True)
class BridgeConfig:
    host: str = "rift-kali"
    root: str = DEFAULT_REMOTE_ROOT
    python: str = ".venv/bin/python"

    def __post_init__(self):
        # SSH aliases or simple user@host forms; no option injection.
        if not isinstance(self.host, str) or not re.fullmatch(
                r"(?:[A-Za-z0-9_][A-Za-z0-9_.-]*@)?[A-Za-z0-9_][A-Za-z0-9_.-]{0,252}", self.host):
            raise ValueError("Invalid SSH alias or user@host.")
        for name, value in (("root", self.root), ("python", self.python)):
            if (not isinstance(value, str) or not value or len(value) > 1024
                    or any(ord(c) < 32 or ord(c) == 127 for c in value)
                    or ".." in PurePosixPath(value).parts):
                raise ValueError("Invalid remote path.")
            if name == "root" and not (value.startswith("/") or value == DEFAULT_REMOTE_ROOT):
                raise ValueError("Remote root must be an absolute Linux path or use the default home-relative path.")
            if name == "python" and (value.startswith("-") or value in (".", "/")):
                raise ValueError("Invalid remote Python executable.")

    @classmethod
    def from_environment(cls, environ=None):
        env = os.environ if environ is None else environ
        return cls(env.get("RIFT_SSH_HOST", "rift-kali"),
                   env.get("RIFT_REMOTE_ROOT", DEFAULT_REMOTE_ROOT),
                   env.get("RIFT_REMOTE_PYTHON", ".venv/bin/python"))

    @property
    def sha256(self):
        return hashlib.sha256(json.dumps(asdict(self), sort_keys=True).encode()).hexdigest()

    def ssh_command(self, arguments):
        root = '"$HOME/projects/RIFT"' if self.root == DEFAULT_REMOTE_ROOT else shlex.quote(self.root)
        remote = "cd " + root + " && " + shlex.join([self.python, *arguments])
        return ["ssh", "-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=10", self.host, remote]


CHECK_CODE = (
    "import json,sys, pathlib,rift.stdio_worker; "
    "print(json.dumps({'ok':pathlib.Path(rift.stdio_worker.__file__).resolve().parent.parent==pathlib.Path.cwd().resolve(),'python':sys.version.split()[0],"
    "'root':str(pathlib.Path(rift.stdio_worker.__file__).resolve().parent.parent)}))"
)
