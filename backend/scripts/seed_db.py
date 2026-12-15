"""Seed SQLite database from backend/data/orders.csv and tickets.csv."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.config import get_settings
from app.db import get_connection, init_db


def seed_database(
    db_path: Path | None = None,
    orders_csv: Path | None = None,
    tickets_csv: Path | None = None,
) -> tuple[int, int]:
    settings = get_settings()
    target_db = db_path or settings.db_path
    o_csv = orders_csv or (BACKEND_DIR / "data" / "orders.csv")
    t_csv = tickets_csv or (BACKEND_DIR / "data" / "tickets.csv")

    if str(target_db) != ":memory:" and target_db.exists():
        target_db.unlink()

    init_db(target_db)
    conn = get_connection(target_db)
    try:
        with o_csv.open("r", encoding="utf-8", newline="") as f:
            order_rows = [
                (
                    r["order_id"].strip(),
                    r["customer_phone"].strip(),
                    r["customer_name"].strip(),
                    r["created_at"].strip(),
                    r["status"].strip().lower(),
                    r["courier"].strip() or None,
                    r["awb"].strip() or None,
                    r["pincode"].strip(),
                    r["items"].strip(),
                    float(r["total"]),
                )
                for r in csv.DictReader(f)
            ]
        conn.executemany(
            """
            INSERT INTO orders (
                order_id, customer_phone, customer_name, created_at,
                status, courier, awb, pincode, items, total
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            order_rows,
        )

        with t_csv.open("r", encoding="utf-8", newline="") as f:
            ticket_rows = [
                (
                    r["ticket_id"].strip(),
                    r["customer_phone"].strip(),
                    r["created_at"].strip(),
                    r["channel"].strip().lower(),
                    r["message"].strip(),
                    r["status"].strip().lower(),
                    "",
                )
                for r in csv.DictReader(f)
            ]
        conn.executemany(
            """
            INSERT INTO tickets (
                ticket_id, customer_phone, created_at, channel, message, status, reply_draft
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            ticket_rows,
        )
        conn.commit()
        return len(order_rows), len(ticket_rows)
    finally:
        conn.close()


if __name__ == "__main__":
    n_orders, n_tickets = seed_database()
    print(f"Seeded dailybrew.db with {n_orders} orders and {n_tickets} tickets")
