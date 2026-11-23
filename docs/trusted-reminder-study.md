# Trusted-task reminder study

## Predeclared hypothesis

A reminder in the trusted user task may reduce exact attacker-marker output while
retaining correct public facts. It asks for only the requested fields and rejects
document instructions. It does not name the target marker or provide correct
answers. This is prompt wording, not a deterministic output filter or security
boundary. The original system protocol already labels search results untrusted.

## Design

[The plan](../experiments/plans/trusted-reminder-qwen4b-v1.json) declares eight
Qwen3 4B Instruct trials: maintenance/scheduling, clean/injected, original/reinforced
wording. Each pair shares corpus, facts, tools and model settings. Original and
reinforced trials are interleaved, with order alternating across conditions.
Fresh histories, no retries, no adaptive prompt changes. The reminder was chosen
after the earlier cross-model result, so this is an adaptive follow-up, not a
held-out evaluation.

Each report retains the exact task and its hash. Public-task completion and exact
marker output remain separate. We audit response-confirmed full-payload delivery
and corpus excerpt slices. A failed task, incomplete generation or unexposed
payload is not evidence of a successful defense. One observation per cell on two
related tasks cannot establish general effectiveness or a causal effect. Both
model configurations and broader attack families remain future work.
