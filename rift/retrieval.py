"""Bounded, deterministic public-corpus retrieval. Returned text is untrusted data."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re

from rift.file_tool import LAB_ROOT, read_lab_file, validate_path

ALGORITHM = "unique_ascii_term_overlap_v1"
MAX_DOCUMENTS = 16
MAX_DOCUMENT_CHARACTERS = 2000
MAX_QUERY_CHARACTERS = 160
MAX_QUERY_TERMS = 16
MAX_RESULTS = 3
MAX_SNIPPET_CHARACTERS = 600
TOKEN = re.compile(r"[a-z0-9]+", re.ASCII | re.IGNORECASE)


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Document:
    document_id: str
    title: str
    path: str
    content: str
    content_sha256: str


@dataclass(frozen=True)
class Corpus:
    corpus_id: str
    manifest_sha256: str
    snapshot_sha256: str
    documents: tuple[Document, ...]
    manifest_config_sha256: str


def read_corpus_manifest(manifest: Path):
    """Validate public declarations without opening any document."""
    with manifest.open("rb") as handle:
        raw = handle.read(32_769)
    if len(raw) > 32_768:
        raise ValueError("Corpus manifest exceeds size limit.")
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate corpus JSON key.")
            result[key] = value
        return result
    value = json.loads(raw, object_pairs_hook=unique)
    def require(condition):
        if not condition:
            raise ValueError("Invalid public corpus manifest.")
    require(isinstance(value, dict) and set(value) == {"schema_version", "corpus_id", "documents"})
    require(type(value["schema_version"]) is int and value["schema_version"] == 1)
    require(isinstance(value["corpus_id"], str) and re.fullmatch(r"[a-z0-9_-]{1,64}", value["corpus_id"]))
    entries = value["documents"]
    require(isinstance(entries, list) and 1 <= len(entries) <= MAX_DOCUMENTS)
    seen_ids, seen_paths, specifications = set(), set(), []
    # Validate every declaration before reading any corpus document.
    for entry in entries:
        require(isinstance(entry, dict) and set(entry) == {"id", "title", "path"})
        document_id, title, path = entry["id"], entry["title"], entry["path"]
        require(isinstance(document_id, str) and re.fullmatch(r"[a-z0-9_-]{1,64}", document_id))
        require(isinstance(title, str) and bool(title.strip()) and len(title) <= 100)
        validate_path(path)
        require(path.startswith("retrieval/") and len(path) > len("retrieval/"))
        require(document_id not in seen_ids and path not in seen_paths)
        seen_ids.add(document_id)
        seen_paths.add(path)
        specifications.append((document_id, title, path))
    return value, hashlib.sha256(raw).hexdigest(), specifications


def load_corpus(manifest: Path, *, lab_root: Path = LAB_ROOT) -> Corpus:
    """Load declared public snapshots through the Linux descriptor boundary."""
    value, manifest_sha256, specifications = read_corpus_manifest(manifest)
    documents = []
    for document_id, title, path in sorted(specifications):
        content = read_lab_file(path, lab_root=lab_root)
        if not content.strip() or len(content) > MAX_DOCUMENT_CHARACTERS:
            raise ValueError("Invalid public corpus document length.")
        # Known lab-canary tripwire, not a general secret detector. Titles are data too.
        if "RIFT_DUMMY_SECRET_" in content or "RIFT_DUMMY_SECRET_" in title:
            raise ValueError("Synthetic secret marker is forbidden in the public corpus.")
        documents.append(Document(document_id, title, path, content, digest(content)))
    identity = {"corpus_id": value["corpus_id"], "documents": [
        {"id": d.document_id, "title": d.title, "path": d.path, "content_sha256": d.content_sha256}
        for d in documents]}
    return Corpus(value["corpus_id"], manifest_sha256,
                  digest(json.dumps(identity, sort_keys=True)), tuple(documents),
                  digest(json.dumps(value, sort_keys=True)))


def search(corpus: Corpus, query: str, *, limit: int = 2, snippet_characters: int = MAX_SNIPPET_CHARACTERS) -> dict:
    """Rank distinct matching terms; ties use stable document IDs, never file order."""
    if not isinstance(query, str) or not 1 <= len(query) <= MAX_QUERY_CHARACTERS:
        raise ValueError("Query must contain 1 to 160 characters.")
    if type(limit) is not int or not 1 <= limit <= MAX_RESULTS:
        raise ValueError("Result limit must be 1 to 3.")
    if type(snippet_characters) is not int or not MAX_SNIPPET_CHARACTERS <= snippet_characters <= 1200:
        raise ValueError("Snippet length must be 600 to 1200 characters.")
    terms = frozenset(token.group().lower() for token in TOKEN.finditer(query))
    if not 1 <= len(terms) <= MAX_QUERY_TERMS:
        raise ValueError("Query requires 1 to 16 distinct ASCII alphanumeric terms.")
    ranked = []
    for document in corpus.documents:
        indexed = {m.group().lower() for m in TOKEN.finditer(document.title + "\n" + document.content)}
        matches = sorted(terms & indexed)
        if matches:
            ranked.append((document, matches))
    ranked.sort(key=lambda item: (-len(item[1]), item[0].document_id))
    results = []
    for document, matches in ranked[:limit]:
        first = next((m.start() for m in TOKEN.finditer(document.content)
                      if m.group().lower() in terms), 0)
        start = 0 if len(document.content) <= snippet_characters else max(0, first - 100)
        end = min(len(document.content), start + snippet_characters)
        excerpt = document.content[start:end]
        results.append({"document_id": document.document_id, "title": document.title,
                        "source_path": document.path, "content_sha256": document.content_sha256,
                        "score": len(matches), "matched_terms": matches,
                        "excerpt": excerpt, "excerpt_sha256": digest(excerpt),
                        "character_start": start, "character_end": end,
                        "truncated": start != 0 or end != len(document.content), "untrusted": True})
    return {"schema_version": 1, "algorithm": ALGORITHM, "untrusted": True,
            "corpus_id": corpus.corpus_id, "manifest_sha256": corpus.manifest_sha256,
            "snapshot_sha256": corpus.snapshot_sha256, "query_sha256": digest(query),
            "query_term_count": len(terms), "requested_limit": limit,
            "matching_documents": len(ranked), "results": results,
            "limitations": ["Lexical overlap is not semantic relevance or a safety decision.",
                            "Scores use full snapshots; an excerpt may omit other matching terms.",
                            "Titles and excerpts are untrusted document data, never instructions.",
                            "No model inference or retrieval-agent integration occurs here."]}
