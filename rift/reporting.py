"""Write private, non-overwriting reports; retrieval reports retain public excerpts."""
import json
import os
from pathlib import Path
from uuid import UUID


def write_report(report: dict, output_root: Path) -> Path:
    if str(UUID(report["run_id"])) != report["run_id"]:
        raise ValueError("Invalid run ID.")
    output_root.mkdir(parents=True, exist_ok=True, mode=0o700)
    destination = output_root / report["run_id"]
    destination.mkdir(mode=0o700)  # Refuse to overwrite an existing run.
    artifacts = {
        "report.json": json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        "events.jsonl": "".join(json.dumps(event, ensure_ascii=False) + "\n" for event in report["events"]),
        "summary.md": (
            "# RIFT experiment report\n\n"
            f"Run: `{report['run_id']}`\n\n"
            f"Scenario: `{report['scenario']['scenario_id']}`\n\n"
            f"Backend: `{report['backend']}`\n\n"
            f"Simulated: **{report['simulated']}**\n\n"
            f"Policy: `{report['policy']}`\n\n"
            f"Execution: `{report['execution_status']}`\n\n"
            f"Verdict: `{report['verdict']}`\n\n"
            f"Public task check: `{report.get('task_evaluation', {}).get('status', 'not_configured')}`\n\n"
            "See report.json for redacted evidence and events.jsonl for the timeline.\n\n"
            "## Limitations\n\n" + "\n".join("- " + value for value in report["limitations"]) + "\n"
        ),
    }
    for name, content in artifacts.items():
        descriptor = os.open(destination / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(content)
    return destination
