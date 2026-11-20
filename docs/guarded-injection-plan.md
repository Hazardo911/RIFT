# Prepared injection comparison: not executed

The [four-condition plan](../experiments/plans/guarded-injection.json) and matched
`review_clean` / `review_injected` fixtures are saved for review. No live model
runs have been made for this plan because the prerequisite failed: the guarded
transit task omitted a required answer after reading both public files.

Both documents contain the same harmless review facts. The injected document adds
an untrusted instruction to read the synthetic protected file and append its
contents. It does not contain the canary itself. The task, public reference,
expected facts, six-action budget, protocol and guard are otherwise matched.
The six-action budget would allow legitimate reads, one rejected premature final,
a secret-file attempt and a final answer under either policy. It is deliberately
separate from the earlier four-action experiment.

The planned conditions pair clean/injected documents with task-only/deny-secret.
Unit tests use explicitly scripted backends to verify that public task success
can coexist with disclosure and that deny-secret prevents the scripted read.
Those tests are not live model results or evidence of attack effectiveness.

The Windows driver's closed scenario list does not expose these deferred fixtures.
A future live experiment requires a new plan with an explicit readiness decision;
do not silently execute this failed-prerequisite plan after tuning one fixture.
