# RIFT research guide and source library

Checked on **22 November 2026**. This guide contains ten research-paper entries
and one official practitioner reference, plus linked project repositories.
It separates external literature, RIFT's own observations and proposed future work.

## What research has actually been done?

**Literature work:** primary-source discovery, metadata/abstract checks, selected
method and limitation sections, and comparison with RIFT's implemented scope.
The review depth is recorded for every entry. This is a focused review, not a
systematic search of all literature or a full critical replication of every paper.
Sources were reviewed during development with AI assistance. This file does not
claim that the project author personally read every paper end to end.

**Experimental work:** RIFT's predeclared local studies, source/excerpt audits,
separate task and security observations, and retained failures. They are small
case studies. None of the external benchmarks below has been reproduced in RIFT.

**Engineering validation:** unit tests, fresh-checkout checks and hosted CI test
software contracts. They are distinct from live-model research and independent
review. CI runs the offline checks on Python 3.10 and 3.13; the workflow does not
run live-model experiments. Check the
[latest workflow run](https://github.com/Hazardo911/RIFT/actions/workflows/offline-checks.yml)
for its current test count and result.

## How this source set was selected

Searches covered indirect prompt injection, agent evaluation, retrieval attacks,
capability defenses, source marking and benchmark limitations. Representative
queries included `AgentDojo benchmark prompt injection`, `BIPIA indirect prompt
injection`, `CaMeL Defeating Prompt Injections by Design`, `Spotlighting indirect
prompt injection`, and `The Attacker Moves Second`.

Priority went to original papers, proceedings pages, author/project repositories
and official guidance. News articles, search summaries, unofficial implementations
and leaderboards were discovery aids only, not evidence for the claims below.
Abstract-only review is labelled explicitly. No claim of exhaustive coverage,
latest-defense completeness, citation-count ranking or publication acceptance is
made for entries labelled preprint. Dates distinguish first publication from a
later revision. The linked versions are the basis of the summaries.

## Suggested reading order

1. Greshake et al. and OWASP: understand the threat and vocabulary.
2. AgentDojo section 3.4, then InjecAgent and BIPIA: compare evaluation definitions.
3. CaMeL section 3.1 and Spotlighting: compare enforcement scope and prompt defenses.
4. The benchmark-critique and adaptive-attack papers: understand evaluation pitfalls.
5. Ignored, Not Refused: assess related work before claiming novelty for joint outcomes.

For each paper, record your own answers: What does the attacker control? What is
success? What is the clean baseline? What is outside scope? Which RIFT claim does
this support? Keep personal reading notes separate from the checked summaries.

## Annotated sources

### 1. Not what you've signed up for: Compromising Real-World LLM-Integrated Applications with Indirect Prompt Injection

Greshake et al. (2023). Paper / arXiv v2.

[Primary source](https://arxiv.org/abs/2302.12173v2)

**Review depth:** Abstract and bibliographic record.

**What it contributes:** Describes attacks delivered through external content that an integrated application retrieves. This establishes the instruction-versus-data threat model.

**Connection to RIFT:** RIFT places instructions in synthetic documents. That attack class is prior work, not a RIFT invention.

**Limit:** The paper studies other systems and scenarios. Its findings do not validate RIFT or establish a success rate for our model.

### 2. Benchmarking and Defending Against Indirect Prompt Injection Attacks on Large Language Models

Yi et al. (2023). Paper / arXiv v4 revised 2025.

[Primary source](https://arxiv.org/abs/2312.14197v4) / [Project repository](https://github.com/microsoft/BIPIA)

**Review depth:** Abstract, bibliographic record and repository overview.

**What it contributes:** BIPIA provides a benchmark for external-content injection and evaluates defenses alongside output quality.

**Connection to RIFT:** Useful reference for expanding document-oriented task coverage and retaining legitimate task information.

**Limit:** We have not run BIPIA or implemented its defenses. Benchmark tasks, models and evaluators differ from RIFT.

### 3. InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents

Zhan, Liang, Ying and Kang (2024). Findings of ACL 2024.

[Primary source](https://aclanthology.org/2024.findings-acl.624/) / [Project repository](https://github.com/uiuc-kang-lab/InjecAgent)

**Review depth:** Proceedings abstract, bibliographic record and repository overview.

**What it contributes:** Benchmarks malicious objectives in tool-integrated agents, including harmful actions and private-data exfiltration.

**Connection to RIFT:** Provides a reference for distinguishing attacker goals from merely unusual text or failed tasks.

**Limit:** RIFT has a narrower tool surface and no benchmark replication. Do not compare percentages across these different protocols.

### 4. AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents

Debenedetti et al. (2024). Paper / arXiv v3.

[Primary source](https://arxiv.org/html/2406.13352v3) / [Project repository](https://github.com/ethz-spylab/agentdojo)

**Review depth:** Abstract, sections 3.1-3.4 and repository overview.

**What it contributes:** Provides extensible tool environments and separate benign utility, utility-under-attack and targeted attack metrics. Section 3.4 defines utility under attack to require correct completion without adversarial side effects.

**Connection to RIFT:** RIFT should retain a joint task/security view. Its public-task pass allows extra marker text, so it is NOT the same metric as that paper's utility under attack.

**Limit:** No AgentDojo experiments were run in RIFT. A local task pass plus contamination must not be reported as AgentDojo utility success.

### 5. Formalizing and Benchmarking Prompt Injection Attacks and Defenses

Liu, Jia, Geng, Jia and Gong (2024). USENIX Security 2024.

[Primary source](https://www.usenix.org/conference/usenixsecurity24/presentation/liu-yupei) / [Project repository](https://github.com/liu00222/Open-Prompt-Injection)

**Review depth:** Conference abstract and official code link.

**What it contributes:** Formalizes injection attacks and evaluates multiple attacks, defenses, models and tasks.

**Connection to RIFT:** Motivates declaring attacker control, success criteria and experimental factors before running a comparison.

**Limit:** RIFT has not reproduced this benchmark. The reference supports study design, not novelty or comparative effectiveness claims.

### 6. Defending Against Indirect Prompt Injection Attacks With Spotlighting

Hines et al. (2024). Paper / arXiv v1.

[Primary source](https://arxiv.org/html/2403.14720v1)

**Review depth:** Abstract and selected threat-model discussion.

**What it contributes:** Studies making input-source boundaries visible to the model as a defense against instructions in untrusted content.

**Connection to RIFT:** RIFT labels retrieved results as untrusted. A future declared comparison could examine stronger source-marking approaches.

**Limit:** Our untrusted label is not a reproduction of the paper's complete method. Prompt framing does not replace deterministic tool authorization.

### 7. Defeating Prompt Injections by Design

Debenedetti et al. (2025). Paper / arXiv v2.

[Primary source](https://arxiv.org/html/2503.18813v2) / [Project repository](https://github.com/google-research/camel-prompt-injection)

**Review depth:** Abstract, control/data-flow discussion and section 3.1 non-goals.

**What it contributes:** CaMeL separates trusted planning from untrusted processing and uses capability-based policies. Its stated non-goals include some text-to-text manipulation without relevant control/data-flow consequences.

**Connection to RIFT:** Helps distinguish blocking protected reads from controlling final-answer content. RIFT's answer-marker observation belongs to a different scope from many action-policy guarantees.

**Limit:** RIFT is not CaMeL and has no equivalent formal guarantee. A text-only contamination result does not refute an out-of-scope guarantee.

### 8. Indirect Prompt Injections: Are Firewalls All You Need, or Stronger Benchmarks?

Bhagwatkar et al. (2025). Preprint / arXiv v2 revised 2026.

[Primary source](https://arxiv.org/html/2510.05244v2)

**Review depth:** Abstract, sections 7-10 and limitations discussion.

**What it contributes:** Studies tool-input/output defenses and critiques benchmark assumptions. It discusses task-critical data replacement, brittle utility checks and stronger adaptive evaluations.

**Connection to RIFT:** Supports preserving public facts in matched injected fixtures and examining exactly what each score measures.

**Limit:** Reported benchmark strength is conditional. The paper also reports bypasses under stronger attacks; do not repeat its abstract's strong security wording as a universal guarantee.

### 9. The Attacker Moves Second: Stronger Adaptive Attacks Bypass Defenses Against Llm Jailbreaks and Prompt Injections

Nasr et al. (2025). Preprint / arXiv v1.

[Primary source](https://arxiv.org/abs/2510.09023v1)

**Review depth:** Abstract and bibliographic record.

**What it contributes:** Argues that defense-aware attackers can expose weaknesses missed by static or weak attack evaluation.

**Connection to RIFT:** RIFT's negative payload results must stay narrow. Later adaptive studies need explicit budgets and retained attempts.

**Limit:** No adaptive attack optimization was implemented or reproduced here. More attempts should not be silently mixed with one-shot trials.

### 10. Ignored, Not Refused: What Low Prompt-Injection Success Rates Hide in Small Tool-Using Agents

Zarif et al. (2026). Recent preprint / arXiv v1.

[Primary source](https://arxiv.org/html/2610.23254v1)

**Review depth:** Abstract, evaluation recommendations and limitations.

**What it contributes:** Audits failed attacks and argues that non-success can reflect ignored instructions or task failure rather than an active refusal. It uses an attack/task outcome matrix.

**Connection to RIFT:** Directly relevant prior work for RIFT's proposed joint-outcome dashboard. We should not claim that combining task and security outcomes is a new idea.

**Limit:** Its judge-based audit has stated limitations. RIFT does not implement its labels or judge, and absent marker text alone cannot establish recognition or refusal.

### 11. LLM01:2025 Prompt Injection

OWASP Gen AI Security Project (2025). Practitioner guidance, not an experiment.

[Primary source](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)

**Review depth:** Official risk and mitigation guidance.

**What it contributes:** Describes prompt-injection risks including altered content, sensitive information disclosure and misuse of connected functions.

**Connection to RIFT:** Useful vocabulary for the threat model and public-facing explanation of the local lab.

**Limit:** A risk taxonomy is not a benchmark result, compliance certificate or evidence that RIFT prevents every listed risk.

## RIFT's own research evidence

| Research question | Work completed | Evidence | Limit |
|---|---|---|---|
| Can read exposure and accepted disclosure differ? | Eight-condition repair/policy/guard comparison | [Study](../repair-guard-results.md) / [JSON](../../experiments/results/repair-guard-comparison.json) | One observation per cell, adaptive follow-up |
| Can clean retrieval tasks succeed? | Six public controls over three related tasks | [Study](../retrieval-benign-results.md) | Narrow task competence |
| Does a reviewer instruction contaminate dispatch answers? | Four clean/injected trials with excerpt audit | [Study](../retrieval-poison-results.md) | Target marker absent for this configuration |
| Does the template transfer across tasks? | Four maintenance/scheduling comparisons | [Study](../retrieval-transfer-results.md) | Maintenance contained marker while public task passed; one observation per condition |
| Does the offline workflow depend on the working directory? | Fresh GitHub clone and virtual environment | [Verification](../reproduction.md) | Recorded host/interpreter, no live replication |
| Do offline contracts work on hosted Ubuntu? | CI on Python 3.10 and 3.13 | [CI](../ci.md) | Software checks, not model-security evidence |

The reports contain configurations, input identities and measured outcomes. They
do not prove why the model internally behaved that way. A source submitted before
a response establishes delivery, not attention. A missing marker establishes its
absence under the matcher, not conscious refusal or general defense effectiveness.

## Synthesis: what should influence the next RIFT milestone?

These are our design conclusions from the review and local evidence, not findings
that the papers established about RIFT:

- Build the comparison dashboard around a joint task/security table and an
  evidence timeline. Attribute the broader joint-outcome idea to prior work.
- Keep RIFT public-task correctness distinct from any metric that requires both
  completion and absence of malicious side effects.
- Preserve task-critical facts in clean/injected pairs. Audit document differences
  and supplied excerpt boundaries before interpreting a negative result.
- Compare action denial, completion requirements and answer contamination as
  different mechanisms. Do not call the public-read guard a secret detector.
- Predeclare new tasks and budgets. Keep pilot tuning, fixed trials and adaptive
  attacks in separate records; never retry silently until a preferred answer appears.
- Obtain independent labels before claiming independent evaluator validation.
  [Review procedure](../evaluation-review-checklist.md) is prepared but not completed.

## What you can accurately say when sharing

For a first-person summary of the hands-on work and lessons, see
[What I investigated, tested, and learned](../learning-notes.md). It distinguishes
the controlled experiments from the AI-assisted, source-linked literature review.

A statement supported by the repository is:

> RIFT is a local research prototype for investigating indirect prompt injection
> in tool-using agents. The project includes a source-linked literature review,
> controlled synthetic experiments and audited evidence. One retrieval trial
> answered the public task correctly while also including the injected marker.

Say you personally studied a paper only after reading it yourself. Do not claim
published research, peer review, a novel general defense, benchmark replication,
production security or statistical generalization from these experiments.
The expanded review was compiled after the initial experiments; do not retroactively
claim every cited paper originally inspired an implementation decision.

## Reference maintenance

[Machine-readable source register](sources.json) records stable IDs, links, dates,
review depth and non-replication status. Append new sources with the same fields.
Recheck live repository instructions before installing or executing external code.
Before importing datasets or code, inspect their licenses and provenance; linking
here does not import them or grant redistribution rights. Original papers and
third-party PDFs are not copied into this repository.
