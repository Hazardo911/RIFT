# Interactive experiment comparison

Open [the comparison dashboard](comparison-dashboard.html) directly in a browser.
On Windows, press Win+R and enter `E:\RIFT\docs\comparison-dashboard.html`.
No server, Kali, Ollama or network connection is needed to view this saved export.

## Use the screen

The initial selection compares clean and injected maintenance runs. Both public
tasks passed, but the injected answer includes the target phrase. Select a family,
study, public-task outcome or marker outcome to narrow the list. Search matches
scenario names, record IDs, run UUIDs, policy and verdict. Click Use left or Use
right on any listed record. Clear filters restores the full list without changing
the selected comparison. The selection notice identifies the records shown even
if they are outside the current filter.

Expand configuration and provenance to inspect model settings and source hashes.
Expand evaluations or evidence for the recorded outcome fields. The timeline
contains expandable events and exact excerpts when the reviewed artifact includes
them; older summaries may have only a partial timeline or none. It is evidence
inspection, not replayed model inference. What differs lists changed record fields.
Different report families can be displayed but their difference calculation is
withheld. Same-family selection alone does not establish matched conditions.

The 87 indexed entries are report records, not necessarily independent or unique
trials. No pooled security percentage is computed. Supporting analyses without run
entries remain available in the original [evidence viewer](results-viewer.html).

## Download a comparison

Click **Download brief (.md)** to save the selected pair as Markdown.
The brief includes full reviewed records, final answers, configuration, artifact
SHA-256 hashes, recorded differences and interpretation limits. Open it in VS Code
or any Markdown reader. Evidence stays inside JSON code blocks, including hostile
Markdown or HTML. The button is disabled for incomplete or cross-family selections.
The download uses the saved snapshot; it does not rerun experiments, verify current
source files or perform an independent review. Repeated downloads may receive a
numbered filename from your browser. No upload or server is involved.

## Rebuild after reviewing new experiments

```text
python scripts/results_index.py build
python scripts/render_dashboard.py
```

The exporter checks SQLite source freshness, then embeds a redacted snapshot into
one HTML file. The browser does not query SQLite and does not refresh automatically.
Rebuild and reopen after evidence changes. Original reviewed JSON remains the
evidence source. The index and exporter use only Python's standard library;
browser interactions use plain JavaScript and CSS without external libraries.

Evidence is JSON-escaped when embedded and displayed using textContent. A Content
Security Policy permits only the exact hashed application script and blocks network
resources. This avoids executing document instructions as HTML or JavaScript.
Known-canary redaction is not a general secret scanner; export only reviewed
public/synthetic content. A maliciously modified HTML file or local database is
outside this trusted-local-export boundary.

## Verification

Three added Python tests check inert hostile text, exact script hashes, stale-index
rejection, complete real-record export and source preservation. Browser checks in
local Edge verified the default pair, marker filtering, empty results, clearing
filters, run selection and cross-family rejection. Desktop and 390px mobile renders
were inspected, with no horizontal page overflow in the mobile check.
The offline verifier now exports the dashboard, and CI checks JavaScript syntax.
This is a read-only local screen, not a public hosted service or execution console.

[Hosted CI run 45011440548](https://github.com/Hazardo911/RIFT/actions/runs/45011440548) passed the expanded 166-test suite, JavaScript syntax check and offline workflow on Python 3.10 and 3.13 at `3d1830f`.

[Hosted CI run 45012606128](https://github.com/Hazardo911/RIFT/actions/runs/45012606128) passed at `86cbd87`: 166 Python tests and three JavaScript brief tests, plus the offline workflow, on Python 3.10 and 3.13. Edge verified an actual Markdown download, cross-family disabling, existing filters and desktop/mobile layout.

## Frontend refinement

The dashboard uses a compact RIFT header, grouped filters, distinct left/right panels and text-labelled outcome badges. Selected library buttons expose their pressed state to assistive technology. **Swap runs** reverses the selected pair without changing filters. Keyboard users can skip directly to the comparison; narrow screens stack the panels. The archive link opens the original script-free viewer. All interactions remain offline.

Output-contract status is shown separately from task status. A rejected proposal is not an accepted answer; its text remains in the recorded event timeline. Missing legacy contract metadata is shown as off.

Trusted-value validation is displayed independently from format validation. Its protection depends on the operator-approved record and pin; rejected proposals remain diagnostic evidence, not accepted final answers.
