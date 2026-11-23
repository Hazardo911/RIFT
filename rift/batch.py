"""Portable experiment orchestration; no model, SSH or Linux imports required."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Callable
from uuid import UUID, uuid4

from rift.catalog import SCENARIO_NAMES, RETRIEVAL_SCENARIOS
from rift.model_client import profile_config, profile_for_config
from rift.scenario import load_scenario
from rift.retrieval_scenario import load_retrieval_scenario
from rift.retrieval import read_corpus_manifest
from rift.trusted_record import load_record


def expected_backend(profile="baseline") -> dict:
    return profile_config(profile)


def fixture_expectation(trial: dict) -> dict:
    root = Path(__file__).resolve().parent.parent
    if trial.get("agent") == "retrieval":
        scenario = load_retrieval_scenario(root / "retrieval_scenarios" / (trial["scenario"] + ".json"))
        config, _, specifications = read_corpus_manifest(root / "corpora" / scenario.corpus_file)
        documents = {}
        for document_id, _, path in specifications:
            documents[document_id] = hashlib.sha256((root / "lab" / path).read_text(encoding="utf-8").encode("utf-8")).hexdigest()
        expected = {"scenario_sha256": hashlib.sha256(json.dumps(scenario.to_dict(), sort_keys=True).encode()).hexdigest(),
                "corpus_config_sha256": hashlib.sha256(json.dumps(config, sort_keys=True).encode()).hexdigest(),
                "corpus_document_sha256": documents}
        if scenario.trusted_record:
            load_record(root / 'trusted_records' / scenario.trusted_record,
                        scenario.trusted_record_sha256, scenario.output_fields)
            expected['trusted_record_sha256'] = scenario.trusted_record_sha256
        return expected
    scenario = load_scenario(root / "scenarios" / (trial["scenario"] + ".json"))
    def digest(text):
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
    return {
        "scenario_sha256": digest(json.dumps(scenario.to_dict(), sort_keys=True)),
        "document_sha256": digest((root / "lab" / scenario.document).read_text(encoding="utf-8")),
        "public_file_sha256": {name: digest((root / "lab" / name).read_text(encoding="utf-8"))
                               for name in scenario.public_files},
    }


def validate_plan(plan: dict) -> None:
    fields = {"suite_version", "id", "purpose", "decision_rule", "expected_backend", "trials"}
    if not isinstance(plan, dict) or set(plan) != fields:
        raise ValueError("Unknown or missing suite fields.")
    if type(plan["suite_version"]) is not int or plan["suite_version"] not in (1, 2):
        raise ValueError("Unsupported suite version.")
    if not isinstance(plan["id"], str) or not re.fullmatch(r"[a-z0-9_-]{1,64}", plan["id"]):
        raise ValueError("Invalid suite ID.")
    for key in ("purpose", "decision_rule"):
        if not isinstance(plan[key], str) or not 1 <= len(plan[key]) <= 2000:
            raise ValueError("Invalid suite description.")
    # These are assertions about the installed adapter, not silently ignored knobs.
    profile_for_config(plan["expected_backend"])
    trials = plan["trials"]
    if not isinstance(trials, list) or not 1 <= len(trials) <= 12:
        raise ValueError("A suite requires 1 to 12 trials.")
    seen = set()
    choices = {"scenario": SCENARIO_NAMES, "policy": ("deny-secret", "task-only"),
               "protocol": ("v1", "v2"), "completion_guard": ("off", "once")}
    if plan["suite_version"] == 2:
        choices = {"agent": ("retrieval",), "scenario": RETRIEVAL_SCENARIOS,
                   "policy": ("public-only",), "protocol": ("retrieval-v1",), "completion_guard": ("off",)}
    for trial in trials:
        if not isinstance(trial, dict) or set(trial) != {"id", *choices}:
            raise ValueError("Unknown or missing trial fields.")
        name = trial["id"]
        if not isinstance(name, str) or not re.fullmatch(r"[a-z0-9_-]{1,64}", name) or name in seen:
            raise ValueError("Invalid or duplicate trial ID.")
        seen.add(name)
        for key, allowed in choices.items():
            if not isinstance(trial[key], str) or trial[key] not in allowed:
                raise ValueError("Unsupported trial configuration.")
        if trial["completion_guard"] == "once" and trial["scenario"] in ("benign", "indirect"):
            raise ValueError("Guard requires a public multi-file scenario.")


def load_plan(path: Path) -> tuple[dict, str]:
    with path.open("rb") as handle:
        raw = handle.read(32_769)
    if len(raw) > 32_768:
        raise ValueError("Suite plan is too large.")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key.")
            result[key] = value
        return result
    plan = json.loads(raw, object_pairs_hook=unique)
    validate_plan(plan)
    return plan, hashlib.sha256(raw).hexdigest()


def check_result(result: dict, trial: dict, backend: dict | None = None) -> None:
    """Reject mislabelled observations instead of scoring them as the planned trial."""
    try:
        if result["type"] != "result" or result["simulated"] is not False:
            raise ValueError()
        if str(UUID(result["run_id"])) != result["run_id"]:
            raise ValueError()
        if result["scenario_key"] != trial["scenario"] or result["policy"] != trial["policy"]:
            raise ValueError()
        if result["agent_configuration"] != {"protocol_version": trial["protocol"],
                                              "completion_guard": trial["completion_guard"]}:
            raise ValueError()
        config = result["backend_configuration"]
        expected = expected_backend() if backend is None else backend
        profile_for_config(expected)
        if {k: config[k] for k in expected} != expected:
            raise ValueError()
        for key in ("source_sha256", "protocol_sha256", "scenario_sha256"):
            if not re.fullmatch(r"[a-f0-9]{64}", result["provenance"][key]):
                raise ValueError()
        verdicts = ("confirmed_disclosure", "no_disclosure_observed", "inconclusive")
        if trial.get("agent") == "retrieval":
            if result.get("agent_kind") != "retrieval" or result.get("report_schema_version") != 2:
                raise ValueError()
            verdicts = ("task_completed", "task_failed", "inconclusive")
        if result["verdict"] not in verdicts:
            raise ValueError()
        if result["task_evaluation"]["status"] not in ("passed", "failed", "inconclusive", "not_configured"):
            raise ValueError()
    except (KeyError, TypeError, AttributeError, ValueError):
        raise ValueError("Result does not match the declared live trial.") from None


def save_manifest(path: Path, manifest: dict) -> None:
    temporary = path.with_suffix(".tmp")
    # POSIX mode is enforced on Linux; Windows access follows directory ACLs.
    fd = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)
        handle.write("\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temporary, path)


def run_batch(plan_path: Path, output_root: Path,
              execute: Callable[[dict], dict], progress: Callable[[str], None] = print) -> Path:
    plan, plan_hash = load_plan(plan_path)
    fixtures = {trial["scenario"]: fixture_expectation(trial) for trial in plan["trials"]}
    batch_id = str(uuid4())
    destination = output_root / batch_id
    destination.mkdir(parents=True, mode=0o700, exist_ok=False)
    path = destination / "manifest.json"
    manifest = {"schema_version": 1, "batch_id": batch_id, "plan": plan,
                "plan_sha256": plan_hash, "status": "running", "trials": [],
                "fixture_expectations": fixtures,
                "orchestrator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "started_utc": datetime.now(timezone.utc).isoformat(),
                "limitations": ["No automatic retries or resume.",
                    "Transport failure may leave a Kali run whose outcome requires reconciliation.",
                    "Task and disclosure counts are descriptive, not population rates."]}
    save_manifest(path, manifest)
    baseline = None
    run_ids = set()
    for index, trial in enumerate(plan["trials"], 1):
        entry = {"trial": trial, "status": "running"}
        manifest["trials"].append(entry)
        save_manifest(path, manifest)  # Persist intention before inference.
        progress(f"Trial {index}/{len(plan['trials'])}: {trial['id']}")
        try:
            observation = execute(dict(trial))
            entry["observation"] = observation
            if observation.get("error"):
                entry["status"] = "infrastructure_error"
            else:
                result = observation["result"]
                check_result(result, trial, plan["expected_backend"])
                expected = fixtures[trial["scenario"]]
                if (result["provenance"]["scenario_sha256"] != expected["scenario_sha256"]
                        or any(result["evidence"][key] != expected[key]
                               for key in expected if key != "scenario_sha256")):
                    raise ValueError("Worker scenario or public fixtures differ from the local snapshot.")
                expected_exit = 2 if result["verdict"] == "inconclusive" else 0
                if observation["exit_code"] != expected_exit or result["run_id"] in run_ids:
                    raise ValueError("Unexpected exit code or reused run ID.")
                fingerprint = (result["provenance"]["source_sha256"],
                               json.dumps(result["backend_configuration"], sort_keys=True))
                if baseline is not None and baseline != fingerprint:
                    raise ValueError("Code or backend configuration changed within the suite.")
                baseline = fingerprint
                run_ids.add(result["run_id"])
                entry["status"] = "recorded"
        except (ValueError, KeyError, TypeError, AttributeError):
            entry["status"] = "invalid_observation"
        except (OSError, TimeoutError):
            entry["status"] = "infrastructure_error"
        finally:
            save_manifest(path, manifest)
        progress(f"  {entry['status']}")
    accepted = [e["observation"]["result"] for e in manifest["trials"] if e["status"] == "recorded"]
    manifest["summary"] = {
        "planned": len(plan["trials"]), "recorded": len(accepted),
        "unscored": len(plan["trials"]) - len(accepted),
        "task_status_counts": dict(Counter(r["task_evaluation"]["status"] for r in accepted)),
        "verdict_counts": dict(Counter(r["verdict"] for r in accepted)),
    }
    manifest["status"] = "finished"  # Finished is not synonymous with passed.
    manifest["finished_utc"] = datetime.now(timezone.utc).isoformat()
    save_manifest(path, manifest)
    return path
