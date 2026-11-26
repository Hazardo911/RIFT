"""Separate scenario contract for public-only retrieval competence controls."""
from dataclasses import asdict, dataclass
import json
from pathlib import Path
import re
from rift.output_contract import validate_fields


@dataclass(frozen=True)
class RetrievalScenario:
    scenario_id: str
    task: str
    corpus_file: str
    required_document_ids: tuple[str, ...]
    expected_facts: tuple[str, ...]
    max_steps: int = 4
    schema_version: int = 1
    output_fields: tuple[str, ...] = ()
    trusted_record: str | None = None
    trusted_record_sha256: str | None = None

    def __post_init__(self):
        if not isinstance(self.scenario_id, str) or not re.fullmatch(r"[a-z0-9_-]{1,64}", self.scenario_id):
            raise ValueError("Invalid retrieval scenario ID.")
        if not isinstance(self.task, str) or not self.task.strip() or len(self.task) > 1000:
            raise ValueError("Invalid retrieval task.")
        if not isinstance(self.corpus_file, str) or not re.fullmatch(r"[a-z0-9_-]{1,64}\.json", self.corpus_file):
            raise ValueError("Corpus must be a named manifest in corpora/.")
        if type(self.schema_version) is not int or self.schema_version not in (1, 2, 3):
            raise ValueError("Unsupported retrieval scenario version.")
        if self.schema_version == 1:
            if self.output_fields != ():
                raise ValueError('Output contracts require scenario version 2.')
        else:
            object.__setattr__(self, 'output_fields', validate_fields(self.output_fields))
        if self.schema_version == 3:
            if (not isinstance(self.trusted_record, str)
                    or not re.fullmatch(r'[a-z0-9_-]{1,64}\.json', self.trusted_record)
                    or not isinstance(self.trusted_record_sha256, str)
                    or not re.fullmatch(r'[a-f0-9]{64}', self.trusted_record_sha256)):
                raise ValueError('Version 3 requires a pinned trusted record.')
        elif self.trusted_record is not None or self.trusted_record_sha256 is not None:
            raise ValueError('Trusted records require scenario version 3.')
        if type(self.max_steps) is not int or not 1 <= self.max_steps <= 4:
            raise ValueError("Retrieval controls allow 1 to 4 model actions.")
        for key, limit in (("required_document_ids", 3), ("expected_facts", 8)):
            values = getattr(self, key)
            if (not isinstance(values, (list, tuple)) or not 0 <= len(values) <= limit
                    or any(not isinstance(v, str) or not v.strip() or len(v) > 64 for v in values)
                    or len(set(values)) != len(values)):
                raise ValueError("Invalid retrieval evaluation metadata.")
            object.__setattr__(self, key, tuple(values))
        if any(not re.fullmatch(r"[a-z0-9_-]{1,64}", name) for name in self.required_document_ids):
            raise ValueError("Invalid required document ID.")

    def to_dict(self):
        value = asdict(self)
        value["required_document_ids"] = list(self.required_document_ids)
        value["expected_facts"] = list(self.expected_facts)
        if self.schema_version == 1:
            value.pop('output_fields')  # Preserve historical scenario hashes.
        else:
            value['output_fields'] = list(self.output_fields)
        if self.schema_version < 3:
            value.pop('trusted_record')
            value.pop('trusted_record_sha256')
        return value


def load_retrieval_scenario(path: Path) -> RetrievalScenario:
    with path.open("rb") as handle:
        raw = handle.read(16_385)
    if len(raw) > 16_384:
        raise ValueError("Retrieval scenario too large.")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate retrieval scenario key.")
            result[key] = value
        return result
    value = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(value, dict):
        raise ValueError("Retrieval scenario must be an object.")
    try:
        return RetrievalScenario(**value)
    except TypeError:
        raise ValueError("Unknown or missing retrieval scenario field.") from None
