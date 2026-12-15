"""Baseline Brew Buddy: full KB stuffed into every prompt using BIG_MODEL."""

from __future__ import annotations

import time

from app.brewbuddy import cost, kb_loader, llm
from app.config import get_settings

BASELINE_SYSTEM_PROMPT = (
    "You are Brew Buddy, Daily Brew's friendly customer support assistant. "
    "Answer ONLY using the Knowledge Base provided below. "
    "If the answer is not in the Knowledge Base, say you are not sure and offer to connect with our support team. "
    "Never give medical advice. For pregnancy, heart conditions, or medication questions, advise the customer to consult their doctor. "
    "Keep answers concise and accurate."
)


def answer(question: str, country: str = "IN") -> dict:
    settings = get_settings()
    entries = kb_loader.load_kb(country)
    kb_text = "\n".join(f"[{e['id']} | {e['topic']}] {e['text']}" for e in entries)
    system = f"{BASELINE_SYSTEM_PROMPT}\n\nKnowledge Base:\n{kb_text}"

    t0 = time.perf_counter()
    text, in_tok, out_tok = llm.call_llm(system, question, model=settings.big_model)
    latency_s = round(time.perf_counter() - t0, 3)

    return {
        "question": question,
        "answer": text,
        "input_tokens": in_tok,
        "output_tokens": out_tok,
        "latency_s": latency_s,
        "route_used": "baseline",
        "model": settings.big_model,
        "retrieved_ids": [e["id"] for e in entries],
        "cost_inr": cost.compute_cost_inr(in_tok, out_tok, settings.big_model),
        "country": country.upper(),
    }
