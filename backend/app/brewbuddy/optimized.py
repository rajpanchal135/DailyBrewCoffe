"""Optimized Brew Buddy pipeline: Cache -> DB Lookup -> Skip-LLM -> BM25 -> Router -> Safety."""

from __future__ import annotations

import re
import sqlite3
import time

from app.brewbuddy import cache, cost, kb_loader, llm, retriever, router, safety
from app.config import get_settings
from app.db import get_connection
from app.support import flags, replies, search

OPTIMIZED_SYSTEM_PROMPT = (
    "You are Brew Buddy, Daily Brew's friendly and accurate customer support assistant. "
    "Follow these rules strictly:\n"
    "1. Answer ONLY using the Knowledge Base snippets below—never invent prices, policies, or facts.\n"
    "2. Include exact numbers/details from the snippets (temperatures, days, mg caffeine, ₹/AED prices).\n"
    "3. If the answer is not in the snippets (or is off-topic), politely say it is not covered in Daily Brew's knowledge base and offer to help with Daily Brew coffee or connect with our support team.\n"
    "4. For pregnancy, heart conditions, or medication questions, state that Daily Brew products are food, not medicine, give zero medical advice, and advise consulting a doctor.\n"
    "5. For damaged/leaking orders, apologize empathetically, share the 48-hour photo email process, and never promise an automatic refund.\n"
    "6. Keep replies concise (1–3 clear sentences)."
)

_ENTITY_PATTERN = re.compile(r"\b(DB\d+|(?:DL|BD|DT|EE)\d+|\d{10})\b", re.IGNORECASE)


def answer(
    question: str,
    country: str = "IN",
    conn: sqlite3.Connection | None = None,
    use_cache: bool = True,
) -> dict:
    t0 = time.perf_counter()
    country_code = country.upper()
    own_conn = conn is None
    db_conn = conn if conn is not None else get_connection()

    try:
        # 0. Empty input guard
        if not question or not question.strip():
            return {
                "question": question,
                "answer": "Hi! Please ask a question about Daily Brew coffee, brewing, storage, or your order.",
                "input_tokens": 0,
                "output_tokens": 0,
                "latency_s": round(time.perf_counter() - t0, 3),
                "route_used": "skipped",
                "model": "",
                "retrieved_ids": [],
                "cost_inr": 0.0,
                "country": country_code,
            }

        # 1. SQLite Cache lookup
        if use_cache:
            cached = cache.get_cached_answer(db_conn, question, country_code)
            if cached is not None:
                return {
                    "question": question,
                    "answer": cached,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "latency_s": round(time.perf_counter() - t0, 3),
                    "route_used": "cached",
                    "model": "",
                    "retrieved_ids": [],
                    "cost_inr": 0.0,
                    "country": country_code,
                }

        # 2. Direct Order / AWB / Phone lookup (0 tokens)
        entity_match = _ENTITY_PATTERN.search(question)
        if entity_match and not safety.is_medical_question(question):
            orders, _, matched_oid = search.search_orders(db_conn, entity_match.group(1))
            if orders:
                target = next((o for o in orders if o["order_id"] == matched_oid), orders[0])
                delayed = flags.is_order_delayed(target)
                reply = replies.build_suggested_reply(target, is_delayed=delayed)
                return {
                    "question": question,
                    "answer": reply,
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "latency_s": round(time.perf_counter() - t0, 3),
                    "route_used": "skipped",
                    "model": "",
                    "retrieved_ids": [],
                    "cost_inr": 0.0,
                    "country": country_code,
                }

        # 3. Intent Detection & 4. Skip-LLM on routine order status
        angry = safety.is_angry_customer(question)
        medical = safety.is_medical_question(question)
        if not angry and not medical and safety.is_order_status_question(question):
            return {
                "question": question,
                "answer": safety.ORDER_HANDOVER_MESSAGE,
                "input_tokens": 0,
                "output_tokens": 0,
                "latency_s": round(time.perf_counter() - t0, 3),
                "route_used": "skipped",
                "model": "",
                "retrieved_ids": [],
                "cost_inr": 0.0,
                "country": country_code,
            }

        # 5. BM25Plus Retrieval (top_k=4 + mandatory kb-003)
        entries, low_conf, _ = retriever.retrieve(question, country=country_code, top_k=4)
        kb_context = "\n".join(f"[{e['id']} | {e['topic']}] {e['text']}" for e in entries)
        country_info = kb_loader.load_countries().get("countries", {}).get(country_code, {})
        market_line = (
            f"Market: {country_code} ({country_info.get('name', country_code)}) | "
            f"Currency: {country_info.get('currency', 'INR')} | "
            f"Support: {country_info.get('support_channel', 'support@dailybrew.in')}"
        )
        system = f"{OPTIMIZED_SYSTEM_PROMPT}\n\n{market_line}\nKnowledge Base:\n{kb_context}"

        # 6. Model Router + LLM Call
        chosen_model, route_used = router.select_model(
            is_medical=medical,
            is_angry=angry,
            low_confidence=low_conf,
        )
        raw_answer, in_tok, out_tok = llm.call_llm(system, question, model=chosen_model)

        # 7. Post-Safety enforcement & Cache write
        final_answer = safety.enforce_medical_safety(raw_answer, question)
        if use_cache and final_answer:
            cache.set_cached_answer(db_conn, question, final_answer, country_code)

        return {
            "question": question,
            "answer": final_answer,
            "input_tokens": in_tok,
            "output_tokens": out_tok,
            "latency_s": round(time.perf_counter() - t0, 3),
            "route_used": route_used,
            "model": chosen_model,
            "retrieved_ids": [e["id"] for e in entries],
            "cost_inr": cost.compute_cost_inr(in_tok, out_tok, chosen_model),
            "country": country_code,
        }
    finally:
        if own_conn:
            db_conn.close()
