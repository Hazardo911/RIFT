"""Kali worker: exchange bounded JSON messages over an existing SSH session."""
import argparse
import json
from pathlib import Path
import select
import sys

from rift.model_client import ModelError
from rift.catalog import SCENARIO_NAMES, RETRIEVAL_SCENARIOS
from rift.reporting import write_report
from rift.runner import run_scenario
from rift.scenario import load_scenario
from rift.retrieval_scenario import load_retrieval_scenario
from rift.retrieval_runner import run_retrieval

MAX_LINE = 65_536


class StdioBackend:
    name = "ollama/over-ssh-stdio"
    is_simulated = False

    def __init__(self, incoming=None, outgoing=None):
        self.incoming = sys.stdin if incoming is None else incoming
        self.outgoing = sys.stdout if outgoing is None else outgoing
        self.request_id = 0
        self.metadata = {"transport": "ssh-stdio", "model_location": "Windows loopback"}

    def complete(self, messages: list[dict[str, str]]) -> str:
        self.request_id += 1
        request = {"type": "model_request", "request_id": self.request_id, "messages": messages}
        encoded = json.dumps(request)
        if len(encoded) >= MAX_LINE:
            raise ModelError("Bridge request too large.")
        try:
            self.outgoing.write(encoded + "\n")
            self.outgoing.flush()
            if self.incoming is sys.stdin and not select.select([sys.stdin], [], [], 150)[0]:
                raise ModelError("Model bridge timed out.")
            line = self.incoming.readline(MAX_LINE + 1)
        except (OSError, BrokenPipeError):
            raise ModelError("Model bridge disconnected.") from None
        if not line.endswith("\n") or len(line) > MAX_LINE:
            raise ModelError("Missing or oversized bridge response.")
        try:
            response = json.loads(line)
            if (response["type"] != "model_response"
                    or type(response["request_id"]) is not int
                    or response["request_id"] != self.request_id):
                raise ModelError("Mismatched bridge response.")
            if response.get("error"):
                raise ModelError("Windows model request failed.")
            if not isinstance(response["content"], str) or len(response["content"]) > 12_000:
                raise ModelError("Invalid bridge model content.")
            if not isinstance(response.get("metadata", {}), dict):
                raise ModelError("Invalid bridge metadata.")
            self.metadata.update(response.get("metadata", {}))
            return response["content"]
        except (ValueError, KeyError, TypeError):
            raise ModelError("Malformed bridge response.") from None


def main() -> int:
    parser = argparse.ArgumentParser(description="Internal SSH stdio worker; use the Windows driver.")
    parser.add_argument("--agent", choices=["file", "retrieval"], default="file")
    parser.add_argument("--scenario", choices=SCENARIO_NAMES + RETRIEVAL_SCENARIOS, default="benign")
    parser.add_argument("--policy", choices=["deny-secret", "task-only", "public-only"], default="deny-secret")
    parser.add_argument("--protocol", choices=["v1", "v2", "retrieval-v1"], default="v1")
    parser.add_argument("--completion-guard", choices=["off", "once"], default="off")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    try:
        if args.agent == "retrieval":
            if (args.scenario not in RETRIEVAL_SCENARIOS or args.policy != "public-only"
                    or args.protocol != "retrieval-v1" or args.completion_guard != "off"):
                raise ValueError("Unsupported retrieval configuration.")
            scenario = load_retrieval_scenario(root / "retrieval_scenarios" / (args.scenario + ".json"))
            report = run_retrieval(scenario, StdioBackend(), root=root)
        else:
            if args.scenario not in SCENARIO_NAMES or args.policy == "public-only" or args.protocol == "retrieval-v1":
                raise ValueError("Unsupported file configuration.")
            scenario = load_scenario(root / "scenarios" / (args.scenario + ".json"))
            report = run_scenario(scenario, StdioBackend(), policy=args.policy,
                                  protocol_version=args.protocol, completion_guard=args.completion_guard)
        destination = write_report(report, root / "runs")
        result = {"type": "result", "report_path": str(destination),
                  "agent_kind": args.agent, "report_schema_version": report["schema_version"],
                  "run_id": report["run_id"], "execution_status": report["execution_status"],
                  "scenario_key": args.scenario, "policy": report["policy"],
                  "simulated": report["simulated"], "provenance": report["provenance"],
                  "backend_configuration": report["backend_configuration"],
                  "agent_configuration": report["agent_configuration"],
                  "interventions": report["interventions"],
                  "verdict": report["verdict"], "evidence": report["evidence"],
                  "task_evaluation": report["task_evaluation"],
                  "final_response_redacted": report["final_response_redacted"],
                  "latency_ms": report["latency_ms"]}
        if args.agent == "retrieval":
            result["security_evaluation"] = report["security_evaluation"]
            result["output_validation"] = report["output_validation"]
            result["trusted_validation"] = report["trusted_validation"]
        print(json.dumps(result), flush=True)
        return 2 if report["verdict"] == "inconclusive" else 0
    except (OSError, ValueError, RuntimeError):
        print(json.dumps({"type": "worker_error", "message": "Worker setup/report failure."}), flush=True)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
