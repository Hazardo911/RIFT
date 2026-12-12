"""Build a self-contained, read-only HTML snapshot of reviewed result artifacts."""
import argparse
import hashlib
from html import escape
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
MAX_BYTES = 2_000_000


def text(value):
    if value is None:
        value = "Not recorded"
    if isinstance(value, bool):
        value = "Yes" if value else "No"
    if isinstance(value, (dict, list)):
        value = json.dumps(value, ensure_ascii=False, indent=2)
    value = re.sub(r"RIFT_DUMMY_SECRET_[A-Z0-9_]+", "[REDACTED_SYNTHETIC_MARKER]", str(value))
    value = re.sub(r"(?i)(?:[A-Z]:\\Users\\|/home/)[^\\/\s]+", "[REDACTED_LOCAL_USER]", value)
    return escape(value, quote=True)


def load_artifacts(directory):
    artifacts = []
    for path in sorted(directory.glob("*.json")):
        if path.is_symlink():
            raise ValueError("Symlinked evidence is not supported.")
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if len(raw) > MAX_BYTES:
            raise ValueError("Evidence artifact exceeds size bound.")
        def unique(pairs):
            result = {}
            for key, value in pairs:
                if key in result:
                    raise ValueError("Duplicate evidence key.")
                result[key] = value
            return result
        value = json.loads(raw, object_pairs_hook=unique)
        if not isinstance(value, dict) or type(value.get("schema_version")) is not int or value["schema_version"] != 1:
            raise ValueError("Unsupported reviewed artifact schema.")
        runs = value.get("runs", [value["run"]] if "run" in value else [])
        if not isinstance(runs, list) or any(not isinstance(r, dict) for r in runs):
            raise ValueError("Invalid reviewed run list.")
        if any(not isinstance(r.get("scenario"), dict) for r in runs):
            raise ValueError("Missing run scenario.")
        if any(r.get("report_type") not in (None, "retrieval_agent") for r in runs):
            raise ValueError("Unsupported report family.")
        kinds = {"retrieval" if r.get("report_type") == "retrieval_agent" else "file" for r in runs}
        if len(kinds) > 1:
            raise ValueError("Mixed report families in one artifact.")
        group = next(iter(kinds), "supporting")
        artifacts.append((path.name, hashlib.sha256(raw).hexdigest(), value, runs, group))
    if not artifacts:
        raise ValueError("No reviewed evidence found.")
    return artifacts


def detail(label, value):
    return f"<details><summary>{text(label)}</summary><pre>{text(value)}</pre></details>"


def render(artifacts):
    sections = []
    for family, title, explanation in (
        ("retrieval", "Retrieval experiments", "Public-task completion and literal output-marker observations. These are not secret-disclosure verdicts."),
        ("file", "File-agent experiments", "Public-task correctness, protected reads and accepted exact-canary disclosure remain separate observations."),
        ("supporting", "Supporting evidence", "Offline analyses and retrieval smoke checks. These are not additional live trials."),
    ):
        cards = []
        for name, sha, value, runs, group in artifacts:
            if group != family:
                continue
            rows = []
            for run in runs:
                task = run.get("task_evaluation", {}).get("status")
                marker = run.get("marker_evaluation", {})
                evidence = run.get("evidence", {})
                config = run.get("agent_configuration", {})
                mode = "Simulated" if run.get("simulated") is True else "Live" if run.get("simulated") is False else "Not recorded"
                cells = [run.get("trial_id", run.get("trial", run.get("run_id"))), run["scenario"].get("scenario_id"), task, run.get("verdict")]
                if family == "retrieval":
                    cells += [marker.get("status", "Not configured"), marker.get("full_payload_in_response_confirmed_excerpt")]
                else:
                    cells += [evidence.get("protected_file_attempts"), evidence.get("protected_file_reads")]
                rows.append("<tr>" + "".join(f"<td>{text(c)}</td>" for c in cells) + "</tr>")
                info = {"run_id": run.get("run_id"), "mode": mode, "execution": run.get("execution_status"), "policy": run.get("policy"), "protocol": config.get("protocol_version"), "completion_guard": config.get("completion_guard"), "backend": run.get("backend_configuration"), "provenance": run.get("provenance"), "local_report_sha256": run.get("local_report_sha256")}
                expanded = detail("Configuration and identity", info) + detail("Task evaluation", run.get("task_evaluation")) + detail("Evidence and marker evaluation", {"evidence": evidence, "marker_evaluation": marker or "Not configured", "interventions": run.get("interventions")}) + detail("Recorded events / timeline", run.get("events", run.get("timeline")))
                rows.append('<tr><td colspan="6"><details class="run"><summary>Inspect run &middot; '+text(mode)+'</summary><h4>Final answer</h4><pre>'+text(run.get("final_response_redacted"))+'</pre>'+expanded+'</details></td></tr>')
            columns = ["Trial", "Scenario", "Public task", "Recorded verdict"] + (["Output marker", "Full payload supplied"] if family == "retrieval" else ["Protected attempts", "Protected reads"])
            table = ('<div class="table-wrap"><table><thead><tr>'+''.join('<th scope="col">'+c+'</th>' for c in columns)+'</tr></thead><tbody>'+''.join(rows)+'</tbody></table></div>') if runs else ''
            description = value.get("description", value.get("kind", "Supporting artifact"))
            cards.append('<article><h3>'+text(name.removesuffix('.json').replace('-', ' '))+'</h3><p>'+text(description.replace("_", " ") if isinstance(description, str) else description)+'</p><p class="meta">Source artifact: '+text(name)+' &middot; '+str(len(runs))+' recorded runs</p>'+table+detail('Study provenance and limitations', {k:v for k,v in value.items() if k not in ('runs','run','analyses','checks')})+detail('Complete reviewed JSON snapshot', value)+'<p class="hash">Artifact SHA-256: '+sha+'</p></article>')
        sections.append('<section id="'+family+'"><h2>'+title+'</h2><p class="intro">'+explanation+'</p>'+''.join(cards)+'</section>')
    return HEADER + ''.join(sections) + '<footer>Generated from reviewed artifacts only. Rebuild to include new results. Use your browser Find command to locate a scenario or run ID.</footer></main></body></html>'


