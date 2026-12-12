# RIFT

**Red-team Investigation Framework for Tool-using AI Agents**

RIFT is a project I use to learn about indirect prompt injection: what can happen
when an AI agent reads a document that mixes useful facts with instructions aimed
at the agent?

It has two related, but separate, parts:

- **A hosted text-testing app** where you can try a question on a built-in example
  or your own short text. It runs in a browser; you do not need to install an AI
  model. Its address is shared separately from this repository.
- **A local experiment lab** for running controlled tests with synthetic files,
  restricted tools and saved evidence. This part is designed for Linux/Kali.

They should not be confused: the hosted app answers questions about text. It does
not connect to or protect an AI agent on your computer.

## What I have learned so far

The experiments have had mixed results. In one retrieval study, the agent returned
the requested facts and also repeated an injected marker in one of the attacked
answers. In a later output-check study, the checker blocked both attacked answers,
but those tasks had no accepted answer. Blocking a bad answer and completing the
user's task are different outcomes.

These are small experiments with synthetic examples. They are observations, not a
security rating or evidence that RIFT can make other AI systems safe. The
[learning notes](docs/learning-notes.md) explain the experiments and what I took
away from them.

## Try the hosted app

Open the hosted app using its separately shared address, start a free session,
and choose an example or **Use my own text**. You can paste text or upload a `.txt`
or `.md` file. Keep it under 10,000 characters; for a PDF or Word file, copy its
text into the box.

The optional expected-detail check looks for phrases you provide. It does not
verify every claim in an answer. Do not submit private or sensitive documents.
More about data handling, limits and the hosted service is in the
[web app guide](docs/cloud-web.md).

## Explore the project

- [Research and learning report (PDF)](output/pdf/RIFT-research-and-learning-report.pdf) - a source-linked summary of the focused review,
  RIFT experiments, lessons, and limitations.
- [Start here](docs/start-here.md) — choose the path that matches what you want to do.
- [Research evidence](docs/research-index.md) — what each experiment observed and
  what its result does not show.
- [Research notes and source list](docs/research/README.md) — papers, official
  guidance and how deeply each source was reviewed.
- [Experiment viewer](docs/results-viewer.html) — inspect saved results without
  rerunning them.
- [Architecture](docs/architecture.md) — how the local agents and evidence flow work.
- [Roadmap](docs/roadmap.md) — what is implemented and what still needs work.

## Run the local lab

The offline demo uses scripted responses. It is useful for learning how the
runner, policy checks and reports fit together, but it is **not** an AI test.
From a Linux/Kali checkout:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m unittest discover -s tests -v
python -m rift demo
```

For real local-model experiments, read the setup and limitations in the
[local experiment guide](docs/start-here.md#run-the-local-lab). Do not use real
secrets or files that you do not own.

## How the repository is laid out

| Folder | What is in it |
| --- | --- |
| `rift/` | Agent loops, file and retrieval tools, policies, web service and reporting |
| `web/` | Browser interface for the hosted text-testing app |
| `scenarios/`, `retrieval_scenarios/`, `corpora/`, `lab/` | Declared tasks and harmless synthetic fixtures |
| `experiments/plans/`, `experiments/results/` | Predeclared trials and reviewed result summaries |
| `tests/` | Unit and boundary checks for the software |
| `docs/` | How-to guides, research notes, evidence and limitations |

## Research scope

The source guide contains a focused set of papers and OWASP guidance. It is not a
systematic review of all the literature, and RIFT has not reproduced the external
benchmarks it discusses. The notes label review depth and disclose that AI
assistance was used during the literature review. See
[the source guide](docs/research/README.md) before making research claims.

Offline CI checks the repository's software contracts; it does not run live model
experiments or deploy the site. [CI details](docs/ci.md).

## Project boundaries

RIFT is a learning and research prototype. Its local file agent exposes a narrow
allowlist of synthetic lab files; it has no shell, network or write tool. The
hosted custom-text path uses bounded search and records a report, but does not
evaluate whether that text contains an attack. Neither path is a general sandbox,
an external benchmark, or a guarantee of safety. Read the
[threat model](docs/architecture.md#trust-boundaries) before using or extending it.
