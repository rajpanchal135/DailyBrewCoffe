"""Offline tests for delayed (>7d) and multi-open-ticket flags."""

from __future__ import annotations

from pathlib import Path

from app.support import flags, replies
from scripts.generate_data import write_csvs
from scripts.seed_db import seed_database


def test_delayed_flag_boundary() -> None:
    today = "2026-11-27"
    # 2026-11-20 -> 7 days (NOT > 7)
    assert flags.is_order_delayed({"status": "shipped", "created_at": "2026-11-20T10:00:00"}, today) is False
    # 2026-11-19 -> 8 days (> 7 -> FLAGGED)
    assert flags.is_order_delayed({"status": "shipped", "created_at": "2026-11-19T10:00:00"}, today) is True
    # Delivered 20 days ago -> NOT delayed
    assert flags.is_order_delayed({"status": "delivered", "created_at": "2026-11-07T10:00:00"}, today) is False


def test_seeded_db_has_delayed_and_multi_tickets(tmp_path: Path) -> None:
    o_csv, t_csv = write_csvs(tmp_path)
    db_file = tmp_path / "test.db"
    seed_database(db_file, o_csv, t_csv)
    from app.db import get_connection
    conn = get_connection(db_file)
    try:
        delayed = flags.get_delayed_orders(conn, "2026-11-27")
        assert len(delayed) >= 45
        multi = flags.get_multi_ticket_customers(conn)
        assert any(c["customer_phone"] == "9876500011" and c["open_count"] >= 2 for c in multi)
    finally:
        conn.close()


def test_suggested_replies_never_emit_none_or_refund_promise() -> None:
    returned_order = {
        "order_id": "DB10234",
        "customer_name": "Meera S",
        "status": "returned",
        "courier": "Delhivery",
        "awb": "DL883355",
        "items": "Cold Brew 6-pack x1",
    }
    text = replies.build_suggested_reply(returned_order)
    assert "None" not in text
    assert "refund" not in text.lower()
