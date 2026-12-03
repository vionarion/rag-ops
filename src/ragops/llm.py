from __future__ import annotations

import httpx

from .config import settings


def chat(messages: list[dict], max_tokens: int = 500, timeout: float = 60.0) -> str:
    """Call an OpenAI-compatible chat endpoint (a local litellm proxy by
    default). Returns empty string on any failure so callers can degrade
    gracefully instead of crashing the request path."""
    if not settings.llm_api_base:
        return ""
    headers = {"Content-Type": "application/json"}
    if settings.llm_api_key:
        headers["Authorization"] = f"Bearer {settings.llm_api_key}"
    try:
        resp = httpx.post(
            f"{settings.llm_api_base}/chat/completions",
            headers=headers,
            json={"model": settings.llm_model, "messages": messages, "max_tokens": max_tokens},
            timeout=timeout,
        )
        resp.raise_for_status()
        return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        return ""
