"""Walk the local doc corpus and yield normalized (source, path, title, text) docs.

The corpus is fetched separately (see scripts/fetch_corpus.sh) via sparse git
clones of the public kubernetes/website and hashicorp/web-unified-docs repos.
It is not committed to this repo; only this reader and the resulting chunks/
embeddings in the database are.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

FRONT_MATTER_RE = re.compile(r"^---\n.*?\n---\n", re.DOTALL)
MDX_IMPORT_RE = re.compile(r"^import .*$", re.MULTILINE)
MDX_COMPONENT_RE = re.compile(r"</?[A-Z][A-Za-z]*[^>]*>")


@dataclass
class RawDoc:
    source: str  # "kubernetes" | "terraform"
    path: str  # path relative to corpus root, used as citation id
    title: str
    text: str


def _clean(text: str) -> str:
    text = FRONT_MATTER_RE.sub("", text, count=1)
    text = MDX_IMPORT_RE.sub("", text)
    text = MDX_COMPONENT_RE.sub("", text)
    return text.strip()


def _title_from(text: str, fallback: str) -> str:
    m = re.search(r"^#\s+(.+)$", text, re.MULTILINE)
    if m:
        return m.group(1).strip()
    fm = re.match(r"^---\n(.*?)\n---", text, re.DOTALL)
    if fm:
        tm = re.search(r'^(?:title|page_title):\s*["\']?(.+?)["\']?\s*$', fm.group(1), re.MULTILINE)
        if tm:
            return tm.group(1).split("|")[0].strip()
    return fallback


def iter_docs(corpus_root: Path) -> list[RawDoc]:
    docs: list[RawDoc] = []

    k8s_root = corpus_root / "k8s-website" / "content" / "en" / "docs"
    for p in sorted(k8s_root.rglob("*.md")):
        raw = p.read_text(encoding="utf-8", errors="ignore")
        if len(raw.strip()) < 200:
            continue
        rel = str(p.relative_to(corpus_root / "k8s-website"))
        docs.append(RawDoc("kubernetes", rel, _title_from(raw, p.stem), _clean(raw)))

    tf_root = corpus_root / "terraform-docs" / "content" / "terraform"
    for p in sorted(tf_root.rglob("*.mdx")):
        raw = p.read_text(encoding="utf-8", errors="ignore")
        if len(raw.strip()) < 200:
            continue
        rel = str(p.relative_to(corpus_root / "terraform-docs"))
        docs.append(RawDoc("terraform", rel, _title_from(raw, p.stem), _clean(raw)))

    return docs
