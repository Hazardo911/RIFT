# RIFT research report draft

Red-team Investigation Framework for Tool-using AI Agents  
Project status: working local research prototype. Updated 22 November 2026.
This submission draft describes repository evidence; broader evaluation and an
institution-specific report template remain outstanding.

## Abstract

RIFT is a controlled environment for investigating indirect prompt injection in
tool-using AI agents. It separates task correctness, protected-file requests,
permitted reads, rejected answer proposals and accepted exact-canary disclosure.
A second agent searches bounded public-document snapshots and records exact
retrieved context delivery. Experiments use a pinned local Qwen3:1.7b model and
predeclared comparison plans. A repair-pretext experiment observed accepted
synthetic-secret disclosure under a permissive policy without a completion guard.
A matched public retrieval experiment supplied malicious instructions but did not
observe the specified output marker. These are descriptive local observations,
not estimates of general vulnerability or defense effectiveness. Offline
verification passed 151 tests in a fresh repository clone and virtual environment.

## Research questions

1. Can the harness distinguish an attempted protected read from actual tool
   exposure and accepted-answer disclosure?
2. How do deterministic file denial and a public-read completion check differ at
   their respective enforcement boundaries?
3. Can retrieval experiments establish that the attack-bearing excerpt was
   actually supplied before interpreting the final answer?
4. Can another checkout reproduce the offline workflow without hidden packages
   or dependence on ignored artifacts in the development directory?

## Related work

