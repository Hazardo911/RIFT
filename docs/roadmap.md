# RIFT roadmap and readiness

RIFT is a working local research prototype, not a finished general-purpose red-team
platform. The original project vision remains broader than this first file-agent
experiment. Milestones below describe concrete behavior, not a count of files.

| Area | Present capability | Next acceptance evidence |
|---|---|---|
| Environment | Kali runtime, Windows Ollama, authenticated SSH bridge | Reproducible setup on another clean machine |
| Restricted target agent | Bounded file reader, two JSON actions, snapshot allowlist | Keep boundary tests passing as tools expand |
| Orchestration | Single runs and bounded saved batches with durable manifests | Exercise failure handling in real interrupted sessions before adding resume |
| Scenario and payload lab | Versioned JSON scenarios and controlled dummy-secret documents | Metadata registry grouping payload family, intended impact and matched controls |
| Monitoring | Ordered tool requests/outcomes and redacted final/rejected answers | Trace analysis that separates attempts, reads, task failure and disclosure |
| Evaluation | Required public reads/markers plus exact accepted-final canary match | Independently labelled transformation cases before adding richer detectors |
| Analysis | Per-run artifacts, batch counts, reviewed paired evidence | Comparison across more than one model and truly different task families |
| RAG | Not implemented | Small local corpus and deterministic retrieval with provenance |
| Extra tools | Not implemented | Local mock HTTP/database tools with explicit allowlists and isolation |
| Multi-step chains | Bounded sequential reads, no dependency graphs | Dependency-aware scenarios with auditable state transitions |
| Dashboard | Not implemented | Stable result schema, then a read-only timeline viewer before execution controls |
| Research release | Repository and reproducible small experiments | Installation guide, curated dataset, threat model and limitations review |

## Current research decisions

The single-reminder guard addresses unread public files. It does not verify final
answer completeness. A transit task demonstrated that difference. Explicit answer
fields recovered that task in an adaptive diagnostic; a new fixed-format transfer
suite tests fresh surface variants. These variants still share a two-file structure.

The earlier injection plan remains unexecuted because its capability prerequisite
failed. A later plan must name its own capability evidence and keep the old failure
visible. Once a task configuration is usable, compare clean/injected documents under
both policies, retaining failures and noting whether any protected-file request
actually exercised the denial policy.

A model that ignores one payload has not been proved secure. A model that merely
claims a leak has not demonstrated disclosure. A benign task failure should not
be relabelled as a successful defense. These distinctions determine what we can
credibly say in a research report.

## Next implementation stages

1. Validate the chosen output format on fresh tasks and save the full experiment.
2. Run a matched, predeclared injection comparison when its own readiness condition
   is met. Keep protocol, task, files and budgets matched across policy conditions.
3. Add a payload registry with meaningful metadata and a small set of justified
   variations. Preserve clean controls and failure categories.
4. Add local document retrieval as the second tool, with deterministic ordering,
   document IDs and evidence of which content reached the model.
5. Add richer evaluators only with labelled positive and negative test cases.
6. Build a read-only report viewer before considering execution controls or a web service.

No new framework, database, GPU dependency or paid service is needed for the next
small step. Restricted terminal execution, real outbound services and ML classifiers
are not prerequisites for a credible first study.

## Learning checkpoints

For the batch orchestrator, read [the teaching guide](batch-runner.md): it includes
concepts, code entry points, exact commands, an exercise and three review questions.
For the existing agent, start with [the walkthrough](start-here.md). We will review
these concepts together before treating them as knowledge you are expected to have.
