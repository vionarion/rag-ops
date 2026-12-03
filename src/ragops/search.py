"""Hybrid retrieval: vector (pgvector HNSW, cosine) + full-text (tsvector/BM25-ish
via ts_rank), merged with Reciprocal Rank Fusion. RRF is used instead of a
cross-encoder reranker to stay inside the ~1.5GB RAM budget on kai2."""
from __future__ import annotations

from dataclasses import dataclass

from .db import connect
from .embed import embed_query

RRF_K = 60
CANDIDATE_LIMIT = 30


@dataclass
class SearchResult:
    doc_path: str
    doc_title: str
    section: str
    source: str
    text: str
    score: float


def _vector_candidates(cur, query_vec: str, limit: int) -> list[tuple[int, dict]]:
    cur.execute(
        """
        SELECT id, source, doc_path, doc_title, section, text
        FROM chunks
        ORDER BY embedding <=> %s::vector
        LIMIT %s
        """,
        (query_vec, limit),
    )
    rows = cur.fetchall()
    cols = ["id", "source", "doc_path", "doc_title", "section", "text"]
    return [(r[0], dict(zip(cols, r))) for r in rows]


def _fts_candidates(cur, query: str, limit: int) -> list[tuple[int, dict]]:
    cur.execute(
        """
        SELECT id, source, doc_path, doc_title, section, text
        FROM chunks
        WHERE tsv @@ websearch_to_tsquery('english', %s)
        ORDER BY ts_rank(tsv, websearch_to_tsquery('english', %s)) DESC
        LIMIT %s
        """,
        (query, query, limit),
    )
    rows = cur.fetchall()
    cols = ["id", "source", "doc_path", "doc_title", "section", "text"]
    return [(r[0], dict(zip(cols, r))) for r in rows]


def hybrid_search(query: str, top_k: int = 5) -> list[SearchResult]:
    qvec = "[" + ",".join(f"{x:.6f}" for x in embed_query(query)) + "]"
    with connect() as conn, conn.cursor() as cur:
        vec_hits = _vector_candidates(cur, qvec, CANDIDATE_LIMIT)
        fts_hits = _fts_candidates(cur, query, CANDIDATE_LIMIT)

    scores: dict[int, float] = {}
    rows: dict[int, dict] = {}
    for rank, (cid, row) in enumerate(vec_hits):
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (RRF_K + rank + 1)
        rows[cid] = row
    for rank, (cid, row) in enumerate(fts_hits):
        scores[cid] = scores.get(cid, 0.0) + 1.0 / (RRF_K + rank + 1)
        rows.setdefault(cid, row)

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:top_k]
    return [
        SearchResult(
            doc_path=rows[cid]["doc_path"],
            doc_title=rows[cid]["doc_title"],
            section=rows[cid]["section"],
            source=rows[cid]["source"],
            text=rows[cid]["text"],
            score=score,
        )
        for cid, score in ranked
    ]
