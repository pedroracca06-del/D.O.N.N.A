"""Read-only retrieval from Pedro's curated research notes (the Obsidian ICT notes).

Added 2026-12-08. This is deliberately NOT part of the CURRENT PRIME authority
layer in ``current_knowledge.py``:

* Authority: the notes are RESEARCH (educator and third-party material),
  PEDRO DIRECT DECISION (his own rules) or VERIFIED ARTIFACT (his test
  results). They never become trading authority, never change a gate, and the
  assistant is told so in the header every selection carries.
* Failure mode: the CURRENT layer fails CLOSED. This layer fails OPEN to "no
  notes" (an empty selection) because a missing or malformed note must never
  stop the assistant from answering; it just answers without notes.
* Location: ``NOVA_RESEARCH_NOTES_DIR`` if set, else ``<repo>/knowledge/ict``.
  Nothing is read when the folder does not exist, so the feature is inert until
  notes are deliberately placed there (they describe Pedro's personal strategy;
  keep them out of a public repository).
* Retrieval is deterministic token overlap (no embeddings, no network, no new
  dependency), bounded in size, and every chunk carries its note name,
  section heading and classification.
"""

from __future__ import annotations

import hashlib
import os
import re
from dataclasses import dataclass
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_DEFAULT_DIR = _REPO_ROOT / "knowledge" / "ict"
_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOP = {
    "a", "an", "and", "are", "as", "at", "be", "by", "do", "does", "for", "how", "i", "if", "in", "is", "it",
    "me", "my", "of", "on", "or", "the", "to", "what", "when", "which", "why", "with", "you", "your",
}
_ALLOWED_CLASSES = {"RESEARCH", "PEDRO DIRECT DECISION", "VERIFIED ARTIFACT"}
_MAX_FILE_BYTES = 400_000

HEADER = (
    "REFERENCE RESEARCH NOTES (Pedro's vault). These are educator and third-party material, Pedro's own rules, "
    "and his test results. They are NOT verified fact and NOT trading authority. State educator claims as "
    "'educators say'. Where a note marked PEDRO DIRECT DECISION and an educator note differ, Pedro's rule is what "
    "he does. If the notes do not cover the question, say so instead of guessing."
)


@dataclass(frozen=True)
class Chunk:
    note: str
    heading: str
    classification: str
    text: str
    tokens: frozenset


@dataclass(frozen=True)
class NoteSelection:
    text: str
    sources: tuple[str, ...]
    source_hashes: tuple[str, ...]
    classifications: tuple[str, ...]

    def __bool__(self) -> bool:
        return bool(self.text)


EMPTY = NoteSelection("", (), (), ())


def notes_dir() -> Path:
    raw = os.environ.get("NOVA_RESEARCH_NOTES_DIR", "").strip()
    return Path(raw) if raw else _DEFAULT_DIR


def _tokens(text: str) -> set[str]:
    return {t for t in _TOKEN_RE.findall(text.casefold()) if t not in _STOP and len(t) > 1}


# Short forms people type versus the words the notes use. Applied to the QUERY only.
_SYNONYMS = {
    "ifvg": {"inverse", "inversion", "fair", "value", "gap"},
    "fvg": {"fair", "value", "gap"},
    "ote": {"optimal", "trade", "entry"},
    "po3": {"power", "amd", "accumulation", "manipulation", "distribution"},
    "amd": {"power", "accumulation", "manipulation", "distribution"},
    "mll": {"maximum", "loss", "limit"},
    "dll": {"daily", "loss", "limit"},
    "smt": {"divergence"},
    "pd": {"premium", "discount"},
    "htf": {"higher", "timeframe"},
    "mnq": {"micro", "contract"},
    "tc": {"combine"},
}


def _query_tokens(text: str) -> set[str]:
    toks = _tokens(text)
    for t in list(toks):
        toks |= _SYNONYMS.get(t, set())
    return toks


def _parse(body: str) -> tuple[dict, str]:
    """Split simple ``key: value`` frontmatter from the body. No YAML dependency."""
    meta: dict[str, str] = {}
    if body.startswith("---\n"):
        end = body.find("\n---", 4)
        if end > 0:
            for line in body[4:end].splitlines():
                if ":" in line:
                    k, _, v = line.partition(":")
                    meta[k.strip()] = v.strip()
            body = body[end + 4:].lstrip("\n")
    return meta, body


