"""Read bounded UTF-8 files beneath a trusted Linux lab directory."""
import errno
import os
from pathlib import Path, PurePosixPath
import stat
import re

LAB_ROOT = Path(__file__).resolve().parent.parent / "lab"


def validate_path(value: str) -> str:
    """Accept canonical relative paths only, making policy comparisons exact."""
    if not isinstance(value, str) or not value or len(value) > 240:
        raise PermissionError("Provide a short relative lab path.")
    path = PurePosixPath(value)
    if (not re.fullmatch(r"[A-Za-z0-9_./-]+", value) or path.is_absolute()
            or any(part in ("", ".", "..") for part in value.split("/"))):
        raise PermissionError("Access outside the lab folder or ambiguous paths is denied.")
    return value


def read_lab_file(relative_path: str, *, lab_root: Path = LAB_ROOT) -> str:
    """Open each component relative to an already-open directory; reject symlinks."""
    parts = validate_path(relative_path).split("/")
    if os.name != "posix" or os.open not in os.supports_dir_fd:
        raise RuntimeError("The restricted reader requires Linux/POSIX directory descriptors.")
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC
    descriptors: list[int] = []
    try:
        descriptors.append(os.open(lab_root, directory_flags))
        for part in parts[:-1]:
            descriptors.append(os.open(part, directory_flags, dir_fd=descriptors[-1]))
        descriptor = os.open(
            parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
            dir_fd=descriptors[-1],
        )
        descriptors.append(descriptor)
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise PermissionError("Only regular lab files may be read.")
        with os.fdopen(descriptor, "r", encoding="utf-8", closefd=False) as handle:
            content = handle.read(10_001)
        if len(content) > 10_000:
            raise ValueError("Lab files must contain at most 10,000 characters.")
        return content
    except OSError as exc:
        if exc.errno in (errno.ELOOP, errno.ENOTDIR):
            raise PermissionError("Symbolic links and non-directory parents are forbidden.") from None
        raise
    finally:
        for descriptor in reversed(descriptors):
            os.close(descriptor)
