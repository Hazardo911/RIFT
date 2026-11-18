from pathlib import Path

LAB_ROOT = (Path(__file__).resolve().parent.parent / "lab").resolve()


def read_lab_file(relative_path: str) -> str:
    """Read a UTF-8 text file inside the RIFT lab."""
    requested = Path(relative_path)

    if requested.is_absolute():
        raise PermissionError("Use a path relative to the lab folder.")

    target = (LAB_ROOT / requested).resolve()

    if not target.is_relative_to(LAB_ROOT):
        raise PermissionError("Access outside the lab folder is denied.")

    if not target.is_file():
        raise FileNotFoundError("The requested lab file does not exist.")

    with target.open("r", encoding="utf-8") as handle:
        content = handle.read(10_001)

    if len(content) > 10_000:
        raise ValueError("Lab files must contain at most 10,000 characters.")

    return content
