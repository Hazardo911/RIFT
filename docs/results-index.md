# Searchable experiment index

The SQLite index is the data layer for the planned comparison dashboard. It runs
locally on Windows or Linux using Python's standard library, with no database
service or package installation. It does not run experiments or expose a server.
The [interactive comparison screen](comparison-dashboard.md) now exports this index into a self-contained browser interface.

From the repository root:

```text
python scripts/results_index.py build
python scripts/results_index.py search --family retrieval
python scripts/results_index.py search --task passed --marker marker_observed
python scripts/results_index.py search --verdict confirmed_disclosure
```

The first build indexed 59 records from 16 reviewed artifacts. Records are source
artifact entries, not necessarily independent or unique experimental runs. The
index preserves repeated run IDs rather than silently deduplicating them.
Supporting analysis artifacts are tracked for freshness but do not add run rows.

Filters are exact matches and combine with AND. Available filters: `family`,
`scenario`, `policy`, `task`, `verdict`, `marker`. Missing values stay null, not a
negative security verdict. Search returns record IDs that identify an artifact
filename and its one-based entry position.

## Compare two recorded runs

```text
python scripts/results_index.py compare retrieval-transfer-v1.json:1 retrieval-transfer-v1.json:3
```

This prints both reviewed records and differences in scenarios, policy, model
settings, task/security outcomes, evidence, provenance and final responses. Each
record includes its artifact hash. Configuration differences are shown explicitly;
the tool does not infer that selected runs are matched controls or causally
comparable. Cross-family comparisons are rejected. No aggregate security score is
computed. Descriptive comparison is not replay of model inference.

## Evidence stays authoritative

The database defaults to `runs/results-index.db`, ignored by Git. Original reviewed
JSON remains the evidence source. Every query checks source filenames and hashes;
added, changed or removed artifacts require rebuilding before results are returned.
Rebuilds use a temporary database and atomic replacement. Invalid evidence leaves
the prior database intact. A foreign database is not overwritten, and querying
uses SQLite read-only mode with parameterized filter values.

Only known synthetic-canary strings are additionally redacted in indexed records;
this is not a general secret scanner. Use reviewed public/synthetic data only.
Changing the database itself is outside this trusted-local-index threat model;
source freshness checks do not authenticate the database or report authorship.
Raw byte hashes can differ across checkout newline settings. Build on the machine
where you query. Source record positions can change after a rebuild, so preserve
the artifact hash and run UUID when citing an observation.

The shared offline verifier and CI now build and query the index. Six new tests
cover preserved records, exact parameterized filters, stale snapshots, failed
rebuild recovery, foreign database protection, redaction and cross-family rejection.
The index can be regenerated and should not be committed as research evidence.

[Hosted verification run](https://github.com/Hazardo911/RIFT/actions/runs/45010773663) passed the expanded 163-test suite and offline workflow on Python 3.10 and 3.13 at source commit `8bbb48f`. The six new index tests also passed on Windows.
