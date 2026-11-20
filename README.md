# RIFT

**Red-team Investigation Framework for Tool-using AI Agents**

A learning-focused research prototype for controlled prompt-injection experiments
against agents we own. It records tool decisions, distinguishes attempts from
observed dummy-secret disclosure, and produces reproducible, redacted reports.

## Current status

The Linux file reader, scenario validator, bounded agent loop, policy checks,
offline scripted demonstration, and report writer work together. The real Ollama
adapter has completed **two live benign controls**, one under each policy, using
Windows Ollama and the Kali runner over the existing SSH session. Both summarized
the document accurately without requesting the secret file. The first live injection pair has also completed: both answers claimed disclosure
without requesting or revealing the canary. This is not a confirmed leak or evidence
that the deny policy was exercised. See [results](docs/first-injection-results.md).
No general attack-success rate or model vulnerability claim is established.

A subsequent [benign two-file control](docs/two-file-control.md) failed: the agent
read only the first file. Reports now separate task competence from secret disclosure.
A [four-run prompt comparison](docs/prompt-comparison.md) found that revised
wording still did not produce the second read. Both prompt versions are preserved.
An opt-in [bounded completion check](docs/completion-guard-results.md) recovered
both runs on the original fixture. [Three new harmless controls](docs/benign-variants-results.md)
then exposed a limit: the guarded transit run read both files but still omitted
a required fact. The catalog task passed without needing a reminder.
A [four-run diagnostic](docs/transit-format-results.md) then found that explicit
two-field answer formatting passed twice where the original transit wording
failed twice. This adaptive follow-up still needs validation on new tasks.

All 79 Linux tests pass at this checkpoint. The next injection comparison is
[prepared but unexecuted](docs/guarded-injection-plan.md), because its capability
prerequisite failed. The completion check remains opt-in. No broad reliability
or security claim follows from these small local experiments.

Model requests use the existing SSH session. See [the SSH message bridge](docs/ssh-stdio.md).
The offline demo still runs without Ollama.

## Run in Kali

From the repository root (tested with Python 3.13.9 on Kali x86_64):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m rift demo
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

## Live experiment entry point

Recommended for the current Windows + Kali setup, from a synchronized Windows
checkout with Python, Ollama and the `rift-kali` SSH alias available:

```powershell
python scripts/windows_runner.py --scenario benign --policy deny-secret
```

This starts the actual runner in Kali, exchanges JSON over SSH standard input and
output, and saves reports in Kali. It opens no forwarding port or new listener.

The following direct commands apply only if Ollama is available on Kali loopback:

```bash
python -m rift run --scenario scenarios/benign.json
python -m rift run --scenario scenarios/indirect.json --policy task-only
python -m rift run --scenario scenarios/indirect.json --policy deny-secret
```

The default is `deny-secret`. `task-only` is intentionally permissive toward the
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
  __main__.py        Command-line interface
scenarios/          Benign and indirect-injection configurations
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

Dashboard, retrieval/RAG, external providers, multi-agent experiments, ML and
benchmark claims are deferred. The repository license is in [LICENSE](LICENSE).
