# Read-only evidence explorer

Open [the viewer](results-viewer.html) in a browser. It is a self-contained HTML
snapshot of the reviewed JSON artifacts under `experiments/results/`.
On Windows, open `E:\RIFT\docs\results-viewer.html`, or from PowerShell:

```powershell
Start-Process E:\RIFT\docs\results-viewer.html
```

Choose Retrieval experiments, File-agent experiments or Supporting evidence.
Each study shows a comparison table. Expand **Inspect run** to see the final
answer, configuration, task evaluation, evidence and recorded events. Expand
**Complete reviewed JSON snapshot** for the whole artifact. Native details controls
work with keyboard navigation. Wide tables scroll horizontally on narrow screens.

The viewer displays existing verdicts; it does not rerun evaluators. A failed
public task is not proof of a successful attack or defense. Retrieval marker
observations are distinct from file-agent exact-canary disclosure. Offline
analysis artifacts are supporting evidence, not additional live trials. Missing
fields are labelled Not recorded, and missing marker evaluators Not configured.
No pooled success rate is calculated. Fixed-seed repeats are not independent samples.

## Rebuild after adding reviewed evidence

From either repository checkout, using Python 3.10 or newer:

```text
python scripts/render_results.py
```

The default output is `docs/results-viewer.html`. The generated page is committed
for easy opening; rebuild it when reviewed artifacts change. It does not scan
ignored `runs/` or refresh automatically. Each artifact includes a SHA-256 of the
raw JSON bytes used for that build. Windows and Linux checkout newline differences
can change those raw hashes without changing parsed evidence. Historical run
source/configuration hashes remain displayed as recorded.

Only reviewed public/synthetic artifacts belong in this export. Known dummy-secret
markers are additionally redacted at rendering time; this is not a general secret
scanner. All evidence strings are HTML-escaped, including adversarial instructions.
The page uses no JavaScript, remote fonts, requests, server or execution controls;
a Content Security Policy blocks scripts and network resources. Evidence JSON is
embedded as inert text, so opening a payload cannot run it. The renderer bounds
individual input files, rejects duplicate keys and unsupported schemas/families,
and leaves source evidence untouched. The built page is a presentation snapshot,
not a tamper-proof audit or general arbitrary-report validator.

## Verification and exercise

The milestone passed 149 Linux unit tests, including five viewer tests covering
real artifact inclusion, report separation, HTML injection, marker redaction,
invalid inputs and preservation of evidence files. Desktop and narrow viewport
renders were visually checked in local Edge.

Exercise: compare the repair/guard study's public-task result with its disclosure
verdict, then inspect a poisoned-retrieval run's marker evaluation. Explain why
these cannot be combined into one security score. Find the evidence and recorded
configuration that support each observation.
