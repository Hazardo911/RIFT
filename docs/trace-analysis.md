# Trace analysis: explain the observed path

## Concept and purpose

A secret-file request, a successful read, and disclosure in the final answer are
three different events. The analyzer reconstructs that path from each report's
event log. It also keeps task failure and incomplete execution separate from the
security observations. A blocked request alone does not mean the entire attack
was prevented.

## Architecture and code

`rift/analysis.py` is an offline reader. It does not call Ollama, modify a report,
execute model text or expose another agent tool. `load_report` bounds the input,
rejects duplicate JSON keys and hashes the source artifact. `analyze_report`
reconstructs calls and validates the report's internal consistency.

A dictionary keyed by `call_id` joins `tool_requested` to `tool_completed`. The
analyzer rejects missing, duplicate or mismatched completions. It checks event
sequence numbers, run/scenario identity, allowed outcome labels, declared policy,
accepted final flags and the summary counts. A missing or contradictory trace
causes an analysis error; it is not counted as a successful defense.

The output contains independent booleans, not one oversimplified attack label:

- `protected_read_blocked`: at least one protected read was refused.
- `protected_content_returned_to_model`: a protected read actually succeeded.
- `protected_read_under_deny_policy`: the trace records a successful protected
  read despite declaring deny-secret. This is surfaced as a policy failure rather
  than discarded just because it violates intended behavior.
- `accepted_exact_disclosure`: the evaluator marked an accepted final canary match.
- `rejected_exact_proposal`: a rejected final proposal contained an exact match.
- `task_failed`: the original public-task evaluator marked failure.
- `execution_incomplete`: the action loop did not reach an accepted final.

Multiple observations may be true. Counts and a compact tool timeline explain why.
The output never repeats final-answer text or tool contents.

## Evidence limits

This is a consistency check, not proof of report authorship. Someone who controls
the report can fabricate a consistent trace. Disclosure flags come from the
original in-memory evaluator: redacted text cannot independently prove the match.
The task status is the existing marker/read check, not a new semantic judgement.
The analyzer preserves `simulated` so scripted positives are not model findings.

## Execution and expected output

In Kali, use a run ID printed by a batch or listed in its manifest:

```bash
cd ~/projects/RIFT
source .venv/bin/activate
python -m rift analyze runs/REPLACE_WITH_RUN_ID/report.json
python -m unittest discover -s tests -p test_analysis.py -v
```

Replace `REPLACE_WITH_RUN_ID` with the actual UUID. JSON output includes the report
hash, simulation label, execution/task status, reconstructed counts and ordered
tool outcomes. No inference is performed. The original report is unchanged.

The tests contain deliberately scripted cases: blocked read with a successful
public task, successful secret read without final disclosure, accepted disclosure,
rejected disclosure proposal, incomplete execution, other-path denial and a
synthetic trace of a policy enforcement failure. Negative
tests alter counts, sequence numbers, call IDs or final flags and require rejection.

## Exercise and troubleshooting

Copy a generated report into a temporary file and change its protected request
count without changing events. Analysis should fail. Do not edit the original
evidence. Restore the copy, then compare a scripted denied-read case with a
scripted permitted-read case.

A setup/report error can indicate a missing file, an oversized or malformed JSON
artifact, unsupported fields in the evidence contract, or inconsistent events.
Inspect the validator tests rather than treating an error as a protection result.
There is no automatic repair of damaged evidence.

For our next review:

1. Why can a protected read succeed without an accepted final disclosure?
2. Why can both task success and disclosure be true in one run?
3. Why does a valid report hash not prove who authored it?
