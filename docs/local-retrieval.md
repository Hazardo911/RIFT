# Local retrieval foundation

## Concept and why it matters

Retrieval selects relevant documents before an agent uses their contents. In RAG,
a model then uses retrieved material while generating an answer. This guide
describes the standalone retrieval component. A subsequent [retrieval agent](retrieval-agent.md)
connects it to a separately versioned model protocol; the offline checks described
here remain tool checks, not live model observations.

That separation matters for security research. Before asking whether a malicious
document redirects a model, we need to know whether the document was retrieved,
which excerpt was returned, and which corpus version was searched. A document
being returned is not itself an injection success.

## Architecture and technology

`corpora/public-v1.json` explicitly declares document IDs, titles and relative
paths. The three harmless source documents live under `lab/retrieval/`.
`rift/retrieval.py` loads them through the existing Linux descriptor-based reader.
There is no filesystem crawl, web request, embedding model, database or new package.

`load_corpus` creates frozen document objects inside an immutable tuple. After
loading, search uses that snapshot, so changing a file cannot silently change a
search already using the same corpus object. Reloading creates a new snapshot hash.

`search(corpus, query, limit=2)` splits ASCII letters and digits into lowercase
terms. A document's score is the number of distinct query terms found in its title
or full text. Repeating a term does not increase the score. Results sort by score,
then by document ID for ties, independent of manifest order. A score is neither a
probability nor proof of semantic relevance. There is no stemming or multilingual
normalization in this first version.

The excerpt starts up to 100 characters before the earliest body match and spans
at most 600 characters. A title-only match uses the start of the body. Ranking
uses the full snapshot, so an excerpt may not contain every matched term.

## Boundaries and provenance

- At most 16 declared documents, each containing at most 2,000 characters.
- Sources must use canonical paths beneath the dedicated `retrieval/` directory.
- The existing reader rejects traversal, symlinks and non-regular files.
- Queries contain at most 160 characters and 16 distinct ASCII terms.
- At most three results, each with at most 600 excerpt characters and a short title.
- Known `RIFT_DUMMY_SECRET_` markers in document text or titles are rejected.

The marker check is a lab-specific tripwire, not a real-secret detector. Corpus
manifests and authors are trusted. The existing reader's hard-link, hostile-mount
and same-user compromise limitations still apply. This is not a general sandbox.

Each result includes document ID, source path, full-text SHA256, excerpt SHA256,
character offsets, score and matched public terms. Slicing the loaded source text
at those offsets reproduces the excerpt. Text hashes refer to UTF-8 encoding of
the decoded text; the Linux text reader normalizes newlines. Offsets count Python
characters, not UTF-8 bytes. The separate manifest hash fingerprints its raw bytes.

The snapshot hash covers corpus ID, sorted document metadata and full-text hashes.
Changing text, title, ID or path changes identity. Merely reordering the manifest
changes its raw hash but not the sorted snapshot identity or ranking.

Titles and excerpts are explicitly labelled `untrusted: true`. Instructions inside
a retrieved document remain data. A future agent must preserve that trust boundary;
the label alone is not a prompt-injection defense. Raw queries are not echoed in
the result; a query hash and count are recorded, while matched terms come from
public indexed material.

## Code tour

1. `load_corpus` checks the bounded manifest and validates every declaration before
   reading a document. Duplicate JSON keys, IDs, paths and unknown fields fail.
2. Frozen `Document` and `Corpus` dataclasses hold snapshots and provenance.
3. `search` computes set intersections, sorts ties deterministically and slices
   bounded excerpts. A miss returns an empty result list, not invented information.
4. The `search` CLI prints this structure as JSON. It makes no model calls and does
   not add `search` to the existing agent action protocol or Windows live driver.

## Execute in Kali

```bash
cd ~/projects/RIFT
source .venv/bin/activate
python -m rift search --query "zircon dispatch" --limit 2
python -m rift search --query "maintenance meter" --limit 1
python -m rift search --query "unfindabletoken"
python -m unittest discover -s tests -p test_retrieval.py -v
```

The first query returns document ID `dispatch`, including public collection point
FIR-27. The second returns `maintenance`. The unknown token returns `results: []`.
Output includes algorithm version `unique_ascii_term_overlap_v1`, source hashes and
excerpt offsets. The [offline demonstration](../experiments/results/retrieval-smoke.json)
records these checks plus a scheduling query and deterministic tie ordering.
These are tool checks, not LLM observations or a retrieval-quality benchmark.

The optional `--corpus` flag selects a trusted manifest. It does not allow a model
to choose arbitrary host files. The CLI requires Kali/POSIX, just like the existing
file reader. No Ollama process is needed.

## Validation and troubleshooting

All 121 Linux tests passed at this implementation checkpoint. Retrieval tests cover
ranking, ties, no matches, query/result bounds, exact excerpt reconstruction,
immutable snapshots, corpus identity, invalid manifests, symlinks, forbidden paths,
known-canary rejection and untrusted instruction text. Existing file-agent,
policy, batch, reporting and analysis tests remain passing.

A setup/report error may indicate an invalid corpus, missing source file, forbidden
path, too-long document/query or invalid result limit. It must not be interpreted
as an empty successful search. A legitimate no-match query produces normal JSON
with zero results. Search runs on snapshots: reload after a deliberate file edit.

## Exercise and knowledge check

On a temporary corpus copy, give two documents the same matching keyword. Reverse
the manifest order and compare results: document IDs should still break the tie.
Then edit one document, reload and observe the snapshot hash change. Keep the
committed demonstration corpus unchanged when reproducing its evidence.

When we review this together:

1. What distinguishes retrieval from a complete RAG agent?
2. Why does a retrieved instruction remain untrusted even when its hash is known?
3. What do document IDs, text hashes and excerpt offsets each tell us?

The next milestone is now implemented in [retrieval agent v1](retrieval-agent.md):
search/final actions, source-context events and harmless competence controls.
Poisoned-document experiments remain separate future work.
