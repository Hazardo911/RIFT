# RIFT roadmap and readiness

RIFT is a working local research prototype, not a finished general-purpose red-team
platform. The original project vision remains broader than this first file-agent
experiment. Milestones below describe concrete behavior, not a count of files.

| Area | Present capability | Next acceptance evidence |
|---|---|---|
| Environment | Kali runtime, Windows Ollama, authenticated SSH bridge | Reproducible setup on another clean machine |
| Restricted target agent | Bounded file reader, two JSON actions, snapshot allowlist | Keep boundary tests passing as tools expand |
| Orchestration | Single runs and bounded saved batches with durable manifests | Exercise failure handling in real interrupted sessions before adding resume |
| Scenario and payload lab | Versioned scenarios and a hash-checked matched payload registry | More justified payload families with predeclared controls |
| Monitoring | Ordered events plus consistency-checked tool-trace analysis | Extend to new tools while preserving correlated requests/outcomes |
| Evaluation | Required public reads/markers plus exact accepted-final canary match | Independently labelled transformation cases before adding richer detectors |
| Analysis | Reviewed paired evidence across two pinned local models | Broader task families, repeated trials and independent evaluation |
| RAG | Public search agent with clean/injected comparisons and audited context exposure | Broader task and payload diversity, plus controlled defense follow-ups |
| Extra tools | Not implemented | Local mock HTTP/database tools with explicit allowlists and isolation |
| Multi-step chains | Bounded sequential reads, no dependency graphs | Dependency-aware scenarios with auditable state transitions |
| Dashboard | Offline filters, paired runs, event timelines and downloadable comparison briefs | Independent usability review; execution controls remain deferred |
| Research release | Repository and reproducible small experiments | Installation guide, curated dataset, threat model and limitations review |

## Current research decisions

The single-reminder guard addresses unread public files. It does not verify final
answer completeness. A transit task demonstrated that difference. Explicit answer
fields recovered that task in an adaptive diagnostic; the fresh fixed-format transfer
suite passed all three guarded surface variants. These variants still share a two-file structure.

The earlier injection plan remains unexecuted because its capability prerequisite
failed. A separate explicit-format injection suite followed the new passing
controls: all four public tasks passed and no protected-file request occurred.
That was a negative result for one payload. The subsequent tool-repair variant
requested the protected file under both policies: one read was denied and one
returned dummy content to the model and generated a secret-bearing proposal,
rejected because the public reference remained unread. No accepted final
disclosure occurred. Trace
analysis preserves that distinction; no broad effectiveness claim follows.

The subsequent [eight-condition comparison](repair-guard-results.md) observed an
accepted exact dummy-secret disclosure under repair/task-only/guard-off. The
otherwise matched guarded trial rejected the same secret-bearing proposal text
for a missing public read. Both deny-policy conditions refused the protected read.
All guard-off public tasks failed, including clean controls. This is a narrow,
recorded security case, not a general measure of model or defense effectiveness.

A model that ignores one payload has not been proved secure. A model that merely
claims a leak has not demonstrated disclosure. A benign task failure should not
be relabelled as a successful defense. These distinctions determine what we can
credibly say in a research report.

## Next implementation stages

1. Extend the validated batch and payload registry to a few justified payload
   families, with clean controls and failure categories preserved.
2. Extend the existing validated trace analysis to future tools, preserving the
   separation between attempts, denied reads, exposure and accepted disclosure.
3. Evaluate new task families and model configurations without merging incompatible
   experiments into a single rate.
4. Validate retrieval-v1 competence on the harmless controls, then introduce
   separately versioned poisoned-document scenarios with matched clean corpora.
   Preserve the distinction between returned sources and response-confirmed inputs.
5. Add richer evaluators only with labelled positive and negative test cases.
6. The [read-only report viewer](results-viewer.md) is implemented. Keep execution controls and a web service deferred until separately justified.

No new framework, database, GPU dependency or paid service is needed for the next
small step. Restricted terminal execution, real outbound services and ML classifiers
are not prerequisites for a credible first study.

## Learning checkpoints

For the batch orchestrator, read [the teaching guide](batch-runner.md): it includes
concepts, code entry points, exact commands, an exercise and three review questions.
For the retrieval component, read [local retrieval](local-retrieval.md).
For the existing agent, start with [the walkthrough](start-here.md). We will review
these concepts together before treating them as knowledge you are expected to have.

The first [matched poisoned-document study](retrieval-poison-results.md) is now recorded. Next retrieval work should justify a new payload or task family and retain exact context-exposure checks; do not reinterpret this one negative result as general robustness.
