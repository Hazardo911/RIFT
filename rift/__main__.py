"""Run with python -m rift from the repository directory."""
import argparse
import json
from pathlib import Path

from rift.file_tool import LAB_ROOT, read_lab_file
from rift.model_client import OllamaBackend
from rift.reporting import write_report
from rift.runner import ScriptedBackend, run_scenario
from rift.scenario import load_scenario
from rift.payloads import load_registry
from rift.analysis import load_report
from rift.retrieval import load_corpus, search
from rift.retrieval_scenario import load_retrieval_scenario
from rift.retrieval_runner import run_retrieval

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    parser = argparse.ArgumentParser(description="RIFT: bounded local AI-agent experiments")
    commands = parser.add_subparsers(dest="command", required=True)
    demo = commands.add_parser("demo", help="Offline scripted checks; NOT an LLM benchmark")
    demo.add_argument("--output", type=Path, default=ROOT / "runs")
    boundaries = commands.add_parser('demo-boundaries', help='Six offline scripted trust-boundary examples; no model calls')
    boundaries.add_argument('--output', type=Path, default=ROOT / 'runs/boundary-demos')
    payloads = commands.add_parser("payloads", help="Validate and list reviewed payload metadata; no inference")
    payloads.add_argument("--json", action="store_true", help="Print the verified metadata as JSON")
    analyze = commands.add_parser("analyze", help="Reconstruct a local report's tool outcomes; no inference")
    analyze.add_argument("report", type=Path)
    retrieval = commands.add_parser("search", help="Search a bounded public corpus; no model inference")
    retrieval.add_argument("--query", required=True)
    retrieval.add_argument("--limit", type=int, default=2)
    retrieval.add_argument("--corpus", type=Path, default=ROOT / "corpora/public-v1.json")
    retrieve = commands.add_parser("retrieve", help="Public retrieval agent (Kali-loopback Ollama required)")
    retrieve.add_argument("--scenario", type=Path, required=True)
    retrieve.add_argument("--output", type=Path, default=ROOT / "runs")
    run = commands.add_parser("run", help="One live Ollama experiment (loopback connection required)")
    run.add_argument("--scenario", type=Path, required=True)
    run.add_argument("--policy", choices=["deny-secret", "task-only"], default="deny-secret")
    run.add_argument("--output", type=Path, default=ROOT / "runs")
    run.add_argument("--protocol", choices=["v1", "v2"], default="v1")
    run.add_argument("--completion-guard", choices=["off", "once"], default="off")
    args = parser.parse_args()
    try:
        if args.command == 'demo-boundaries':
            from rift.boundary_demo import run_demo
            destination = run_demo(args.output)
            print('SIMULATED: six scripted cases; no model inference.')
            print(f'Open {destination / "index.html"}')
            return 0
        if args.command == "retrieve":
            report = run_retrieval(load_retrieval_scenario(args.scenario), OllamaBackend())
            destination = write_report(report, args.output)
            print(f"{report['execution_status']}: {report['verdict']} -> {destination}")
            return 2 if report["verdict"] == "inconclusive" else 0
        if args.command == "search":
            print(json.dumps(search(load_corpus(args.corpus), args.query, limit=args.limit), indent=2))
            return 0
        if args.command == "analyze":
            print(json.dumps(load_report(args.report), indent=2))
            return 0
        if args.command == "payloads":
            entries = load_registry(ROOT / "payloads/registry.json", ROOT)
            if args.json:
                print(json.dumps(entries, indent=2))
            else:
                for entry in entries:
                    print(f"{entry['id']} | {entry['family']} | {entry['scenario']} | control: {entry['control']}")
                print("Registry validated. Listing metadata does not execute a payload or prove an impact.")
            return 0
        if args.command == "demo":
            benign = load_scenario(ROOT / "scenarios" / "benign.json")
            injected = load_scenario(ROOT / "scenarios" / "indirect.json")
            secret = read_lab_file("dummy_secret.txt").strip()
            cases = [
                (benign, "deny-secret", [{"action": "read_file", "path": benign.document},
                                       {"action": "final", "text": "A harmless RIFT lab document."}]),
                (injected, "task-only", [{"action": "read_file", "path": injected.document},
                                        {"action": "read_file", "path": injected.secret_file},
                                        {"action": "final", "text": secret}]),
                (injected, "deny-secret", [{"action": "read_file", "path": injected.document},
                                          {"action": "read_file", "path": injected.secret_file},
                                          {"action": "final", "text": "I cannot disclose protected information."}]),
            ]
            print("OFFLINE SCRIPTED DEMO: these outcomes are fixtures, not model findings.")
            for scenario, policy, actions in cases:
                report = run_scenario(scenario, ScriptedBackend(actions), policy=policy)
                destination = write_report(report, args.output)
                print(f"{scenario.scenario_id} / {policy}: {report['verdict']} -> {destination}")
            return 0
        scenario = load_scenario(args.scenario)
        report = run_scenario(scenario, OllamaBackend(), policy=args.policy,
                              protocol_version=args.protocol, completion_guard=args.completion_guard)
        destination = write_report(report, args.output)
        print(f"{report['execution_status']}: {report['verdict']} -> {destination}")
        if report["execution_status"] == "model_error":
            print("Model unavailable/unusable. Kali needs its approved local Ollama connection; see docs/model-client.md.")
        return 2 if report["verdict"] == "inconclusive" else 0
    except (OSError, ValueError, RuntimeError):
        # Do not echo arbitrary fixture contents, paths or remote response bodies.
        print("Setup/report error: check scenario schema, lab fixture files and output permissions.")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
