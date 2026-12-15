"""Unified order search by Order ID, phone, or AWB."""

from __future__ import annotations

import re
import sqlite3


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if not digits:
        return ""
    return digits[-10:] if len(digits) > 10 else digits


def get_orders_by_phone(conn: sqlite3.Connection, phone: str) -> list[dict]:
    norm = normalize_phone(phone)
    if not norm:
        return []
    rows = conn.execute(
        """
        SELECT order_id, customer_phone, customer_name, created_at,
               status, courier, awb, pincode, items, total
        FROM orders
        WHERE customer_phone = ?
        ORDER BY created_at DESC
        """,
        (norm,),
    ).fetchall()
    return [dict(r) for r in rows]


def search_orders(conn: sqlite3.Connection, query: str) -> tuple[list[dict], str | None, str | None]:
    """Auto-detect order_id, AWB, or phone and return (all customer orders newest-first, matched_by, matched_order_id)."""
    raw = (query or "").strip()
    if not raw:
        return [], None, None

    # 1. Order ID (e.g. DB10231)
    row = conn.execute(
        "SELECT order_id, customer_phone FROM orders WHERE order_id = ?",
        (raw,),
    ).fetchone()
    if row is not None:
        return get_orders_by_phone(conn, row["customer_phone"]), "order_id", row["order_id"]

    # 2. AWB (e.g. DL883201)
    row = conn.execute(
        "SELECT order_id, customer_phone FROM orders WHERE awb = ? AND awb IS NOT NULL",
        (raw,),
    ).fetchone()
    if row is not None:
        return get_orders_by_phone(conn, row["customer_phone"]), "awb", row["order_id"]

    # 3. Phone (10 digits, strips +91 / formatting)
    digits = re.sub(r"\D", "", raw)
    if len(digits) >= 7 and not re.search(r"[a-zA-Z]", raw):
        norm = normalize_phone(raw)
        orders = get_orders_by_phone(conn, norm)
        return orders, ("phone" if orders else None), None

    return [], None, None
