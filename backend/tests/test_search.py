"""Offline tests for unified order search and phone normalization."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.support import search
from scripts.generate_data import write_csvs
from scripts.seed_db import seed_database


@pytest.fixture()
def seeded_conn(tmp_path: Path):
    o_csv, t_csv = write_csvs(tmp_path)
    db_file = tmp_path / "test.db"
    seed_database(db_file, o_csv, t_csv)
    from app.db import get_connection
    conn = get_connection(db_file)
    yield conn
    conn.close()


def test_search_by_phone_order_id_and_awb(seeded_conn) -> None:
    orders, matched_by, _ = search.search_orders(seeded_conn, "+91 98765-00011")
    assert matched_by == "phone"
    assert [o["order_id"] for o in orders] == ["DB10233", "DB10231"]

    orders2, matched_by2, matched_oid2 = search.search_orders(seeded_conn, "db10231")
    assert matched_by2 == "order_id"
    assert matched_oid2 == "DB10231"
    assert [o["order_id"] for o in orders2] == ["DB10233", "DB10231"]

    orders3, matched_by3, matched_oid3 = search.search_orders(seeded_conn, "dl883201")
    assert matched_by3 == "awb"
    assert matched_oid3 == "DB10231"


def test_empty_and_sqli_search_safe(seeded_conn) -> None:
    for q in ["", "   ", "' OR 1=1 --"]:
        orders, matched_by, matched_oid = search.search_orders(seeded_conn, q)
        assert orders == []
        assert matched_by is None
        assert matched_oid is None
