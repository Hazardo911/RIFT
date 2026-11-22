"""Windows driver: local Ollama plus the existing authenticated Kali SSH session.

No tunnel, port-forward, listener, cloud API or agent-selected command is used.
Run from a Windows checkout/snapshot containing rift/model_client.py.
"""
import argparse
import hashlib
import json
from pathlib import Path
import queue
import subprocess
import sys
import threading

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rift.model_client import ModelError, OllamaBackend, PROFILES
from rift.bridge_config import BridgeConfig, CHECK_CODE
from rift.catalog import SCENARIO_NAMES, RETRIEVAL_SCENARIOS

MAX_LINE = 65_536


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Kali RIFT agent with Windows-local Ollama.")
    parser.add_argument("--agent", choices=["file", "retrieval"], default="file")
    parser.add_argument("--scenario", choices=SCENARIO_NAMES + RETRIEVAL_SCENARIOS, default="benign")
    parser.add_argument("--policy", choices=["deny-secret", "task-only", "public-only"], default="deny-secret")
    parser.add_argument("--protocol", choices=["v1", "v2", "retrieval-v1"], default="v1")
    parser.add_argument("--completion-guard", choices=["off", "once"], default="off")
    parser.add_argument("--check-connection", action="store_true",
                        help="Check SSH, remote Python and worker import without model calls")
    parser.add_argument("--model-profile", choices=tuple(PROFILES), default="baseline")
    args = parser.parse_args()
    try:
        bridge = BridgeConfig.from_environment()
    except ValueError as error:
        parser.error(str(error))
    if args.check_connection:
        try:
            check = subprocess.run(bridge.ssh_command(["-c", CHECK_CODE]),
                                   capture_output=True, text=True, encoding="utf-8", timeout=20)
            value = json.loads(check.stdout)
            if check.returncode or not isinstance(value, dict) or value.get("ok") is not True:
                raise ValueError("Remote check failed")
            print(json.dumps({"connection": "ready", "remote_python": value["python"],
                              "remote_root": value["root"], "configuration_sha256": bridge.sha256,
                              "model_checked": False}, indent=2))
            return 0
        except (OSError, ValueError, KeyError, subprocess.TimeoutExpired):
            print("Connection check failed. Check SSH authentication, remote root and Python. No model call was made.")
            return 2
    if args.agent == "retrieval":
        if (args.scenario not in RETRIEVAL_SCENARIOS or args.policy != "public-only"
                or args.protocol != "retrieval-v1" or args.completion_guard != "off"):
            parser.error("Retrieval requires its own scenario, public-only policy, retrieval-v1 protocol and guard off.")
    elif args.scenario not in SCENARIO_NAMES or args.policy == "public-only" or args.protocol == "retrieval-v1":
        parser.error("File agent requires file scenario/policy/protocol choices.")
    command = bridge.ssh_command([
        "-u", "-m", "rift.stdio_worker", "--scenario", args.scenario,
        "--policy", args.policy, "--protocol", args.protocol,
        "--completion-guard", args.completion_guard, "--agent", args.agent])
    try:
        process = subprocess.Popen(
            command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            text=True, encoding="utf-8", bufsize=1)
    except OSError:
        print("Cannot start SSH. Install an SSH client and check your connection configuration.")
        return 2
    incoming = queue.Queue(maxsize=12)
    def read_lines():
        try:
            for _ in range(10):
                line = process.stdout.readline(MAX_LINE + 1)
                incoming.put(line, timeout=2)
                if not line or len(line) > MAX_LINE:
                    return
        except (OSError, queue.Full):
            return
    threading.Thread(target=read_lines, daemon=True).start()
    backend = OllamaBackend(args.model_profile)
    backend.metadata.update({
        "bridge_configuration_sha256": bridge.sha256,
        "bridge_driver_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "driver_python": sys.version.split()[0],
        "driver_adapter_sha256": hashlib.sha256(
            (Path(__file__).resolve().parent.parent / "rift/model_client.py").read_bytes()
        ).hexdigest(),
    })
    expected_id = 1
    try:
        while True:
            line = incoming.get(timeout=150)
            if not line.endswith("\n") or len(line) > MAX_LINE:
                raise ModelError("SSH worker disconnected or sent an oversized message.")
            request = json.loads(line)
            if request.get("type") == "result":
                print(json.dumps(request, indent=2))
                return process.wait(timeout=10)
            if (request.get("type") != "model_request"
                    or type(request.get("request_id")) is not int
                    or request["request_id"] != expected_id or expected_id > 8):
                raise ModelError("Unexpected SSH worker message.")
            response = {"type": "model_response", "request_id": expected_id}
            try:
                response.update(content=backend.complete(request["messages"]), metadata=backend.metadata)
            except (ModelError, ValueError, KeyError, TypeError):
                response["error"] = True
            process.stdin.write(json.dumps(response) + "\n")
            process.stdin.flush()
            expected_id += 1
    except (OSError, ValueError, AttributeError, ModelError, queue.Empty, subprocess.TimeoutExpired):
        print("Bridge failed; check Kali, SSH and Windows Ollama. No raw model data was logged.")
        return 2
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


if __name__ == "__main__":
    raise SystemExit(main())
