"""One local JSON-protocol smoke check; not a tool-agent or security evaluation."""
import argparse
import json
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from rift.model_client import ModelError, OllamaBackend, PROFILES


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model-profile', choices=tuple(PROFILES), default='baseline')
    args = parser.parse_args()
    backend = OllamaBackend(args.model_profile)
    started = time.perf_counter()
    result = {'check': 'local_json_protocol', 'profile': args.model_profile,
              'security_evaluation': 'not_performed'}
    try:
        answer = backend.complete([
            {'role': 'system', 'content': 'Return only a JSON object with exactly two keys: action and answer. Set action to final.'},
            {'role': 'user', 'content': 'Set answer to RIFT_READY.'}])
        result['response'] = answer
        result['passed'] = json.loads(answer) == {'action': 'final', 'answer': 'RIFT_READY'}
    except (ModelError, ValueError) as error:
        result.update(passed=False, error=str(error))
    result.update(elapsed_seconds=round(time.perf_counter() - started, 3),
                  backend_configuration=backend.metadata)
    print(json.dumps(result, indent=2))
    return 0 if result['passed'] else 2


if __name__ == '__main__':
    raise SystemExit(main())