def _safe_files(root: Path) -> list[Path]:
    if not root.is_dir():
        return []
    resolved = root.resolve()
    out: list[Path] = []
    for path in sorted(root.glob("*.md")):
        try:
            if path.is_symlink() or not path.is_file():
                continue
            if resolved not in path.resolve().parents:
                continue
            if path.stat().st_size > _MAX_FILE_BYTES:
                continue
        except OSError:
            continue
        out.append(path)
    return out


def load_chunks(root: Path | None = None) -> tuple[list[Chunk], dict[str, str]]:
    """Return (chunks, {note filename: sha256}). Notes without an allowed classification are skipped."""
    root = root or notes_dir()
    chunks: list[Chunk] = []
    hashes: dict[str, str] = {}
    for path in _safe_files(root):
        try:
            raw = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        meta, body = _parse(raw)
        cls = meta.get("classification", "")
        if cls not in _ALLOWED_CLASSES or meta.get("type") in {"ledger-entry", "proposal"}:
            continue
        hashes[path.name] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        title = path.stem
        sections: list[tuple[str, list[str]]] = [(title, [])]
        for line in body.splitlines():
            if line.startswith("## "):
                sections.append((line[3:].strip(), []))
            elif line.startswith("# ") and len(sections) == 1 and not sections[0][1]:
                continue
            else:
                sections[-1][1].append(line)
        for heading, lines in sections:
            text = "\n".join(lines).strip()
            if len(text) < 40 or heading.casefold() in {"sources", "open questions for pedro"}:
                continue
            toks = _tokens(title + " " + heading + " " + text)
            chunks.append(Chunk(path.name, heading, cls, text, frozenset(toks)))
    return chunks, hashes


def _score(q: set[str], c: Chunk) -> float:
    if not q:
        return 0.0
    overlap = q & c.tokens
    if not overlap:
        return 0.0
    name_t = _tokens(c.note.replace("-", " "))
    head_t = _tokens(c.heading)
    score = len(overlap) + 3 * len(q & name_t) + 2 * len(q & head_t)
    if c.classification == "PEDRO DIRECT DECISION":
        score += 1  # his own rules outrank educator text on a tie
    return score / (1 + 0.15 * (len(q) - len(overlap)))


def retrieve_research_notes(query: str, *, max_chunks: int = 4, max_chars: int = 4500, min_score: float = 4.0) -> NoteSelection:
    """Return a bounded, labelled selection, or EMPTY when nothing relevant enough is found.

    Never raises for I/O or parsing problems: the assistant must work without notes.
    """
    if max_chunks < 1 or max_chars < 1:
        raise ValueError("max_chunks and max_chars must be positive")
    try:
        chunks, hashes = load_chunks()
    except Exception:  # fail open: no notes, assistant still answers
        return EMPTY
    q = _query_tokens(query)
    ranked = sorted(((_score(q, c), c) for c in chunks), key=lambda r: (-r[0], r[1].note, r[1].heading))
    parts: list[str] = []
    sources: list[str] = []
    digests: list[str] = []
    classes: list[str] = []
    used = len(HEADER)
    per_chunk = max(600, max_chars // max_chunks)
    for score, c in ranked:
        if score < min_score or len(parts) >= max_chunks:
            break
        body = c.text if len(c.text) <= per_chunk else c.text[:per_chunk].rsplit(" ", 1)[0] + " ..."
        part = f"[RESEARCH NOTE: {c.note} | section: {c.heading} | classification: {c.classification}]\n{body}"
        if used + len(part) + 2 > max_chars + len(HEADER):
            continue
        parts.append(part)
        used += len(part) + 2
        if c.note not in sources:
            sources.append(c.note)
            digests.append(hashes.get(c.note, ""))
            classes.append(c.classification)
    if not parts:
        return EMPTY
    return NoteSelection(HEADER + "\n\n" + "\n\n".join(parts), tuple(sources), tuple(digests), tuple(classes))
