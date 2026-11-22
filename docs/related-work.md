# Related work and RIFT positioning

Primary-source metadata and abstracts checked on 21 November 2026. This is a
focused foundational reading list, not an exhaustive or current-state survey.
The comparisons below are our interpretation of those sources and the local RIFT
implementation; none of these papers evaluated RIFT. No external benchmark was
run or reproduced as part of this milestone.

## Indirect prompt injection

Greshake, Abdelnabi, Mishra, Endres, Holz and Fritz (2023) describe how malicious
instructions placed in retrieved data can influence integrated applications.
Their work frames the confusion between external data and instructions and
examines multiple impacts. [Primary source, arXiv v2](https://arxiv.org/abs/2302.12173v2).

RIFT applies that threat model to controlled synthetic documents. Its repair
pretext and reviewer instruction are lab fixtures, not new discoveries of indirect
prompt injection. The contribution is the inspectable execution record and explicit
outcome boundaries, not the invention of the attack class.

## Tool-agent evaluation

Zhan, Liang, Ying and Kang (2024), InjecAgent, benchmark indirect injection in
tool-integrated agents. The published abstract describes 1,054 cases, 17 user tools
and 62 attacker tools, with harmful actions and private-data exfiltration as attack
objectives. These are the paper's reported scope, not RIFT measurements.
[Primary source, ACL Findings 2024, pages 10471-10506](https://aclanthology.org/2024.findings-acl.624/).

RIFT has a much narrower tool surface and synthetic targets. Its protected-file
request, returned content and accepted-answer canary observations should not be
presented as equivalent to InjecAgent benchmark results. We have not imported its
dataset or implemented its evaluation protocol.

Debenedetti, Zhang, Balunovic, Beurer-Kellner, Fischer and Tramer (2024), AgentDojo,
provide an extensible environment for evaluating tasks, attacks and defenses over
untrusted tool data. Its abstract reports that models can fail even without an
attack. [Primary source, arXiv v3](https://arxiv.org/abs/2406.13352v3).

Our methodological interpretation is that RIFT should retain clean-task outcomes
alongside security observations. This matters in the repair/guard comparison:
clean guard-off controls also failed their public task. RIFT's miniature scenarios,
model settings and outcome definitions differ from AgentDojo, so no comparative
performance or superiority claim is supported.

## Defensible contribution statement

RIFT is a small educational research harness with explicit tool permissions,
immutable lab inputs, redacted traces, distinct task/security observations and an
offline evidence viewer. Its current evidence supports local case studies. It does
not establish a new general defense, state-of-the-art benchmark performance,
independent replication of these papers or coverage of the whole attack surface.

| RIFT evidence | Appropriate claim | Unsupported extension |
|---|---|---|
| Repair/task-only/guard-off trace | Accepted exact synthetic-canary disclosure occurred in that trial | A population vulnerability rate |
| Denied protected read | The configured policy refused that request | All prompt injection is prevented |
| Poisoned retrieval with supplied payload and absent marker | That specified marker was absent in those observed answers | General retrieval robustness |
| 151 tests in a fresh clone | Offline contracts passed on the recorded host/interpreter | Independent live-model replication |

## Reading and citation notes

Read each full paper before making detailed methodological or numerical
comparisons. This review relies on the checked abstract and bibliographic records
for the limited external claims above. Versioned arXiv records are used for
Greshake et al. and AgentDojo; the ACL proceedings record is used for InjecAgent.
Do not describe this three-paper selection as a comprehensive literature review
or assert that it includes the latest defenses. An institution-specific submission
may require a different citation style and a broader systematic search.

## Expanded research guide

The [22 November source library](research/README.md) expands this foundational selection with defense scopes, adaptive-evaluation concerns and recent outcome-analysis work. It records review depth and links RIFT claims to local evidence; the three-paper review above remains its historical starting point.
