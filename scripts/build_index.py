#!/usr/bin/env python3
"""Ingest -> chunk -> embed -> store. Run after scripts/fetch_corpus.sh and
`docker compose up -d postgres`."""
from __future__ import annotations

import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ragops import db  # noqa: E402
from ragops.chunk import chunk_doc  # noqa: E402
from ragops.embed import embed_texts  # noqa: E402
from ragops.ingest import iter_docs  # noqa: E402

BATCH = 32


def main() -> None:
    corpus_root = ROOT / "corpus"
    docs = iter_docs(corpus_root)
    print(f"loaded {len(docs)} documents")

    chunks = [c for d in docs for c in chunk_doc(d)]
    print(f"produced {len(chunks)} chunks")

    db.init_schema()
    db.clear_chunks()

    t0 = time.time()
    for i in range(0, len(chunks), BATCH):
        batch = chunks[i : i + BATCH]
        vecs = embed_texts([c.text for c in batch])
        rows = [
            {
                "source": c.source,
                "doc_path": c.doc_path,
                "doc_title": c.doc_title,
                "section": c.section,
                "chunk_index": c.chunk_index,
                "text": c.text,
                "embedding": v,
            }
            for c, v in zip(batch, vecs)
        ]
        db.insert_chunks(rows)
        print(f"  indexed {min(i + BATCH, len(chunks))}/{len(chunks)}")

    dt = time.time() - t0
    print(f"done in {dt:.1f}s, {db.count_chunks()} rows in db")


if __name__ == "__main__":
    main()
