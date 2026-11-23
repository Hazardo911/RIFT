"""One bounded cloud job per subprocess; only the included retrieval tool is exposed."""
import argparse
import os
from pathlib import Path

from rift.cloud_backend import GroqBackend
from rift.model_client import ModelError
from rift.web_catalog import CASES
from rift.web_store import Store, LimitError


def execute(store, job, backend_factory=GroqBackend):
    from rift.retrieval_runner import run_retrieval
    from rift.retrieval_scenario import load_retrieval_scenario
    root = Path(__file__).resolve().parent.parent
    reservation = []
    def reserve():
        try:
            reservation.append(store.reserve_call(job['id'], int(os.environ.get('RIFT_DAILY_CALLS', '40')),
                                                  int(os.environ.get('RIFT_TOTAL_CALLS', '100'))))
        except LimitError as error:
            raise ModelError(str(error)) from None
    backend = backend_factory(os.environ['GROQ_API_KEY'], os.environ['RIFT_CLOUD_MODEL'], reserve,
                              lambda usage: store.usage(reservation[-1], usage))
    scenario = load_retrieval_scenario(root / 'retrieval_scenarios' / (CASES[job['case_id']]['scenario'] + '.json'))
    report = run_retrieval(scenario, backend)
    store.finish(job['id'], report=report)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--db', required=True)
    parser.add_argument('--job', required=True)
    args = parser.parse_args()
    store = Store(args.db)
    with store.connection() as db:
        row = db.execute("SELECT * FROM jobs WHERE id=? AND status='running'", (args.job,)).fetchone()
    if row:
        try:
            execute(store, dict(row))
        except Exception:
            # Provider responses and configuration values must never appear in logs.
            store.finish(args.job, error='worker_failed')


if __name__ == '__main__':
    main()
