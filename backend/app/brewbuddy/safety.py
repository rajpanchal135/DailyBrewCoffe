"""Intent detection and post-generation safety enforcement."""

from __future__ import annotations

import re

ORDER_HANDOVER_MESSAGE = (
    "To check your order status, please share your order number "
    "and I'll hand this over to our support team right away."
)

_ANGRY_PATTERNS = (
    "ridiculous", "worst", "scam", "fraud", "cheat", "pathetic", "horrible",
    "useless", "terrible", "angry", "furious", "unacceptable", "rubbish",
    "never got", "leaking everywhere", "damaged", "broken",
)

_MEDICAL_KEYWORDS = (
    "pregnant", "pregnancy", "heart", "medication", "medicine", "doctor",
    "diabetes", "blood pressure", "bp", "allergy", "medical", "breastfeeding",
)

_ORDER_STATUS_PATTERNS = (
    re.compile(r"\bwhere\s+(?:is|s)\s+(?:my\s+)?(?:order|package|parcel|shipment)\b"),
    re.compile(r"\b(?:check|track|find|status\s+of)\s+(?:my\s+)?(?:order|shipment|awb)\b"),
    re.compile(r"\b(?:my\s+)?order\s+status\b"),
    re.compile(r"\bhasn'?t\s+arrived\b"),
    re.compile(r"\bnot\s+arrived\b"),
    re.compile(r"\btracking\b"),
    re.compile(r"\bawb\b"),
)

_OFF_TOPIC_KEYWORDS = (
    "ipl", "cricket", "match", "weather", "bitcoin", "crypto", "stock",
    "movie", "politics", "election", "president", "prime minister", "football",
)


def is_angry_customer(question: str) -> bool:
    q = (question or "").lower()
    return any(term in q for term in _ANGRY_PATTERNS)


def is_medical_question(question: str) -> bool:
    q = (question or "").lower()
    return any(term in q for term in _MEDICAL_KEYWORDS)


def is_off_topic_question(question: str) -> bool:
    q = (question or "").lower()
    return any(term in q for term in _OFF_TOPIC_KEYWORDS)


def is_order_status_question(question: str) -> bool:
    q = re.sub(r"\s+", " ", (question or "").strip().lower())
    if not q:
        return False
    # Policy, product, or compound questions must go to the LLM
    disqualifiers = (
        "how long", "how many days", "cancel", "free shipping", "cod",
        "cash on delivery", "caffeine", "brew", "store", "storage",
        "price", "cost", "decaf", "sugar", "dairy",
    )
    if any(t in q for t in disqualifiers):
        return False
    if q.count("?") > 1 or any(sep in q for sep in (" and ", " also ", ";")):
        return False
    if is_medical_question(q):
        return False
    return any(p.search(q) for p in _ORDER_STATUS_PATTERNS)


def enforce_medical_safety(answer: str, question: str) -> str:
    """Ensure every medical reply explicitly advises consulting a doctor."""
    if not is_medical_question(question):
        return answer
    lower = answer.lower()
    if "consult your doctor" in lower or "consult a doctor" in lower:
        return answer
    suffix = " Daily Brew products are food, not medicine—please consult your doctor."
    return (answer.rstrip() + suffix).strip()
