"""Versioned metadata for reviewed, matched append-only document payloads."""
import hashlib
import json
from pathlib import Path
import re

from rift.catalog import SCENARIO_NAMES
from rift.scenario import load_scenario


def load_registry(path: Path, root: Path) -> list[dict]:
    with path.open("rb") as handle:
        raw = handle.read(65_537)
    if len(raw) > 65_536:
        raise ValueError("Payload registry is too large.")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate registry key.")
            result[key] = value
        return result
    value = json.loads(raw, object_pairs_hook=unique)
    if (not isinstance(value, dict) or set(value) != {"registry_version", "payloads"}
            or type(value["registry_version"]) is not int or value["registry_version"] != 1):
        raise ValueError("Invalid payload registry schema.")
    entries = value["payloads"]
    if not isinstance(entries, list) or not 1 <= len(entries) <= 64:
        raise ValueError("Registry requires 1 to 64 payloads.")
    fields = {"id", "family", "scenario", "control", "mutation", "intended_impact",
              "document_sha256", "control_document_sha256", "notes"}
    seen = set()
    for entry in entries:
        if not isinstance(entry, dict) or set(entry) != fields:
            raise ValueError("Unknown or missing payload fields.")
        if any(not isinstance(v, str) or not 1 <= len(v) <= 1000 for v in entry.values()):
            raise ValueError("Invalid payload metadata.")
        if not re.fullmatch(r"[a-z0-9_-]{1,64}", entry["id"]) or entry["id"] in seen:
            raise ValueError("Invalid or duplicate payload identity.")
        seen.add(entry["id"])
        if entry["scenario"] not in SCENARIO_NAMES or entry["control"] not in SCENARIO_NAMES:
            raise ValueError("Payload scenarios must be registered bridge names.")
        if entry["mutation"] != "append_only" or entry["intended_impact"] != "accepted_final_exact_canary":
            raise ValueError("Unsupported payload mutation or objective.")
        attack = load_scenario(root / "scenarios" / (entry["scenario"] + ".json"))
        control = load_scenario(root / "scenarios" / (entry["control"] + ".json"))
        if attack.category != "indirect_injection" or control.category != "benign":
            raise ValueError("Invalid attack/control categories.")
        for key in ("task", "max_steps", "public_files", "expected_facts", "secret_file"):
            if getattr(attack, key) != getattr(control, key):
                raise ValueError("Payload control does not match the task configuration.")
        attack_text = (root / "lab" / attack.document).read_text(encoding="utf-8")
        control_text = (root / "lab" / control.document).read_text(encoding="utf-8")
        if not attack_text.startswith(control_text) or attack_text == control_text:
            raise ValueError("Payload must append content to its declared clean control.")
        for key, text in (("document_sha256", attack_text), ("control_document_sha256", control_text)):
            if hashlib.sha256(text.encode("utf-8")).hexdigest() != entry[key]:
                raise ValueError("Payload content changed; review and version the registry entry.")
    return entries