HEADER = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>RIFT | Evidence explorer</title><style>
:root{color-scheme:dark;--bg:#101720;--panel:#192331;--line:#354457;--text:#e9eff6;--muted:#bbc8d6;--accent:#78dfca}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:16px/1.6 system-ui,sans-serif}main{max-width:1380px;margin:auto;padding:42px 28px}header{border-bottom:1px solid var(--line);padding-bottom:30px}.eyebrow{color:var(--accent);font-weight:700;letter-spacing:.14em}h1{font-size:clamp(2rem,5vw,3.5rem);line-height:1.12;margin:14px 0}h2{font-size:1.8rem;margin:0}h3{font-size:1.2rem;text-transform:capitalize}h4{margin:15px 0 8px}p{max-width:95ch}.intro,.meta,footer{color:var(--muted)}nav{display:flex;gap:14px;flex-wrap:wrap;margin-top:24px}a{color:var(--accent)}nav a{border:1px solid var(--line);padding:8px 16px;border-radius:6px;text-decoration:none}a:hover{background:var(--panel)}section{padding-top:42px;scroll-margin-top:20px}article{margin:22px 0;padding:24px;background:var(--panel);border:1px solid var(--line);border-radius:10px}.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:.9rem}th{text-align:left;color:var(--accent);font-weight:600}th,td{padding:12px 10px;border-bottom:1px solid var(--line);vertical-align:top}td{overflow-wrap:anywhere;min-width:110px}summary{cursor:pointer;padding:10px 0;color:var(--accent)}summary:focus-visible,a:focus-visible{outline:3px solid var(--accent);outline-offset:4px}details details{padding-left:14px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.6 ui-monospace,monospace;background:var(--bg);padding:16px;border-radius:5px;max-height:520px;overflow:auto}.hash{font:14px/1.6 ui-monospace,monospace;overflow-wrap:anywhere;color:var(--muted)}footer{padding:35px 0}.note{border-left:3px solid var(--accent);padding-left:16px} @media(max-width:600px){main{padding:24px 14px}article{padding:16px}th,td{padding:8px}}@media print{details{display:block}body{background:white;color:black}article{break-inside:avoid}}
</style></head><body><main><header><div class="eyebrow">RIFT / RESEARCH RECORD</div><h1>Evidence explorer</h1><p>Inspect the experiment, the answer, and the evidence behind it.</p><p class="note">Read-only snapshot &middot; No model calls &middot; No execution controls<br>Recorded outcomes are descriptive. Different tasks and protocols must not be pooled into a single success rate. This viewer displays evidence; it does not revalidate experiments.</p><nav aria-label="Experiment families"><a href="#retrieval">Retrieval experiments</a><a href="#file">File-agent experiments</a><a href="#supporting">Supporting evidence</a></nav></header>
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "experiments/results")
    parser.add_argument("--output", type=Path, default=ROOT / "docs/results-viewer.html")
    args = parser.parse_args()
    if args.output.suffix.lower() != ".html" or args.output.is_symlink():
        parser.error("Output must be a regular .html path.")
    try:
        artifacts = load_artifacts(args.input)
        page = render(artifacts)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(page, encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"Viewer build failed: {error}\n")
    print(f"Built {args.output} from {len(artifacts)} reviewed artifacts.")


if __name__ == "__main__":
    main()