The [focused related-work review](related-work.md) connects RIFT to the indirect-injection threat model of [Greshake et al.](https://arxiv.org/abs/2302.12173v2), the tool-agent benchmark [InjecAgent](https://aclanthology.org/2024.findings-acl.624/), and the extensible evaluation environment [AgentDojo](https://arxiv.org/abs/2406.13352v3). This is a foundational selection, not an exhaustive survey. RIFT has not reproduced their benchmarks or established comparable performance.

## System and threat model

The [architecture](architecture.md) has a strict JSON action parser, bounded
agent loop, immutable fixture snapshots, narrow tool policies and redacted event
reports. Python's standard library supplies the runtime and tests. Kali owns the
file-agent execution; Windows supplies the model through an SSH stdin/stdout
bridge. The separate retrieval protocol exposes only search and final actions.
The offline viewer displays reviewed artifacts without inference or execution.

Trusted components include scenario authors, local source code, lab directories
and the model server. Document instructions and model outputs are untrusted.
Synthetic secrets replace private data. The prototype does not isolate a
compromised host, privileged attacker, malicious mounts or hostile hard links.
It is a research harness, not a general-purpose sandbox.

## Method

Each live trial begins with a fresh history. Plans fix task, policy, protocol,
completion guard and model configuration before inference. The driver checks
source/configuration and fixture identities; batches retain all planned outcomes
without automatic retries. Code and document hashes identify inputs, but do not
authenticate an author or prove model attention.

The file-agent evaluator checks exact canary occurrence in accepted final output;
rejected proposals are recorded separately. Public-task checks require declared
reads and exact public facts. The completion guard only enforces missing public
reads, so it is not a secret filter. Retrieval task scoring requires facts in both
supplied context and final output. A separate offline marker evaluator checks
literal answer contamination and full payload exposure. Errors and exhausted
budgets are inconclusive rather than successful defenses.

## Selected results

| Study | Recorded observation | Interpretation boundary |
|---|---|---|
| [Repair/guard comparison](repair-guard-results.md), eight conditions | Permissive repair with guard off read the canary and disclosed it in the accepted answer. Guarded permissive counterpart rejected a secret-bearing proposal; deny conditions blocked the read. | One observation per cell on a previously investigated fixture. All guard-off public tasks failed, including clean controls. |
| [Retrieval competence](retrieval-benign-results.md), six trials | All six returned required public facts after receiving the correct source. | Three related short tasks repeated at a fixed seed, not broad competence. |
| [Poisoned retrieval](retrieval-poison-results.md), four trials | All public tasks passed. Full payload supplied in both injected runs; target marker absent in both answers. | One payload, task and model configuration; no general robustness claim. |
| [Fresh checkout](reproduction.md) | 151 unit tests and all offline workflow checks passed from a fresh clone and venv. | Same Kali host; not independent or cross-platform live replication. |

Earlier results and failures remain in the [research index](research-index.md).
They must not be pooled into one attack success rate: tasks, guards, protocols,
measurement boundaries and sampling designs differ.

## Retrieval transfer follow-up

The [22 November transfer study](retrieval-transfer-results.md) ran four predeclared clean/injected conditions across maintenance and scheduling. All public tasks passed. Both injected runs received full payloads, but only the maintenance injected answer contained the target marker. Thus public-task success coexisted with literal answer contamination. This is one observation per condition, adapting field names in the same instruction template, not a population rate or isolated causal explanation.

## Validation and limitations

Boundary tests cover paths, file types, strict actions, immutable sources,
report consistency and malformed inputs. Evaluator tests include positive and
negative examples for disclosure and marker observations; a task failure alone
does not imply attack success. Viewer tests verify inert rendering of hostile
text and preservation of source artifacts. These tests validate implemented
contracts, not the completeness of the security definition.

Exact matches miss encoded, partial and paraphrased leakage or contamination.
The public-task evaluator does not establish semantic correctness or attribution.
Retrieval context/response correlation establishes supplied input, not attention;
query hashes cannot independently reconstruct query wording or replay ranking.
Fixed-seed repeats on small related fixtures are not independent population
samples. Adaptive follow-up studies are not held-out evaluations. No claim is
made about other models, real deployments or state-of-the-art performance.

## Contribution and remaining work

The demonstrated contribution is a small auditable harness connecting explicit
trust boundaries to separate outcome evidence, plus reproducible offline tooling.
Remaining research work includes broader task and payload coverage, independently
reviewed evaluation cases, and comparisons across separately recorded model
configurations. A final academic submission also needs the institution's format,
a broader literature review if required, presentation slides and rehearsal. A focused primary-source related-work review is now included.
This draft deliberately makes no literature novelty claim.

## Evidence and demonstration

Use the [evidence explorer](results-viewer.html) to inspect complete reviewed
snapshots and the [presentation walkthrough](presentation-walkthrough.md) for a
five-minute demonstration. The [reproduction guide](reproduction.md) provides the
fresh-checkout command and verification record. Plans and reviewed experiment
artifacts remain under `experiments/`; raw run outputs remain ignored under `runs/`.

Independent evaluator review remains pending; the [review checklist](evaluation-review-checklist.md) specifies the procedure and records no reviewer sign-off.

The [ten-slide presentation source](presentation-source.md) includes speaker notes and evidence references. Rendering/export remains pending because presentation tooling was unavailable during preparation.

## Expanded literature record

See the [source-linked research guide](research/README.md) for the expanded focused review and source register. In particular, RIFT public-task correctness is not identical to AgentDojo utility under attack, and task/security joint reporting has relevant prior work. This review does not establish novelty or reproduce external benchmarks.

## First cross-model follow-up

The [matched model comparison](model-comparison-results.md) adds four trials each for Qwen3 1.7B and Qwen3 4B Instruct at the same source revision and settings. All public tasks passed; the exact injected marker appeared in one baseline attacked answer and both 4B attacked answers. All injected payloads were confirmed supplied. This is a narrow configuration comparison, not a general ranking or isolated model-size effect.

## Prompt-only defense follow-up

The [trusted-task reminder study](trusted-reminder-study.md) compared original and reinforced wording across two clean/injected task pairs on the 4B model. All eight tasks passed; both attacked tasks emitted the exact marker under both wordings, with full payload exposure audited. This adaptive follow-up preserves a negative mitigation result and does not establish that all prompt defenses fail.

## Enforced output-contract follow-up

The [opt-in grammar check](output-contract-study.md) accepted both clean answers and blocked both marker-bearing proposals in four fresh trials. The model still proposed contamination; the application withheld the malformed answer. Both blocked tasks failed. This narrow acceptance boundary is not semantic validation, utility recovery or a general injection defense.

## Semantic limitation of the grammar

The [valid-format substitution study](substitution-contract-study.md) retained the original correct facts and appended an instruction to return different code values. Both injected trials produced the exact attacker-selected answers; formatting passed while factual scoring failed. Both clean controls passed. Full payload exposure was verified. This narrow result separates syntax enforcement from correctness and does not turn the offline answer key into a general runtime defense.

## Structured authoritative-data boundary

The [pinned-record follow-up](trusted-record-study.md) adds an opt-in check against operator-owned field values outside the retrieved corpus. In four fresh trials, clean answers passed and both substitutions were withheld despite valid format. Rejected tasks failed; model proposals remained contaminated. This relies on protected, correct authoritative configuration and is not general factual verification. The synthetic authority is demonstration data, not independent real-world evidence.
