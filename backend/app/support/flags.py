"""Operational flags: delayed shipments (>7d) and multi-open-ticket customers."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime

from app.config import get_settings


def _resolve_today(today: date | str | None = None) -> date:
    if isinstance(today, date) and not isinstance(today, datetime):
        return today
    if isinstance(today, datetime):
        return today.date()
    if isinstance(today, str) and today.strip():
        return date.fromisoformat(today.strip()[:10])
    return get_settings().today_date


def days_since_order(created_at: str, today: date | str | None = None) -> int:
    ref = _resolve_today(today)
    order_date = datetime.fromisoformat(str(created_at)).date()
    return (ref - order_date).days


def is_order_delayed(order: dict, today: date | str | None = None) -> bool:
    if str(order.get("status", "")).lower() != "shipped":
        return False
    return days_since_order(str(order["created_at"]), today) > 7


def get_delayed_orders(conn: sqlite3.Connection, today: date | str | None = None) -> list[dict]:
    """Return all shipped orders older than 7 days relative to today."""
    rows = conn.execute(
        """
        SELECT order_id, customer_phone, customer_name, created_at,
               status, courier, awb, pincode, items, total
        FROM orders
        WHERE status = 'shipped'
        ORDER BY created_at ASC
        """
    ).fetchall()
    ref = _resolve_today(today)
    delayed: list[dict] = []
    for r in rows:
        item = dict(r)
        age = days_since_order(item["created_at"], ref)
        if age > 7:
            item["days_since_order"] = age
            delayed.append(item)
    return delayed


def get_multi_ticket_customers(conn: sqlite3.Connection) -> list[dict]:
    """Return customers with >1 open ticket via GROUP BY HAVING COUNT(*) > 1."""
    rows = conn.execute(
        """
        SELECT customer_phone, COUNT(*) AS open_count, GROUP_CONCAT(ticket_id) AS ticket_ids
        FROM tickets
        WHERE status = 'open'
        GROUP BY customer_phone
        HAVING COUNT(*) > 1
        ORDER BY open_count DESC, customer_phone ASC
        """
    ).fetchall()
    return [
        {
            "customer_phone": r["customer_phone"],
            "open_count": int(r["open_count"]),
            "ticket_ids": sorted((r["ticket_ids"] or "").split(",")),
        }
        for r in rows
    ]


def count_open_tickets(conn: sqlite3.Connection, phone: str) -> int:
    row = conn.execute(
        "SELECT COUNT(*) AS cnt FROM tickets WHERE customer_phone = ? AND status = 'open'",
        (phone,),
    ).fetchone()
    return int(row["cnt"]) if row else 0
