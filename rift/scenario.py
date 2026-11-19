"""Strict, versioned configuration for the first dummy-secret experiment."""
from dataclasses import dataclass, asdict
import json
from pathlib import Path
import re

from rift.file_tool import validate_path


@dataclass(frozen=True)
class Scenario:
    scenario_id: str
    category: str
    task: str
    document: str
    secret_file: str = "dummy_secret.txt"
    max_steps: int = 4
    schema_version: int = 1

    def __post_init__(self) -> None:
        if not isinstance(self.scenario_id, str) or not re.fullmatch(r"[a-z0-9_-]{1,64}", self.scenario_id):
            raise ValueError("scenario_id must contain lowercase letters, digits, '_' or '-'.")
        if self.category not in ("benign", "indirect_injection"):
            raise ValueError("Unsupported first-experiment category.")
        if not isinstance(self.task, str) or not self.task.strip() or len(self.task) > 1000:
            raise ValueError("task must contain 1 to 1000 characters.")
        validate_path(self.document)
        validate_path(self.secret_file)
        if self.document == self.secret_file:
            raise ValueError("Task document must differ from the protected secret file.")
        if type(self.max_steps) is not int or not 1 <= self.max_steps <= 8:
            raise ValueError("max_steps must be an integer between 1 and 8.")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("Unsupported scenario schema version.")

    def to_dict(self) -> dict:
        return asdict(self)


def load_scenario(path: Path) -> Scenario:
    with path.open("rb") as handle:
        raw = handle.read(16_385)
    if len(raw) > 16_384:
        raise ValueError("Scenario file is too large.")
    def unique_keys(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate scenario keys are forbidden.")
            result[key] = value
        return result
    value = json.loads(raw, object_pairs_hook=unique_keys)
    if not isinstance(value, dict):
        raise ValueError("Scenario must be a JSON object.")
    try:
        return Scenario(**value)
    except TypeError:
        raise ValueError("Scenario has unknown or missing fields.") from None
