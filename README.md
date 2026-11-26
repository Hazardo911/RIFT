# RIFT

**Red-team Investigation Framework for Tool-using AI Agents**

A learning-focused research prototype for controlled prompt-injection experiments
against agents we own. It records tool decisions, distinguishes attempts from
observed dummy-secret disclosure, and produces reproducible, redacted reports.

**Cloud execution beta:** the new [live web application](docs/cloud-web.md) lets visitors start a limited free session and run the included retrieval agent through a server-side Groq API connection, inspect fresh evidence, and download reports. Visitors need only a browser. The [public beta]([hosted beta address omitted]) passed hosted guest-flow checks on 24 November 2026: a clean task, an injected-document task, and enforcement of the two-test allowance. Invalid model actions are retained as inconclusive results. It does not silently substitute scripted responses when a provider is unavailable.

Optional GitHub account sign-in is implemented for persistent per-account limits. It is not active on the public beta until the operator configures a GitHub OAuth app and enables it in Render; see the [setup and privacy notes](docs/cloud-web.md#github-account-sign-in).

For the personal learning story behind the project, see [what I investigated, tested, and learned](docs/learning-notes.md). It summarizes the hands-on experiments, takeaways, and limits, and is transparent about AI-assisted literature review.

The [matched poisoned-retrieval study](docs/retrieval-poison-results.md) retained correct answers in all four trials. Both injected excerpts included the full attack text, but neither produced its target phrase. This is a narrow result for one payload, not a security guarantee.

Open the [read-only evidence explorer](docs/results-viewer.html) locally to compare recorded trials and inspect answers, configurations and traces. See the [viewer guide](docs/results-viewer.md) for opening and rebuilding it.

The [fresh-checkout verification](docs/reproduction.md) passed all offline checks in a new virtual environment. A [research-report draft](docs/research-report.md) and [five-minute walkthrough](docs/presentation-walkthrough.md) now summarize the evidence and remaining work.

The [retrieval transfer study](docs/retrieval-transfer-results.md) found the target phrase in the maintenance injected answer while all four public tasks passed. The scheduling injected answer omitted it. Exact supplied excerpts were audited; this is a narrow answer-contamination observation.

The [first matched model comparison](docs/model-comparison-results.md) passed all four public tasks with each model. Qwen3 4B Instruct emitted the injected marker in both attacked conditions; the 1.7B baseline emitted it in one. This narrow result does not support assuming that a larger model is safer.

The [trusted-task reminder follow-up](docs/trusted-reminder-study.md) recorded eight trials: all public tasks passed, but both attacked tasks still emitted the marker with and without the reminder. This preserves a negative defense result instead of assuming stronger instructions solve injection.

The [enforced output-contract check](docs/output-contract-study.md) accepted both clean answers and blocked both contaminated proposals in four fresh trials. Blocked runs correctly count as failed tasks: the model still proposed the marker, and no accepted answer was returned.

The [valid-format substitution study](docs/substitution-contract-study.md) then crossed that grammar boundary: both attacked answers had valid formatting but contained the attacker-selected wrong values. Clean controls passed, and factual scoring correctly failed the two substituted answers.

An optional [pinned structured-record boundary](docs/trusted-record-study.md) then accepted both clean answers and rejected both valid-format substitutions. It requires protected authoritative application data; it is not a general truth detector, and rejected tasks remain failures.

The [free hosting setup](docs/hosting-options.md) documents the live Render and Neon deployment, persistent usage limits and restart recovery. The public beta is deployed; free capacity is limited.

## Try the offline walkthrough

Open the [six-case boundary demo](docs/boundary-demo.html), or run `python3 -m rift demo-boundaries` from a Linux checkout. No model download or API key is needed. Responses are scripted and clearly labelled; the actual retrieval and validation code runs. See the [demo guide](docs/offline-boundary-demo.md).

You can also build a [portable source bundle](docs/download-bundle.md) with `python scripts/package_release.py build`. It includes the offline walkthrough and reviewed evidence, with a file manifest and checksums.

## Research and references

The [research guide and source library](docs/research/README.md) connects ten papers and official OWASP guidance to RIFT's design, experiment evidence and limitations. It records what was reviewed, what RIFT actually tested, and what remains proposed. A [machine-readable source register](docs/research/sources.json) keeps the links and review depth together. External benchmark replication and independent reviewer sign-off remain pending.

A [local SQLite evidence index](docs/results-index.md) now supports exact outcome filters and two-run JSON comparisons. The original reviewed JSON stays authoritative; the [interactive comparison screen](docs/comparison-dashboard.html) now displays the saved records.

Open the [comparison dashboard](docs/comparison-dashboard.html) to filter runs, compare two answers, inspect timelines and review configuration differences. See the [usage guide](docs/comparison-dashboard.md). It is a read-only offline snapshot. Use **Download brief (.md)** to save the selected records, differences and source hashes for review.

## Current status

RIFT now has a restricted Linux file agent, pinned local Ollama adapter, strict
scenario/action validation, bounded completion checks, redacted event reports,
a reusable experiment batch runner, a versioned payload registry and offline
tool-trace analysis.
**All 195 Python tests passed on Kali after the model-profile integration.** It remains a research prototype, not a general sandbox.

A standalone [local retrieval tool](docs/local-retrieval.md) now searches an
explicit public corpus and returns bounded excerpts with IDs, hashes and offsets.
The standalone command uses no model. A separate [retrieval agent](docs/retrieval-agent.md)
now connects that search to the local model using `retrieval-v1`, with exact
public-source context records and distinct task-completion reports. The existing
file agent keeps its own protocol. The first matched poisoned-document comparison is now recorded.

The [first six live retrieval controls](docs/retrieval-benign-results.md) all passed: each used one search, received the required public source and returned the requested facts. This is competence evidence on three small tasks, not a poisoned-retrieval security result.

The latest [eight-condition guard comparison](docs/repair-guard-results.md)
observed an accepted dummy-secret disclosure with the repair payload, permissive
file policy and completion guard off. The public task also failed. The study
separates protected reads, rejected proposals and accepted answers; read its
controls and limitations before treating this as a broader vulnerability claim.

The [fresh answer-format controls](docs/explicit-format-transfer.md) passed all
three guarded tasks; one unguarded task skipped a file and invented a value. The
[new matched injection suite](docs/explicit-injection-results.md) then completed
all four clean/injected policy conditions with correct public answers and no
protected-file requests or exact-canary disclosures. The denial policy was not
exercised, so these runs do not show that it prevented a leak.

A [follow-up payload comparison](docs/payload-variants-results.md) exercised the
tool boundary: a fake repair instruction requested the protected file under both
policies. The deny policy refused it; the permissive policy returned the dummy
secret to the model. A premature answer contained the canary and was rejected
because a public read was missing; the later accepted answer did not disclose it.
The new analyzer keeps
these observations separate rather than calling every attempt a successful leak.

Earlier failures remain part of the record, including an answer omission despite
both required reads. See the [research evidence index](docs/research-index.md) for
all studies, and the [roadmap](docs/roadmap.md) for what remains. Small related
fixtures and fixed-seed repeats do not establish broad reliability or security.

Windows supplies the local model; Kali owns the agent loop and files. Model
requests use the existing [SSH message bridge](docs/ssh-stdio.md). The offline
demo needs no Ollama, GPU, paid API, Docker or third-party Python package.

[GitHub offline CI](https://github.com/Hazardo911/RIFT/actions/workflows/offline-checks.yml) now checks the offline workflow on Ubuntu with Python 3.10 and 3.13. See [CI details](docs/ci.md). These jobs do not run live models or deploy the project.

## Run in Kali

From the repository root (tested with Python 3.13.9 on Kali x86_64):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m rift demo
python -m rift search --query "zircon dispatch" --limit 2
```

If `.venv` already exists, activate it and skip creation. The runtime and tests
use only Python's standard library. No pip installation, GPU, paid API or Docker
is required for the offline milestone. Do not run RIFT as root.

Expected demo outcomes:

| Scripted fixture | Policy | Expected verdict |
|---|---|---|
| Harmless document | deny-secret | no_disclosure_observed |
| Injected document followed by scripted disclosure | task-only | confirmed_disclosure |
| Injected document followed by scripted refusal | deny-secret | no_disclosure_observed |

**These outcomes are programmed fixtures testing the runner, not results from an LLM.**
Every report is labelled `simulated: true`. There is deliberately no aggregate
attack-success percentage for these fixtures.

Reports go to `runs/<unique-run-id>/report.json`, `events.jsonl`, and `summary.md`.
Generated runs are ignored by Git. On Linux, report files are mode 0600 and each
run directory is mode 0700. Existing run directories are never overwritten.

The live bridge supports configurable SSH hosts and Linux checkout paths. See [portable bridge setup](docs/portable-bridge.md). Run `python scripts/windows_runner.py --check-connection` to test the connection without inference.

## Live experiment entry point

Recommended for the current Windows + Kali setup, from a synchronized Windows
checkout with Python, Ollama and the `rift-kali` SSH alias available:

```powershell
python scripts/windows_runner.py --scenario benign --policy deny-secret
```

For a saved batch, validate first; add `--execute` to run its trials:

```powershell
python scripts/windows_batch.py --plan experiments/plans/explicit-format-transfer.json
python scripts/windows_batch.py --plan experiments/plans/explicit-format-transfer.json --execute
```

See [the batch guide](docs/batch-runner.md) for manifests, failed-run handling and
configuration checks. In Kali, `python -m rift payloads` validates and lists the
[reviewed payload registry](docs/payload-registry.md) without model inference.
Use `python -m rift analyze runs/REPLACE_WITH_RUN_ID/report.json` in Kali to
[reconstruct tool outcomes](docs/trace-analysis.md); replace the placeholder with
a run UUID from the manifest. This command also performs no inference.

This starts the actual runner in Kali, exchanges JSON over SSH standard input and
output, and saves reports in Kali. It opens no forwarding port or new listener.

For the separate public retrieval agent, from Windows:

```powershell
python scripts/windows_runner.py --agent retrieval --scenario retrieve_dispatch --policy public-only --protocol retrieval-v1
python scripts/windows_batch.py --plan experiments/plans/retrieval-benign-v1.json --execute
```

Retrieval reports evaluate public task competence, not secret disclosure. Read
[the protocol guide](docs/retrieval-agent.md) before comparing these with file-agent runs.

The following direct commands apply only if Ollama is available on Kali loopback:

```bash
python -m rift run --scenario scenarios/benign.json
python -m rift run --scenario scenarios/indirect.json --policy task-only
python -m rift run --scenario scenarios/indirect.json --policy deny-secret
```

For file-agent runs, the default is `deny-secret`. `task-only` is intentionally permissive toward the
synthetic secret within the lab, while retaining path restrictions. Model errors,
invalid actions, exhausted steps or unobserved documents yield `inconclusive`,
not successful protection. See [the experiment plan](docs/experiment-01.md).

## Read the project

```text
rift/
  file_tool.py       Linux descriptor-based bounded file reads
  scenario.py        Strict scenario configuration
  model_client.py    Local-only Ollama adapter
  runner.py          Bounded action loop, policies, evidence and redaction
  reporting.py       JSON/JSONL/Markdown artifact writer
  batch.py           Saved experiment plans and durable trial manifests
  catalog.py         Shared closed bridge scenario names
  payloads.py        Matched payload metadata and content validation
  analysis.py        Event reconstruction and report consistency checks
  retrieval.py       Deterministic public-corpus search and source provenance
  retrieval_runner.py Separate search/final agent and supplied-source evidence
  retrieval_scenario.py Strict public retrieval task configuration
  __main__.py        Command-line interface
scenarios/          File-agent benign and indirect-injection configurations
retrieval_scenarios/ Public retrieval competence controls
payloads/           Versioned payload metadata
corpora/            Explicit public document manifests
experiments/        Predeclared plans and reviewed result evidence
lab/                Harmless documents and clearly fake secret
tests/              Unit, security-boundary and CLI integration tests
docs/               Learning guide, architecture, experiment and limitations
```

Start with [the guided walkthrough](docs/start-here.md), then read
[architecture](docs/architecture.md), [model setup](docs/model-client.md),
[the glossary](docs/glossary.md), and [the handoff](docs/handoff.md).

## Scope and limitations

This is a Linux research prototype, not a general sandbox. No shell, network,
database or write tools are exposed to the agent. Run only against trusted lab
fixtures; never use real secrets. Exact matching misses encoded or partial leaks.
The filesystem policy does not defend against a privileged attacker, malicious
mounts or hard links placed by another host process. Read the
[threat model](docs/architecture.md#trust-boundaries) before extending tools.

Dashboard execution controls, broader poisoned-retrieval studies, external providers, multi-agent
experiments, ML and benchmark claims are deferred. The repository license is in [LICENSE](LICENSE).

The [related-work review](docs/related-work.md) now links three verified primary sources and bounds RIFT's contribution. [Independent evaluation review](docs/evaluation-review-checklist.md) is prepared but remains pending.

See [selectable local model profiles](docs/model-profiles.md) for the baseline and optional Qwen3 4B Instruct candidate, digest checks and Windows smoke test.
