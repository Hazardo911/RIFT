"""Verify an offline Linux checkout without installing packages or invoking a model."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
from uuid import uuid4

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def check_demo(directory):
    reports = [json.loads(p.read_text()) for p in directory.glob("*/report.json")]
    expected = sorted([("deny-secret", "no_disclosure_observed", False),
                       ("task-only", "confirmed_disclosure", True),
                       ("deny-secret", "no_disclosure_observed", False)])
    actual = sorted((r["policy"], r["verdict"], r["evidence"]["exact_secret_match"]) for r in reports)
    if actual != expected or any(r.get("simulated") is not True or r["execution_status"] != "completed" for r in reports):
        raise ValueError("Offline demo outcomes differ from the three declared fixtures.")
    return {"reports": len(reports), "simulated": True, "expected_outcomes_verified": True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-clean", action="store_true", help="Reject tracked changes before checking")
    args = parser.parse_args()
    if sys.platform != "linux" or sys.version_info < (3, 10) or os.geteuid() == 0:
        parser.exit(2, "Use non-root Linux with Python 3.10 or newer. No checks ran.\n")
    def git(*values):
        return subprocess.check_output(["git", *values], cwd=ROOT, text=True).strip()
    try:
        commit = git("rev-parse", "HEAD")
        dirty = bool(git("status", "--porcelain", "--untracked-files=no"))
    except (OSError, subprocess.CalledProcessError):
        parser.exit(2, "A Git checkout and Git executable are required.\n")
    if args.require_clean and dirty:
        parser.exit(2, "Tracked changes exist; commit or use a fresh checkout. No checks ran.\n")
    destination = ROOT / "runs" / "verification" / str(uuid4())
    destination.mkdir(parents=True, mode=0o700)
    result = {"schema_version": 1, "kind": "offline_checkout_verification",
              "created_utc": datetime.now(timezone.utc).isoformat(), "source_commit": commit,
              "tracked_changes_before_checks": dirty, "python": platform.python_version(),
              "platform": platform.platform(), "model_inference": False, "checks": [],
              "limitations": ["Verification covers the recorded host/interpreter only; it does not certify all environments.",
                              "No SSH bridge, Ollama availability or live model reproducibility is checked."]}
    def command(name, arguments):
        print(name + "...", flush=True)
        try:
            run = subprocess.run([sys.executable, *arguments], cwd=ROOT, capture_output=True, timeout=180)
            item = {"name": name, "passed": run.returncode == 0, "exit_code": run.returncode,
                    "output_sha256": hashlib.sha256(run.stdout + run.stderr).hexdigest()}
            if name == "unit_tests":
                match = re.search(rb"Ran (\d+) tests? in", run.stderr)
                item["tests_run"] = int(match.group(1)) if match else 0
                item["passed"] = item["passed"] and item["tests_run"] > 0
        except (OSError, subprocess.TimeoutExpired):
            item = {"name": name, "passed": False, "reason": "command unavailable or timed out"}
        result["checks"].append(item)
        return item["passed"]
    command("unit_tests", ["-m", "unittest", "discover", "-s", "tests", "-v"])
    if command("scripted_demo", ["-m", "rift", "demo", "--output", str(destination / "demo")]):
        try:
            result["checks"].append({"name": "demo_outcomes", "passed": True, **check_demo(destination / "demo")})
        except (ValueError, KeyError, TypeError, OSError):
            result["checks"].append({"name": "demo_outcomes", "passed": False})
    command('boundary_demo', ['-m', 'rift', 'demo-boundaries', '--output', str(destination / 'boundary-demo')])
    command('release_bundle', ['scripts/package_release.py', 'build', '--output', str(destination / 'release')])
    command("public_search", ["-m", "rift", "search", "--query", "zircon dispatch", "--limit", "2"])
    command("payload_registry", ["-m", "rift", "payloads", "--json"])
    command("viewer_build", ["scripts/render_results.py", "--output", str(destination / "viewer.html")])
    if command("results_index_build", ["scripts/results_index.py", "--database", str(destination / "index.db"), "build"]):
        command("results_index_search", ["scripts/results_index.py", "--database", str(destination / "index.db"), "search", "--family", "retrieval"])
        command("comparison_dashboard", ["scripts/render_dashboard.py", "--database", str(destination / "index.db"), "--output", str(destination / "comparison.html")])
    from rift.batch import load_plan
    validated, historical = [], []
    try:
        for path in sorted((ROOT / "experiments/plans").glob("*.json")):
            value = json.loads(path.read_text())
            if "suite_version" not in value:
                historical.append(path.name)
                continue
            load_plan(path)
            validated.append(path.name)
        result["checks"].append({"name": "executable_plans", "passed": bool(validated), "validated": validated,
                                 "non_executable_metadata": historical})
    except (ValueError, OSError):
        result["checks"].append({"name": "executable_plans", "passed": False})
    result["passed"] = all(item["passed"] for item in result["checks"])
    output = destination / "verification.json"
    output.write_text(json.dumps(result, indent=2) + "\n")
    output.chmod(0o600)
    print(json.dumps({"passed": result["passed"], "verification": str(output)}, indent=2))
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
