"""BM25Plus retriever with Hinglish/domain expansion and low-confidence detection."""

from __future__ import annotations

import re
from functools import lru_cache

from rank_bm25 import BM25Plus

from app.brewbuddy.kb_loader import load_kb

HINGLISH_SYNONYMS: dict[str, list[str]] = {
    "kitne": ["how", "many", "days"],
    "din": ["days", "shelf", "life"],
    "chalega": ["days", "finish", "within", "refrigerated", "fresh"],
    "chalegi": ["days", "finish", "within", "refrigerated", "fresh"],
    "kitna": ["how", "much"],
    "kaise": ["how", "make", "brew", "prepare"],
    "banaye": ["make", "brew", "prepare"],
    "banate": ["make", "brew", "prepare"],
    "hota": ["has", "contains"],
    "hai": ["is"],
    "chhoot": ["off", "discount", "offer", "free"],
    "me": ["in"],
    "mein": ["in"],
    "khulne": ["opened"],
    "baad": ["after", "once"],
    "fridge": ["refrigerated", "fridge"],
    "thanda": ["cold", "refrigerated"],
    "paani": ["water"],
    "doodh": ["milk"],
    "bhejoge": ["ship", "delivery"],
    "kab": ["when", "days"],
    "aayega": ["delivery"],
    "kahan": ["where"],
    "paise": ["price", "cost"],
    "keemat": ["price", "cost"],
    "muft": ["free"],
    "dawai": ["medicine"],
    "pet": ["pregnancy"],
    "shipping": ["ship", "delivery", "shipping"],
    "take": ["takes", "days"],
    "long": ["days", "business"],
    "arrived": ["arrives", "damaged"],
    "leaking": ["damaged", "leaking"],
    "broken": ["damaged"],
    "expiry": ["finish", "within", "days", "fresh"],
    "vegan": ["dairy", "vegetarian"],
    "price": ["cost", "costs"],
}

UNKNOWN_QUALIFIERS = {"decaf", "decaffeinated", "matcha", "espresso", "pods", "capsules", "franchise"}


def tokenize(text: str, expand: bool = False) -> list[str]:
    """Lowercase, strip punctuation, and optionally expand Hinglish/domain tokens."""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", text.lower())
    tokens = [t for t in cleaned.split() if t]
    if not expand:
        return tokens
    out: list[str] = []
    for tok in tokens:
        out.append(tok)
        if tok in HINGLISH_SYNONYMS:
            out.extend(HINGLISH_SYNONYMS[tok])
    return out


@lru_cache(maxsize=4)
def _build_index(country: str) -> tuple[tuple[dict, ...], BM25Plus]:
    entries = load_kb(country)
    corpus = [tokenize(f"{e['topic']} {e['text']}", expand=False) for e in entries]
    return entries, BM25Plus(corpus)


def retrieve(
    question: str,
    country: str = "IN",
    top_k: int = 3,
    always_include_safety: bool = True,
) -> tuple[list[dict], bool, float]:
    """Return (retrieved_entries, low_confidence, top_score)."""
    entries, bm25 = _build_index(country.upper())
    q_tokens = tokenize(question, expand=True)

    if not q_tokens:
        selected = list(entries[:top_k])
        top_score = 0.0
        low_confidence = True
    else:
        scores = bm25.get_scores(q_tokens)
        ranked = sorted(range(len(entries)), key=lambda i: float(scores[i]), reverse=True)
        top_score = float(scores[ranked[0]]) if ranked else 0.0
        selected = [entries[i] for i in ranked[:top_k]]

        combined_text = " ".join(e["text"].lower() for e in selected)
        raw_tokens = set(tokenize(question, expand=False))
        missing_qualifier = any(
            qual in raw_tokens and qual not in combined_text for qual in UNKNOWN_QUALIFIERS
        )
        low_confidence = top_score < 1.0 or missing_qualifier

    if always_include_safety:
        by_id = {e["id"]: e for e in entries}
        if "kb-003" in by_id and all(e["id"] != "kb-003" for e in selected):
            selected.append(by_id["kb-003"])

    return selected, low_confidence, round(top_score, 3)
