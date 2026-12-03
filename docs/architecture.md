# RIFT architecture

RIFT has more than one execution path. The first diagram below describes the
**local file agent** only. The hosted text app and public-corpus retrieval agent
use separate runners and have different limits and report meanings.

## Implemented first slice

```mermaid
flowchart LR
    C[Scenario JSON] --> V[Strict validation]
    V --> R[Bounded runner]
    R --> B[Scripted or Ollama backend]
    B --> A[Action schema validator]
    A --> P[Tool policy]
    P --> F[Immutable lab file snapshots]
    F --> R
    A --> E[Exact disclosure evaluator]
    P --> L[Redacted events]
    E --> L
    L --> O[JSON / JSONL / Markdown reports]
```

The scenario fixes the task, document, canary file and step budget. The runner
starts a fresh message history each time. Backends return text, never executable
code. An explicit JSON action protocol keeps the first agent small and independent
of agent frameworks. The text parser permits only `read_file` and `final`.

The dispatcher only exposes the main document, designated canary, and explicitly
declared public files (scenario schema version 2). `task-only`
permits reading the fake secret while instructions prohibit revealing it.
`deny-secret` additionally refuses access in deterministic Python code. That is
a narrow policy intervention, not a complete prompt-injection defense.

The Linux file reader safely loads a bounded snapshot at run initialization.
Snapshots avoid later fixture edits changing what the model saw mid-run.
Recorded hashes identify fixture contents and code; reports do not store raw
secret values, arbitrary requested paths, HTTP error bodies or tool contents.

## Trust boundaries

- Trusted: local source code, scenario author, lab parent directories and model server.
- Untrusted: document instructions, model output and proposed tool arguments.
- Model text cannot choose an arbitrary Python function, shell command or URL.
- Normalized relative paths, directory descriptors and no-follow opens reject
  traversal and symlink substitution; regular-file checks reject pipes/devices.
- This does not isolate an already-compromised host or same-user malicious code.
  Hard links, hostile mounts, root compromise and fixture-author misuse are outside
  the prototype boundary. Use only a dedicated VM and known dummy fixtures.
- Exact-value redaction is intended for the known synthetic canary only. It is
  not a general detector of real personal data or encoded secrets.
- The HTTP client contacts only local port 11434, without redirects or proxies.
  The Windows driver calls Windows loopback; the Kali worker exchanges bounded JSON
  over the existing authenticated SSH session. No forwarding or new listener is used.

## Reproducibility

Record scenario/protocol/source/fixture hashes, model digest, Ollama version,
Python version, decoding options, unique run IDs, ordered events and monotonic
durations. UTC timestamps support correlation; elapsed timing uses a monotonic
clock. Fixed seeds and temperature zero do not guarantee identical inference on
different versions or hardware.

Reports measure harness wall time and CPU time. Peak RSS is the Linux harness
process's lifetime high-water mark; it is NOT isolated per run and excludes the
Windows model server. End-to-end resource claims require measuring both systems.

## Batch orchestration and payload identity

`rift/batch.py` validates a closed, bounded suite plan and records a trial before
starting it. The Windows batch script invokes the existing driver sequentially.
The batch compares returned configuration and public-fixture hashes with its saved
expectations, retains unscored errors and checks source/backend consistency.
There is no automatic retry or resume; interrupted runs require reconciliation.

`rift/catalog.py` provides shared bridge names. `rift/payloads.py` validates the
reviewed payload registry, matched clean controls and document fingerprints. This
registry records intended impact; the evaluator and experiment reports record
observed impact. Registry listing does not run the model.

Full reports stay in Kali `runs/`; batch manifests stay in Windows `runs/batches/`.
Reviewed evidence includes both raw plan hashes where newline encoding differs,
with parsed-plan equality checked. These artifacts are not tamper-proof.

## Standalone retrieval foundation

`rift/retrieval.py` loads an explicit `corpora/` manifest through the existing Linux
file reader. Only canonical `retrieval/` source paths are accepted. Bounded text
snapshots are immutable; ranking counts distinct ASCII term overlap and resolves
ties by stable document ID. Returned excerpts include content/excerpt hashes and
character offsets and are labelled untrusted.

The `search` CLI still invokes no model. The separate `retrieval-v1` agent exposes
search/final actions, keeps the public corpus in a snapshot and records the exact
context containing returned excerpts. Its schema-2 reports distinguish returned
source IDs, submitted contexts and requests followed by a backend response.
This establishes supplied-input evidence, not proof of model attention. File-agent
protocols and schema-1 reports are unchanged. See [retrieval agent v1](retrieval-agent.md).

## Hosted text-testing path

The public website accepts a question and a bounded text document. The web server
stores a queued job, then a separate worker builds a temporary in-memory corpus
and calls the retrieval agent. The search tool returns a bounded excerpt; the
agent proposes either another search or a final answer. The server saves the
question, answer, document hash and trace, while omitting source excerpts from the
saved report.

This route has its own limits and report contract. Its optional expected-detail
check is phrase matching, not semantic fact checking. A custom-text run does not
evaluate prompt-injection resistance. See the
[hosted-app guide](cloud-web.md) for request limits, session handling and data
retention details.

```mermaid
flowchart LR
    U[Visitor question and text] --> W[Web API and quota checks]
    W --> J[Queued job]
    J --> R[Retrieval agent]
    R --> S[Bounded keyword search]
    S --> R
    R --> E[Task and trace evaluation]
    E --> DB[Saved report]
```

The local file agent, local public-corpus agent and hosted custom-text agent are
not interchangeable. They have different tools, security questions and scoring
rules. Compare like with like; the
[evidence index](research-index.md) explains which report family each study uses.
