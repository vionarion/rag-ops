"""Integration test: needs a live Postgres+pgvector reachable via the
POSTGRES_* env vars (see docker-compose.yml / CI service container).
Skips cleanly if the database is not reachable, so `pytest` still works
without Docker for the pure-logic tests in test_chunk.py."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from ragops import db  # noqa: E402
from ragops.embed import embed_texts  # noqa: E402
from ragops.search import hybrid_search  # noqa: E402


@pytest.fixture(scope="module")
def seeded_db():
    try:
        db.init_schema()
    except Exception as exc:
        pytest.skip(f"no postgres available: {exc}")
    db.clear_chunks()
    texts = [
        "A Kubernetes Deployment manages a ReplicaSet of Pods and rolls out updates.",
        "A Terraform resource block declares one infrastructure object such as an AWS instance.",
        "A Terraform backend determines where Terraform stores its state file.",
    ]
    vecs = embed_texts(texts)
    db.insert_chunks(
        [
            {
                "source": "kubernetes" if i == 0 else "terraform",
                "doc_path": f"doc{i}.md",
                "doc_title": f"Doc {i}",
                "section": "body",
                "chunk_index": 0,
                "text": t,
                "embedding": v,
            }
            for i, (t, v) in enumerate(zip(texts, vecs))
        ]
    )
    yield


def test_hybrid_search_finds_relevant_chunk(seeded_db):
    results = hybrid_search("How does a Deployment manage Pods?", top_k=3)
    assert results
    assert results[0].doc_path == "doc0.md"


def test_hybrid_search_terraform_state(seeded_db):
    results = hybrid_search("Where does Terraform store state?", top_k=3)
    assert any(r.doc_path == "doc2.md" for r in results)
