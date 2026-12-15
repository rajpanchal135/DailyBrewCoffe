"""SQLite answer cache keyed by country and normalized question."""

from __future__ import annotations

import re
import sqlite3
from datetime import datetime, timezone


def normalize_cache_key(question: str, country: str = "IN") -> str:
    cleaned = re.sub(r"[^a-z0-9\s]", " ", (question or "").lower())
    norm = re.sub(r"\s+", " ", cleaned).strip()
    return f"{country.upper()}:{norm}"


def get_cached_answer(conn: sqlite3.Connection, question: str, country: str = "IN") -> str | None:
    key = normalize_cache_key(question, country)
    row = conn.execute(
        "SELECT answer FROM answer_cache WHERE normalized_question = ?",
        (key,),
    ).fetchone()
    if row is None:
        return None
    conn.execute(
        "UPDATE answer_cache SET hits = hits + 1 WHERE normalized_question = ?",
        (key,),
    )
    conn.commit()
    return str(row["answer"])


def set_cached_answer(
    conn: sqlite3.Connection, question: str, answer: str, country: str = "IN"
) -> None:
    key = normalize_cache_key(question, country)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute(
        """
        INSERT INTO answer_cache (normalized_question, answer, created_at, hits)
        VALUES (?, ?, ?, 1)
        ON CONFLICT(normalized_question) DO UPDATE SET
            answer = excluded.answer,
            hits = answer_cache.hits + 1
        """,
        (key, answer, now),
    )
    conn.commit()
