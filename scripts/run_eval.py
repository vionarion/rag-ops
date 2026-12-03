#!/usr/bin/env python3
"""Retrieval + faithfulness eval harness.

Retrieval: hit@k and MRR against eval/questions.jsonl (expected_doc must be
hit by hybrid_search within the top-k results).

Faithfulness: optional LLM-as-judge pass. For a sample of questions, asks the
configured LLM (via LLM_API_BASE) whether the generated answer is supported
by the retrieved context, scored 0/0.5/1. Skipped (and clearly reported as
skipped) if no LLM endpoint responds, instead of silently faking a number.

Writes metrics.json and prints a results table for the README.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from ragops import llm  # noqa: E402
from ragops.search import hybrid_search  # noqa: E402

TOP_K = 5
JUDGE_PROMPT = (
    "Context:\n{context}\n\nQuestion: {question}\nAnswer: {answer}\n\n"
    "Is the answer fully supported by the context, with no invented facts? "
    "Reply with exactly one token: yes, partial, or no."
)


def load_questions() -> list[dict]:
    path = ROOT / "eval" / "questions.jsonl"
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def retrieval_eval(questions: list[dict]) -> dict:
    hits_at = {1: 0, 3: 0, 5: 0}
    rr_sum = 0.0
    misses = []
    for q in questions:
        results = hybrid_search(q["question"], top_k=TOP_K)
        paths = [r.doc_path for r in results]
        rank = None
        for i, p in enumerate(paths):
            if p == q["expected_doc"]:
                rank = i + 1
                break
        if rank:
            rr_sum += 1.0 / rank
            for k in hits_at:
                if rank <= k:
                    hits_at[k] += 1
        else:
            misses.append(q["id"])
    n = len(questions)
    return {
        "n_questions": n,
        "hit_at_1": hits_at[1] / n,
        "hit_at_3": hits_at[3] / n,
        "hit_at_5": hits_at[5] / n,
        "mrr": rr_sum / n,
        "misses": misses,
    }


def faithfulness_eval(questions: list[dict], sample_size: int = 50) -> dict:
    sample = questions[:sample_size]
    scores = []
    skipped = False
    for q in sample:
        results = hybrid_search(q["question"], top_k=TOP_K)
        context = "\n\n".join(r.text for r in results)
        answer_prompt = (
            f"Context:\n{context}\n\nQuestion: {q['question']}\nAnswer concisely using only the context."
        )
        answer = llm.chat([{"role": "user", "content": answer_prompt}])
        if not answer:
            skipped = True
            break
        verdict = llm.chat(
            [{"role": "user", "content": JUDGE_PROMPT.format(context=context, question=q["question"], answer=answer)}],
            max_tokens=5,
        ).lower()
        if "yes" in verdict:
            scores.append(1.0)
        elif "partial" in verdict:
            scores.append(0.5)
        elif "no" in verdict:
            scores.append(0.0)
    if skipped or not scores:
        return {"status": "skipped", "reason": "no LLM endpoint available (LLM_API_BASE unreachable)"}
    return {"status": "ok", "n_judged": len(scores), "faithfulness": sum(scores) / len(scores)}


def main() -> None:
    questions = load_questions()
    t0 = time.time()
    retrieval = retrieval_eval(questions)
    retrieval_dt = time.time() - t0

    t1 = time.time()
    faithfulness = faithfulness_eval(questions)
    faithfulness_dt = time.time() - t1

    metrics = {
        "retrieval": retrieval,
        "faithfulness": faithfulness,
        "timing_seconds": {"retrieval_eval": round(retrieval_dt, 1), "faithfulness_eval": round(faithfulness_dt, 1)},
    }
    out_path = ROOT / "eval" / "metrics.json"
    out_path.write_text(json.dumps(metrics, indent=2))

    print(json.dumps(metrics, indent=2))

    print("\n| metric | value |")
    print("|---|---|")
    print(f"| questions | {retrieval['n_questions']} |")
    print(f"| hit@1 | {retrieval['hit_at_1']:.2f} |")
    print(f"| hit@3 | {retrieval['hit_at_3']:.2f} |")
    print(f"| hit@5 | {retrieval['hit_at_5']:.2f} |")
    print(f"| MRR | {retrieval['mrr']:.3f} |")
    if faithfulness.get("status") == "ok":
        print(f"| faithfulness (LLM-judge, n={faithfulness['n_judged']}) | {faithfulness['faithfulness']:.2f} |")
    else:
        print(f"| faithfulness | skipped: {faithfulness.get('reason')} |")


if __name__ == "__main__":
    main()
