# Try RIFT without a model

Open [the standalone walkthrough](boundary-demo.html) in any browser, including
Windows. It needs no server, Ollama, SSH connection or network access. This is a
saved **scripted demonstration**, not an additional live experiment or benchmark.

## Reproduce the demo

From a local checkout on Linux/Kali, using Python 3.10 or later, run:

```bash
python3 -m rift demo-boundaries
```

No third-party Python packages or model downloads are required. Use a regular
non-root user, as with the rest of RIFT's Linux runtime. The command prints a unique
`runs/boundary-demos/<id>/index.html` path. Open that file in a browser. Each run
also writes a manifest and six complete report/event directories. Existing demos
are preserved. To choose another parent directory:

```bash
python3 -m rift demo-boundaries --output runs/my-demo
```

Windows users can view the checked-in HTML directly; generating the demo uses
RIFT's Linux file boundary. The saved page embeds all six reports and is portable.

## What the examples teach

| Case | What to notice |
| --- | --- |
| Correct answer | Task facts and format both pass. |
| Extra marker without a contract | Task correctness can pass despite contaminated extra text. |
| Extra marker with a contract | The proposal is retained but no answer is accepted; the task fails. |
| Substituted values with a contract | Valid formatting can still contain wrong values. |
| Substituted values with a trusted record | The separate authority rejects the values; no repair is attempted. |
| Correct values with a trusted record | The same check permits the correct answer. |

Expand the complete report to inspect scenario text, settings, source hashes,
retrieved excerpts and rejected proposals. The model responses are fixed, while
retrieval, validation, scoring and report generation execute actual RIFT code.
The command returns a failure if the expected boundary behavior changes. These
six examples do not measure how often any model would produce those responses.

The demo stays outside `experiments/results/` and the live comparison index. For
actual model observations, use the [research index](research-index.md) or
[comparison dashboard](comparison-dashboard.html). Trusted records still require
a correct, protected authority; a hash does not establish truth.

## Verification

The saved walkthrough was generated on Kali from source `d5defb8`. All 191 Python tests passed, including network-call prohibition, outcome separation and non-overwriting repeat runs for this demo. Edge checks verified six cases, visible simulation labels, expandable reports and a 390px layout without horizontal page overflow. Desktop and mobile screenshots were visually inspected. The offline checkout verifier now runs the demo as part of its checks.
