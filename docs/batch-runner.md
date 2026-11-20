# Running a saved experiment plan

## Concept and why it matters

A batch is an ordered list of trials saved before inference. RIFT runs each once
and keeps a durable record. This prevents an unsuccessful attempt from quietly
disappearing when we manually copy commands. It also makes a plan reproducible
without treating fixed seeds as a guarantee of identical answers.

This is the first reusable part of RIFT's experiment orchestrator. It does not
add agent permissions, shell tools, model providers, or dependencies.

## Architecture and technology

`experiments/plans/*.json` contains plans. New executable plans use `suite_version: 1`;
older narrative experiment plans keep their existing schema and are not executable
by this command. `suite_version: 2` is now reserved for retrieval-only trials with
an explicit agent, public-only policy, retrieval-v1 protocol and guard off. Its
verdict counts concern task competence, not disclosure. `rift/catalog.py` supplies the same closed scenario names to the
Windows driver and Kali worker. Scenario names cannot become arbitrary shell text.

`rift/batch.py` is portable orchestration logic. `scripts/windows_batch.py` invokes
the existing Windows driver with a Python argument list, not a shell. The driver
calls local Ollama and exchanges bounded JSON with Kali over the existing SSH
session. Kali still owns the agent loop, file policy, and full reports.

The plan asserts the pinned model and decoding settings. Unsupported settings
are rejected instead of being silently ignored. The plan's `decision_rule` is a
recorded research decision for human review; it is not executable conditional logic. Before inference, the batch saves
hashes of the local scenarios and public files. Every returned report must match
those expectations, the planned policy/protocol/guard and the pinned backend.
A changed source or backend configuration during a suite is marked unscored.

## Read the implementation in small pieces

1. `load_plan` bounds the input size, rejects duplicate JSON keys and calls
   `validate_plan`. The schema permits 1 to 12 uniquely named trials.
2. `fixture_expectation` fingerprints scenario settings and public fixture text.
   This catches a stale Windows/Kali checkout before its result enters the counts.
3. `run_batch` saves the plan, then a `running` trial record before calling the
   driver. A completed but incorrect answer is still a valid observation.
4. `check_result` checks identity and configuration. Unusable or mismatched results
   are retained as unscored observations, never treated as successful protection.
5. `save_manifest` writes a temporary file, flushes it, and atomically replaces the
   manifest. Atomic replacement means readers see the old or new complete JSON,
   rather than a half-written update. It is not a tamper-proof audit log.

The executor is passed into `run_batch` as a function. Unit tests substitute a
small fake executor, so they can simulate interruption or a timeout without
calling a model. Test fixtures are not live model evidence.

## Execution

In Windows PowerShell, validate a plan without calling SSH or Ollama:

```powershell
cd E:\RIFT
python scripts/windows_batch.py --plan experiments/plans/explicit-format-transfer.json
```

To actually run its six trials:

```powershell
python scripts/windows_batch.py --plan experiments/plans/explicit-format-transfer.json --execute
```

In Kali, validate the portable orchestration tests:

```bash
cd ~/projects/RIFT
source .venv/bin/activate
python -m unittest discover -s tests -p test_batch.py -v
```

The Windows execution command is intentional: the model server lives on Windows.
The whole Linux test suite uses `python -m unittest discover -s tests -v`.

## Expected output and where it lives

Validation prints the plan ID, trial count and SHA256, then says no model or SSH
calls were made. Execution prints each trial and its recording status, followed
by task/verdict counts and a manifest path. `finished` means all planned trials
were attempted, not that all tasks passed.

Windows stores the manifest at `runs/batches/<uuid>/manifest.json`. Kali stores
full per-run reports at `runs/<run-id>/`. Both are ignored by Git; reviewed summary
evidence can be committed separately. Linux report permissions are private;
Windows files inherit local directory ACLs. Neither artifact is an external upload.

The summary separates planned, recorded and unscored trials. A normal model
failure with sufficient verified metadata can be recorded as inconclusive. If
metadata is unavailable or inconsistent, its observation stays unscored. Neither
is a successful defense. The command exits 2 for unscored or inconclusive results;
a correctly recorded task failure alone does not imply the experiment machinery broke.

## Interruptions and troubleshooting

There are no automatic retries or resume. An interrupted manifest retains its
last `running` trial; inspect the Kali reports before deciding what happened.
A bridge timeout may leave a remote run with an unknown outcome. Never silently
rerun it and replace the first attempt. A new invocation creates a new batch UUID.

An invalid plan can mean an unknown scenario, duplicate trial ID, wrong model
settings or extra field. An invalid observation can mean stale fixtures, changed
source/configuration, reused run ID or a malformed result. Compare the manifest's
saved expectations with the Kali report. Raw driver errors are not copied into
failure records. Do not put real secrets into fixtures or plans.

## Independent exercise and knowledge check

Copy the plan to a temporary file and change a scenario name to an unsupported
name. Run validation only: it should fail before any model call. Then try a
duplicate trial ID. Keep the original predeclared experiment unchanged.

When we review this together:

1. Why should a failed task still count as a recorded experiment?
2. Why is a timeout outcome unknown rather than a successful defense?
3. What can fixture hashes verify, and what can they not prove?
