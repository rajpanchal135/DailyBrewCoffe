"""Offline tests for cache management and concurrent Auto-Judge endpoints."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.brewbuddy import cache
from app.db import get_connection, init_db
from app.main import app


def test_chat_cache_stats_and_clear(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_file = tmp_path / "cache_test.db"
    init_db(db_file)
    conn = get_connection(db_file)
    cache.set_cached_answer(conn, "How much caffeine?", "150 mg", country="IN")
    conn.close()

    monkeypatch.setattr("app.routers.chat.get_connection", lambda: get_connection(db_file))
    client = TestClient(app)

    stats = client.get("/api/chat/cache")
    assert stats.status_code == 200
    assert stats.json()["total_entries"] == 1

    cleared = client.delete("/api/chat/cache")
    assert cleared.status_code == 200
    assert cleared.json()["cleared"] == 1

    stats_after = client.get("/api/chat/cache")
    assert stats_after.json()["total_entries"] == 0


def test_auto_judge_endpoint_with_mocked_llm(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    scored = [
        {
            "index": 0,
            "question": "How much caffeine?",
            "expected": "150 mg",
            "baseline": {
                "question": "How much caffeine?",
                "answer": "150 mg",
                "input_tokens": 900,
                "output_tokens": 10,
                "latency_s": 1.0,
                "model": "gemini-3.5-flash-lite",
                "good": None,
            },
            "optimized": {
                "question": "How much caffeine?",
                "answer": "150 mg",
                "input_tokens": 200,
                "output_tokens": 10,
                "latency_s": 0.4,
                "model": "gemini-3.5-flash-lite",
                "good": None,
            },
        }
    ]
    (tmp_path / "results_scored.json").write_text(json.dumps(scored), encoding="utf-8")

    monkeypatch.setattr("eval.judge.EVAL_DIR", tmp_path)
    monkeypatch.setattr(
        "app.brewbuddy.llm.call_llm",
        lambda system, user, model=None: ("PASS: Matches 150 mg.", 50, 8),
    )

    client = TestClient(app)
    resp = client.post("/api/eval/judge")
    assert resp.status_code == 200
    data = resp.json()
    assert data["summary"]["baseline"]["good_answers"] == 1
    assert data["summary"]["optimized"]["good_answers"] == 1
    assert "PASS:" in data["results"][0]["optimized"]["judge_reason"]


def test_checkout_creates_real_order_and_is_searchable(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_file = tmp_path / "checkout_test.db"
    init_db(db_file)
    monkeypatch.setattr("app.routers.orders.get_connection", lambda: get_connection(db_file))
    client = TestClient(app)

    bad = client.post(
        "/api/orders/checkout",
        json={
            "customer_name": "Test User",
            "customer_phone": "1234567",
            "pincode": "560034",
            "product_name": "Daily Brew Classic Cold Brew",
            "unit_price": 540,
            "quantity": 1,
            "promo_code": "BREW15",
        },
    )
    assert bad.status_code == 400

    res = client.post(
        "/api/orders/checkout",
        json={
            "customer_name": "Aarav S",
            "customer_phone": "+91 99887-76655",
            "pincode": "560034",
            "product_name": "Daily Brew Classic Cold Brew",
            "unit_price": 540,
            "quantity": 1,
            "promo_code": "BREW15",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["discount_applied"] == 81.0
    assert body["order"]["total"] == 459.0
    assert body["order"]["status"] == "packed"
    oid = body["order"]["order_id"]

    found = client.get(f"/api/orders/search?q={oid}")
    assert found.status_code == 200
    assert found.json()["orders"][0]["order_id"] == oid


def test_chat_logs_persisted_in_sqlite(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_file = tmp_path / "logs_test.db"
    init_db(db_file)
    monkeypatch.setattr("app.routers.chat.get_connection", lambda: get_connection(db_file))
    monkeypatch.setattr("app.brewbuddy.optimized.get_connection", lambda: get_connection(db_file))
    client = TestClient(app)

    r = client.post("/api/chat/optimized", json={"question": "Where is my order?", "country": "IN"})
    assert r.status_code == 200

    logs_resp = client.get("/api/chat/logs")
    assert logs_resp.status_code == 200
    data = logs_resp.json()
    assert data["total_queries"] == 1
    assert data["logs"][0]["question"] == "Where is my order?"
    assert data["logs"][0]["route_used"] == "skipped"
    assert data["logs"][0]["input_tokens"] == 0
    assert isinstance(data["logs"][0]["latency_s"], float)
