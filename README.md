# rag-ops

A small, self-hosted RAG system over public Kubernetes and Terraform
documentation, built as an AI-platform engineering portfolio piece:
hybrid retrieval, a FastAPI serving layer, Prometheus metrics, a 50-question
eval harness (retrieval + LLM-as-judge faithfulness), and a CI workflow that
fails the build when retrieval quality regresses.

This is a platform/MLOps project, not a model-training one: the interesting
engineering is in chunking, indexing, hybrid search, observability and the
eval-as-a-quality-gate pattern — the kind of work that sits on the DevOps/SRE
side of an AI platform team.

## Architecture

```mermaid
flowchart LR
    subgraph Offline["Offline: build_index.py"]
        A[Docs corpus\nk8s + terraform docs] --> B[Chunker\nheader-aware, 220w + overlap]
        B --> C[Embedder\nfastembed bge-small, CPU]
        C --> D[(Postgres + pgvector)]
    end

    subgraph Online["Online: FastAPI"]
        Q[POST /ask] --> E[Hybrid search]
        E -->|vector cosine, HNSW| D
        E -->|tsvector / ts_rank| D
        E --> F[Reciprocal Rank Fusion]
        F --> G[LLM answer + citations\nvia litellm proxy]
        G --> Q
        Q --> M[/metrics\nprometheus_client/]
    end

    subgraph Eval["eval: run_eval.py + CI"]
        H[40+ Q/A fixtures] --> E
        H --> I[hit@k, MRR]
        G --> J[LLM-as-judge\nfaithfulness]
        I --> K[check_thresholds.py\nfails CI below threshold]
        J --> K
    end
```

## Why hybrid search + RRF, not a cross-encoder reranker

The box this runs on shares ~6GB RAM across several other services, with a
~1.5GB budget for this project. A cross-encoder reranker (even a small one)
adds another resident model and a rerank pass per query for a marginal gain
over RRF-fused vector+BM25 on a corpus this size (~1-2k chunks). RRF fusion
of HNSW cosine search and Postgres full-text (`ts_rank`) was measured to be
"cheap enough" — see Results — so the reranker was left out by design, not
by oversight.

## What's in the corpus

A fixed, small subset of two public docs repos, fetched via sparse git
clones (no full repo download, ~10MB total, see `scripts/fetch_corpus.sh`):

- `kubernetes/website` — Workloads, Services & Networking, Configuration,
  Storage concepts, and the "configure pod container" task docs.
- `hashicorp/web-unified-docs` — Terraform language docs (backend, blocks,
  meta-arguments, modules, state, resources, values, syntax) and the intro/cli
  docs, pinned to the `v1.17.x` content tree.

~250 source pages, chunked into a few thousand passages.

## Running it

```bash
cp .env.example .env            # set a real POSTGRES_PASSWORD
python3 -m venv .venv && .venv/bin/pip install -e ".[dev]"

make fetch                       # sparse-clone the doc subset into ./corpus
make up                          # postgres+pgvector on 127.0.0.1 only
make index                       # ingest -> chunk -> embed -> store
make eval                        # retrieval + faithfulness eval -> eval/metrics.json
make test                        # unit + integration tests

docker compose up -d --build api # FastAPI on 127.0.0.1:8070
curl -s localhost:8070/ask -d '{"question":"What is a Kubernetes Service?"}' \
  -H 'content-type: application/json' | jq
```

`LLM_API_BASE` defaults to a local OpenAI-compatible proxy (e.g. litellm) so
no model API key ever lives in this repo; without one reachable, `/ask`
still returns the retrieved, cited sources and the eval harness reports
faithfulness as explicitly skipped rather than fabricating a score.

## Results

See `eval/metrics.json` for the raw numbers from the last run. Current
numbers (50 questions, top-5 hybrid retrieval, `BAAI/bge-small-en-v1.5` on
CPU):

<!-- RESULTS_TABLE -->

Quality gate thresholds (`scripts/check_thresholds.py`, enforced in CI):
hit@1 ≥ 0.50, hit@3 ≥ 0.75, hit@5 ≥ 0.85, MRR ≥ 0.60, faithfulness ≥ 0.70
(only when the judge actually ran).

## Observability

`/metrics` exposes Prometheus counters/histograms: `ragops_requests_total`
(by status), `ragops_ask_latency_seconds`, `ragops_retrieved_chunks`. Point
any Prometheus instance's scrape config at `127.0.0.1:8070/metrics`; no
Prometheus container is bundled here to keep the RAM footprint down on a
shared box — this is intentionally app-level instrumentation, not a stack.

## Project layout

```
src/ragops/        ingest, chunk, embed, db, search (hybrid/RRF), llm, api
scripts/           fetch_corpus.sh, build_index.py, run_eval.py, check_thresholds.py
eval/              questions.jsonl (50 Q/A with expected source doc), metrics.json
sql/schema.sql     pgvector + tsvector schema, HNSW + GIN indexes
tests/             unit tests (chunking) + integration tests (live db)
.github/workflows/eval.yml   CI: fetch -> index -> eval -> enforce thresholds
```

## Notes on secrets

No secret is ever committed: Postgres password and the LLM proxy key/URL
come from `.env` (gitignored), read via `python-dotenv`; CI uses throwaway
service-container credentials.
