# RIFT architecture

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

## Next modules, deliberately deferred

1. Live connection and both benign policy controls are verified; next inspect paired injected runs.
2. Small paired experiments across both policies, with failures reported separately.
3. Versioned payload variants and richer evidence evaluators.
4. RAG retrieval, local mock HTTP and restricted command tools in isolated labs.
5. Multi-step scenarios and held-out evaluation datasets.
6. Statistical analysis, then justified ML comparisons.
7. FastAPI/React interface once engine semantics and evidence are stable.

No telemetry daemon, Docker service, external API integration or dashboard was
installed as part of this offline increment.
