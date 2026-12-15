"""Provider-agnostic httpx LLM wrapper with retries and real token extraction."""

from __future__ import annotations

import time
from typing import Any

import httpx

from app.config import get_settings

_PLACEHOLDERS = {
    "",
    "your_free_gemini_api_key_here",
    "your_free_groq_api_key_here",
    "your_api_key_here",
}


def call_llm(
    system: str,
    user: str,
    model: str | None = None,
    timeout_s: float = 30.0,
) -> tuple[str, int, int]:
    """Call configured LLM provider via httpx and return (text, input_tokens, output_tokens)."""
    settings = get_settings()
    api_key = settings.llm_api_key
    if api_key in _PLACEHOLDERS:
        raise ValueError(
            "LLM_API_KEY is missing or unset. Set a valid key in backend/.env."
        )

    provider = settings.llm_provider
    chosen_model = model or settings.small_model

    last_exc: Exception | None = None
    for attempt in range(4):
        try:
            with httpx.Client(timeout=timeout_s) as client:
                if provider == "gemini":
                    return _call_gemini(client, api_key, chosen_model, system, user)
                if provider in ("groq", "openai"):
                    return _call_openai_compat(client, provider, api_key, chosen_model, system, user)
                if provider == "anthropic":
                    return _call_anthropic(client, api_key, chosen_model, system, user)
                raise ValueError(f"Unsupported LLM_PROVIDER: {provider}")
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            if status_code in (429, 500, 503) and attempt < 3:
                retry_hdr = exc.response.headers.get("retry-after")
                if retry_hdr and retry_hdr.isdigit():
                    delay = min(max(int(retry_hdr), 2), 60)
                else:
                    delay = 15 * (attempt + 1) if status_code == 429 else 2 ** (attempt + 1)
                time.sleep(delay)
                last_exc = exc
                continue
            raise
        except httpx.TimeoutException as exc:
            if attempt < 3:
                time.sleep(2 ** (attempt + 1))
                last_exc = exc
                continue
            raise

    if last_exc:
        raise last_exc
    raise RuntimeError("LLM call failed unexpectedly.")


def _call_gemini(
    client: httpx.Client, api_key: str, model: str, system: str, user: str
) -> tuple[str, int, int]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload: dict[str, Any] = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {"temperature": 0.2},
    }
    if "2.5" in model:
        payload["generationConfig"]["thinkingConfig"] = {"thinkingBudget": 0}
    else:
        payload["generationConfig"]["thinkingConfig"] = {"thinkingLevel": "MINIMAL"}

    headers = {"x-goog-api-key": api_key, "Content-Type": "application/json"}
    resp = client.post(url, headers=headers, json=payload)
    resp.raise_for_status()
    data = resp.json()

    candidates = data.get("candidates") or []
    text = ""
    if candidates:
        parts = candidates[0].get("content", {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts).strip()

    usage = data.get("usageMetadata") or {}
    in_tok = int(usage.get("promptTokenCount", 0) or 0)
    out_tok = int(usage.get("candidatesTokenCount", 0) or 0) + int(
        usage.get("thoughtsTokenCount", 0) or 0
    )
    return text, in_tok, out_tok


def _call_openai_compat(
    client: httpx.Client, provider: str, api_key: str, model: str, system: str, user: str
) -> tuple[str, int, int]:
    url = (
        "https://api.groq.com/openai/v1/chat/completions"
        if provider == "groq"
        else "https://api.openai.com/v1/chat/completions"
    )
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    resp = client.post(url, headers=headers, json=payload)
    resp.raise_for_status()
    data = resp.json()

    text = ((data.get("choices") or [{}])[0].get("message", {}).get("content") or "").strip()
    usage = data.get("usage") or {}
    in_tok = int(usage.get("prompt_tokens", 0) or 0)
    out_tok = int(usage.get("completion_tokens", 0) or 0)
    return text, in_tok, out_tok


def _call_anthropic(
    client: httpx.Client, api_key: str, model: str, system: str, user: str
) -> tuple[str, int, int]:
    url = "https://api.anthropic.com/v1/messages"
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": 512,
        "temperature": 0.2,
        "system": system,
        "messages": [{"role": "user", "content": user}],
    }
    resp = client.post(url, headers=headers, json=payload)
    resp.raise_for_status()
    data = resp.json()

    content = data.get("content") or []
    text = "".join(b.get("text", "") for b in content if b.get("type") == "text").strip()
    usage = data.get("usage") or {}
    in_tok = int(usage.get("input_tokens", 0) or 0)
    out_tok = int(usage.get("output_tokens", 0) or 0)
    return text, in_tok, out_tok
