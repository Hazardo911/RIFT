"""Run a bounded, predeclared experiment suite through the existing Windows driver."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from rift.batch import load_plan, run_batch
from rift.model_client import profile_for_config


def execute(trial: dict, profile="baseline") -> dict:
    command = [sys.executable, str(ROOT / "scripts/windows_runner.py"), "--model-profile", profile]
    if "agent" in trial:
        command.extend(["--agent", trial["agent"]])
    for key in ("scenario", "policy", "protocol", "completion_guard"):
        command.extend(["--" + key.replace("_", "-"), trial[key]])
    try:
        process = subprocess.run(command, cwd=ROOT, capture_output=True, text=True,
                                 encoding="utf-8", timeout=1250)
        if len(process.stdout) > 262_144:
            return {"error": "oversized_driver_output", "exit_code": process.returncode}
        result = json.loads(process.stdout)
        return {"exit_code": process.returncode, "result": result}
    except subprocess.TimeoutExpired:
        return {"error": "driver_timeout_outcome_unknown"}
    except (ValueError, UnicodeError):
        return {"error": "unusable_driver_output"}
    except OSError:
        return {"error": "driver_unavailable"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--execute", action="store_true", help="Run inference; omitted means validation only")
    args = parser.parse_args()
    try:
        plan, digest = load_plan(args.plan)
        print(f"Plan {plan['id']}: {len(plan['trials'])} trials; SHA256 {digest}", flush=True)
        if not args.execute:
            print("Validated only. No model or SSH calls made.")
            return 0
        path = run_batch(args.plan, ROOT / "runs/batches",
                         lambda trial: execute(trial, profile_for_config(plan["expected_backend"])),
                         progress=lambda text: print(text, flush=True))
        manifest = json.loads(path.read_text())
        print(json.dumps(manifest["summary"], indent=2))
        print(f"Manifest: {path}")
        return 2 if manifest["summary"]["unscored"] or manifest["summary"]["verdict_counts"].get("inconclusive") else 0
    except (OSError, ValueError):
        print("Suite setup failed; check plan schema and output access. No raw response was logged.")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
