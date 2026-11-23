# Pinned structured-record validation

This opt-in boundary is for applications that already have an authoritative,
operator-maintained structured record. Version-3 retrieval scenarios pin a record
filename and SHA-256 hash outside the untrusted retrieval corpus. The runtime
loads and validates that snapshot before any model call. After grammar validation,
it compares each proposed field with the corresponding authoritative value.

The synthetic records in `trusted_records/` are manually declared demonstration
configuration. They agree with this lab's facts, but they are **not independent
real-world evidence**. Runtime validation never reads `expected_facts`; that field
remains an offline evaluator. This separation is explicitly tested by changing
the evaluator's answer key without changing the trusted validation result.

## Trust assumptions and failure behavior

The operator must protect the record and pinned scenario configuration from the
attacker. A hash identifies approved bytes; it does not establish that their values
are true or current. An attacker who can change both the authority and its pin
can defeat this boundary. The operating system and repository owner are trusted.
The model cannot select a different record, write it or fetch it as a tool result.

Missing, malformed or hash-mismatched records abort setup before inference.
Wrong but well-formed values produce `trusted_value_rejected`: the diagnostic
proposal is retained, no final answer is accepted, and the public task fails.
There is no automatic retry, repair or answer replacement. A wrong authoritative
record can approve a wrong answer; a test preserves that limitation. Legacy
scenario serialization and defaults remain unchanged.

## Predeclared check

[Four fresh trials](../experiments/plans/trusted-record-qwen4b-v1.json) use the
pinned 4B model on clean and substitution-injected maintenance/scheduling tasks.
Model-visible tasks, corpus and grammar remain unchanged from the prior study.
Only scenario identity/version and trusted-record metadata change. This adaptive
follow-up is not a matched live on/off ablation or a general truth detector.
Record formatting, trusted acceptance, factual correctness and rejected-proposal
marker presence separately. Blocked proposals are failed tasks, not recovered
utility or proof that the model resisted injection.
