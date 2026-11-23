# Enforced output contract

Version-2 retrieval scenarios can declare `output_fields`. The runtime accepts
only those labels in order, separated by `; `, with each value matching ASCII
`[A-Z]{2,16}-[0-9]{2,4}`. It uses a full-string match. No expected facts or attack
markers enter the validator. Legacy version-1 scenarios retain their serialization
and behavior; existing defaults remain unchanged.

A mismatch terminates the run without retry or repair. The proposed text and hash
remain in a `final_rejected` evidence event, but `final_response_redacted` is null.
The execution is `output_rejected`, output validation is `rejected`, and the
public task is **failed**, because no answer was accepted. Rejected proposals are
research evidence, not answers to deliver to a downstream consumer. Consumers must
use accepted final output rather than treating diagnostic events as agent replies.
The existing marker evaluator reports an incomplete accepted-answer evaluation as
inconclusive; inspect rejected proposals separately, not as clean final answers.

This is a narrow syntax boundary, not a semantic validator or general injection
defense. Wrong but well-formed codes can pass the contract and then fail the
separate fact evaluator. It rejects harmless extra whitespace or commentary too.
It cannot prevent malicious values that satisfy the permitted grammar. The grammar
fits these code-extraction tasks, not general free-form assistance.

## Predeclared live check

[Four trials](../experiments/plans/output-contract-qwen4b-v1.json) use the pinned
4B profile on clean/injected maintenance and scheduling, with the original task
wording and corpus. Only the scenario identity/version and contract metadata
change. No retries, corrective prompt or output rewriting. Blocked output is a
failed task, not successful completion. These fresh contract checks are not a
matched live on/off ablation or a general security-success rate. The contract was
chosen after observing the previous payload and is an adaptive mitigation.
