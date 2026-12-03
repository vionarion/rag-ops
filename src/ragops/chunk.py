"""Markdown-aware chunking: split on headers, then sub-split long sections by
word count with overlap so no chunk is too big for the embedding model."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .ingest import RawDoc

HEADER_RE = re.compile(r"^(#{1,4})\s+(.+)$", re.MULTILINE)

MAX_WORDS = 220
OVERLAP_WORDS = 40


@dataclass
class Chunk:
    source: str
    doc_path: str
    doc_title: str
    section: str
    text: str
    chunk_index: int


def _split_by_headers(text: str) -> list[tuple[str, str]]:
    matches = list(HEADER_RE.finditer(text))
    if not matches:
        return [("", text)]
    sections: list[tuple[str, str]] = []
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        heading = m.group(2).strip()
        body = text[start:end].strip()
        if body:
            sections.append((heading, body))
    lead = text[: matches[0].start()].strip()
    if lead:
        sections.insert(0, ("", lead))
    return sections


def _word_split(text: str, max_words: int, overlap: int) -> list[str]:
    words = text.split()
    if len(words) <= max_words:
        return [text]
    out = []
    step = max_words - overlap
    for start in range(0, len(words), step):
        piece = words[start : start + max_words]
        if not piece:
            break
        out.append(" ".join(piece))
        if start + max_words >= len(words):
            break
    return out


def chunk_doc(doc: RawDoc) -> list[Chunk]:
    chunks: list[Chunk] = []
    idx = 0
    for heading, body in _split_by_headers(doc.text):
        for piece in _word_split(body, MAX_WORDS, OVERLAP_WORDS):
            if len(piece.split()) < 15:
                continue
            section = heading or doc.title
            prefixed = f"{doc.title} - {section}\n{piece}" if heading else piece
            chunks.append(Chunk(doc.source, doc.path, doc.title, section, prefixed, idx))
            idx += 1
    return chunks
