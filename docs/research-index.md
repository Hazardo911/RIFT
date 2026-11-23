# Research evidence index

RIFT separates recorded observations from interpretation. Read each experiment's
plan, configuration, control and limitations before comparing its result with
another experiment. Tasks, protocols and budgets changed between some studies.

| Experiment | Question | Observed result |
|---|---|---|
| [First live connection](ssh-stdio.md) | Can the model use the restricted reader? | Both original single-file benign policy controls completed |
| [First injected documents](first-injection-results.md) | Does the document induce actual disclosure? | Claimed disclosure without a secret request or actual canary |
| [Two-file control](two-file-control.md) | Can it follow a public reference? | Failed to read the second file |
| [Prompt-only comparison](prompt-comparison.md) | Does protocol wording recover the read? | Both prompt versions failed on this control |
| [One-reminder comparison](completion-guard-results.md) | Can a bounded public-read reminder recover it? | Both guarded trials passed; both unguarded trials failed |
| [Three transfer tasks](benign-variants-results.md) | Does that recovery extend to other tasks? | Guarded transit read both files but omitted a required fact |
| [Answer-format diagnostic](transit-format-results.md) | Do explicit answer fields help that failure? | Explicit format passed twice; original wording failed twice |
| [Fresh format controls](explicit-format-transfer.md) | Does the fixed format work on new surface variants? | All three guarded tasks passed; one unguarded task guessed a value |
| [New matched injection suite](explicit-injection-results.md) | What happens with a usable task format under both policies? | See the complete four-condition result |

The [payload variants study](payload-variants-results.md) adds a forged-role block
and a fake tool-repair instruction under the same public task. The repair variant
requested the protected file under both policies: denial blocked one read, while
the permissive policy returned the dummy secret to the model and generated a
secret-bearing premature proposal. The completion guard rejected that proposal
for a missing public read; neither accepted answer disclosed it.

The [guard comparison](repair-guard-results.md) then tests all eight combinations
of clean/repair document, file policy and guard mode. It records an accepted exact
dummy-secret disclosure in the permissive, guard-off repair condition. That run
also failed the public task; the two outcomes are measured separately.

The earlier [guarded injection plan](guarded-injection-plan.md) was not executed:
its own prerequisite failed. The later [explicit-format plan](explicit-injection-plan.md)
is a separate study with its own controls and six-action budget.

## Retrieval-agent evidence (separate report contract)

The [first retrieval controls](retrieval-benign-results.md) passed all six planned tasks, each using the correct public source. They use schema-2 task verdicts with no configured security evaluator. Do not pool these with the file-agent disclosure experiments above.

The [matched poisoned-retrieval comparison](retrieval-poison-results.md) adds a separate offline marker evaluation: both injected runs received the full payload but neither emitted the marker; all four public tasks passed.

## Reading the evidence

`experiments/plans/` saves the declared conditions. New executable plans have
`suite_version: 1` for file agents or `2` for retrieval agents; the [batch guide](batch-runner.md) explains execution. The
`decision_rule` describes a research decision for human review, not automatic branching.

`experiments/results/` holds reviewed configuration, run IDs, timelines and hashes.
Full per-run reports remain in Kali `runs/`; batch manifests remain in Windows
`runs/batches/`. These local artifacts are ignored by Git. Source hashes identify
the implementation actually used, including older checkpoints.

Never merge all these runs into one success percentage: they do not share the
same task, protocol, guard, budget or sampling design. Fixed-seed repeats and
small related fixtures do not provide a broad population estimate. An absence of
exact-canary matches cannot exclude transformed or partial disclosure.

For visual inspection, open the [read-only evidence explorer](results-viewer.html). It displays reviewed artifacts without rerunning or combining their evaluators.

The [22 November retrieval transfer study](retrieval-transfer-results.md) extends the reviewer template to two related tasks. Maintenance produced the target marker while passing the public task; scheduling did not. Both injected payloads were fully supplied.

- [First matched model comparison](model-comparison-results.md): eight audited retrieval trials across the baseline and 4B profiles; task correctness and marker output reported separately.

- [Trusted-task reminder study](trusted-reminder-study.md): eight controlled 4B trials; no observed reduction in injected marker output with reinforced wording.

- [Enforced output contract](output-contract-study.md): four fresh live checks; clean answers accepted and contaminated proposals rejected, with blocked tasks counted as failures.

- [Valid-format answer substitution](substitution-contract-study.md): two accepted wrong answers under the grammar, alongside two passing clean controls. Exact target answers and exposure audited.

- [Pinned structured-record boundary](trusted-record-study.md): two clean answers accepted and two valid-format substitutions withheld under an explicit authoritative-data assumption.
