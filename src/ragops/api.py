from __future__ import annotations

import time

from fastapi import FastAPI
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pydantic import BaseModel
from starlette.responses import Response

from . import llm
from .search import hybrid_search

app = FastAPI(title="rag-ops", description="RAG over Kubernetes + Terraform docs")

REQUESTS = Counter("ragops_requests_total", "Requests to /ask", ["status"])
LATENCY = Histogram("ragops_ask_latency_seconds", "Latency of /ask")
RETRIEVED = Histogram("ragops_retrieved_chunks", "Chunks returned per /ask call")

ANSWER_PROMPT = (
    "You are a platform engineering assistant. Answer the question using ONLY "
    "the context below. Cite sources inline as [n] matching the context blocks. "
    "If the context does not contain the answer, say so.\n\n{context}\n\nQuestion: {question}"
)


class AskRequest(BaseModel):
    question: str
    top_k: int = 5


class Citation(BaseModel):
    n: int
    doc_path: str
    doc_title: str
    section: str
    source: str


class AskResponse(BaseModel):
    answer: str
    citations: list[Citation]


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/ask", response_model=AskResponse)
def ask(req: AskRequest):
    start = time.time()
    try:
        results = hybrid_search(req.question, top_k=req.top_k)
        RETRIEVED.observe(len(results))
        context = "\n\n".join(f"[{i + 1}] ({r.doc_title} - {r.section})\n{r.text}" for i, r in enumerate(results))
        prompt = ANSWER_PROMPT.format(context=context, question=req.question)
        answer = llm.chat([{"role": "user", "content": prompt}])
        if not answer:
            answer = "LLM unavailable; here are the most relevant sources."
        citations = [
            Citation(n=i + 1, doc_path=r.doc_path, doc_title=r.doc_title, section=r.section, source=r.source)
            for i, r in enumerate(results)
        ]
        REQUESTS.labels(status="ok").inc()
        return AskResponse(answer=answer, citations=citations)
    except Exception:
        REQUESTS.labels(status="error").inc()
        raise
    finally:
        LATENCY.observe(time.time() - start)
