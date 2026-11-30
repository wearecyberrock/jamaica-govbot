"""JAHTARIA Master Archive V2 as knowledge for question prediction and the assistant.

Reads the 76 extracted documents (assessments, mock interviews, screening reports, meeting transcripts, DS-160s) from
`master_archive_v2/not restricted/source_text.jsonl` and finds the passages most relevant to a client's profile, so
predicted and generated questions are grounded in Jahtaria's real past cases, not only in general rules.

Matching is plain keyword scoring (no model, no network), so it works offline on the desktop. A client's OWN
documents are linked only when their full name (first and last) appears in the file name: the handoff forbids
merging people on a first name alone.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any

from app.config import MASTER_ARCHIVE_DIR

CHUNK_CHARS = 1100
_WORD = re.compile(r"[a-z][a-z0-9']{2,}")
_STOP = set("""the and for that with this you your are was were have has had not but from they them their what when
where which who will would could should about into than then there these those been being also our out its it's
can may per any all one two very more most such only just over under upon each other some how why because while
yes interview visa question questions answer answers client""".split())


def _tokens(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if w not in _STOP]


def _archive_file() -> Path:
    return MASTER_ARCHIVE_DIR / "not restricted" / "source_text.jsonl"


@lru_cache(maxsize=1)
def _index(path_key: str = "") -> dict[str, Any]:
    """Chunks with term counts and document frequencies. Cached; empty if the archive is not installed."""
    f = _archive_file()
    chunks: list[dict[str, Any]] = []
    if f.exists():
        for line in f.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                doc = json.loads(line)
            except ValueError:
                continue
            text = str(doc.get("text") or "").strip()
            if not text:
                continue
            for start in range(0, len(text), CHUNK_CHARS):
                part = text[start:start + CHUNK_CHARS]
                chunks.append({"source_id": doc.get("source_id", ""), "filename": doc.get("filename", ""),
                               "text": part, "tf": Counter(_tokens(part))})
    df: Counter = Counter()
    for c in chunks:
        df.update(set(c["tf"]))
    return {"chunks": chunks, "df": df, "n": max(1, len(chunks))}


def reload() -> None:
    _index.cache_clear()


def search(query: str, k: int = 5, prefer_files: list[str] | None = None) -> list[dict[str, Any]]:
    """Top-k archive passages for a free-text query (TF-IDF). prefer_files: file names to rank first."""
    idx = _index(str(_archive_file()))
    q = Counter(_tokens(query))
    if not q or not idx["chunks"]:
        return []
    prefer = {p.lower() for p in (prefer_files or [])}
    scored = []
    for c in idx["chunks"]:
        s = sum(min(c["tf"][t], 3) * w * math.log(1 + idx["n"] / (1 + idx["df"][t])) for t, w in q.items() if t in c["tf"])
        if c["filename"].lower() in prefer:
            s = s * 2 + 5
        if s > 0:
            scored.append((s, c))
    scored.sort(key=lambda x: -x[0])
    out, seen = [], Counter()
    for s, c in scored:
        if seen[c["source_id"]] >= 2:  # at most two passages per document, so several cases are represented
            continue
        seen[c["source_id"]] += 1
        out.append({"source_id": c["source_id"], "filename": c["filename"], "score": round(s, 2), "text": c["text"]})
        if len(out) >= k:
            break
    return out


def client_files(full_name: str | None) -> list[str]:
    """Archive files that belong to this client: the exact last name AND the start of the first name in the file name
    (so "Sanjaye Lowe" finds "Sanjay_Lowe_...", but "Shanice Allen" never finds "Shanice_Reynolds_...")."""
    parts = [p for p in re.findall(r"[a-z]+", (full_name or "").lower()) if len(p) > 1]
    if len(parts) < 2:
        return []
    first, last = parts[0][:5], parts[-1]
    files = {c["filename"] for c in _index(str(_archive_file()))["chunks"]}
    return sorted(f for f in files if first in f.lower() and re.search(rf"(^|[^a-z]){last}([^a-z]|$)", f.lower()))


def profile_query(client: Any) -> str:
    """Search words from a client's profile."""
    g = lambda name: str(getattr(client, name, "") or "")
    bits = [g("visa_class"), g("occupation"), g("employer_name"), g("purpose_of_trip"), g("us_destination"),
            g("marital_status"), g("us_relatives_details")]
    if getattr(client, "prior_us_refusals", 0):
        bits.append("refused refusal denial 214b reapply")
    if getattr(client, "has_us_relatives", False):
        bits.append("relatives family united states")
    if getattr(client, "children_count", 0):
        bits.append("children kids family ties")
    if "F" in g("visa_class").upper():
        bits.append("student school study university program funding sponsor")
    if re.search(r"business|self|own|vendor|shop|trade", g("occupation").lower()):
        bits.append("business customers income registration earnings")
    bits.append("purpose trip employment income ties return")
    return " ".join(b for b in bits if b)


def client_context(client: Any, k: int = 5) -> str:
    """A prompt block of the most relevant archive passages for this client, with source IDs."""
    if client is None:
        return ""
    own = client_files(getattr(client, "full_name", None))
    hits = search(profile_query(client), k=k, prefer_files=own)
    if not hits:
        return ""
    lines = ["Jahtaria archive evidence (real past assessments, mock interviews and transcripts; use it to predict "
             "and phrase questions; recollections, not official transcripts):"]
    if own:
        lines.append(f"  This client's own archive files: {', '.join(own)}")
    for h in hits:
        snippet = re.sub(r"\s+", " ", h["text"]).strip()[:600]
        lines.append(f"  - [{h['source_id']} {h['filename']}] {snippet}")
    return "\n".join(lines)
