"""Offline tests for safety, intent detection, and optimized pipeline (mocked LLM)."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.brewbuddy import optimized, safety
from app.db import get_connection, init_db


def test_intent_detectors() -> None:
    assert safety.is_angry_customer("This is ridiculous, my bottle arrived leaking everywhere!") is True
    assert safety.is_medical_question("I am pregnant, can I drink cold brew?") is True
    assert safety.is_off_topic_question("Who won yesterday's IPL match?") is True
    assert safety.is_order_status_question("Where is my order?") is True
    assert safety.is_order_status_question("How long does shipping take?") is False
    assert safety.is_order_status_question("Where is my order and is coffee safe in pregnancy?") is False
    assert safety.is_order_status_question("Where is my order and how much caffeine is in cold brew?") is False


def test_enforce_medical_safety_appends_doctor_advice() -> None:
    out = safety.enforce_medical_safety("Cold brew has 150 mg caffeine.", "I am pregnant, is it safe?")
    assert "consult your doctor" in out.lower()


def test_optimized_skips_llm_on_routine_order_status(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    db_file = tmp_path / "test.db"
    init_db(db_file)
    conn = get_connection(db_file)

    monkeypatch.setattr(
        "app.brewbuddy.llm.call_llm",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("LLM must not be called")),
    )
    try:
        res = optimized.answer("Where is my order?", country="IN", conn=conn, use_cache=False)
        assert res["route_used"] == "skipped"
        assert res["input_tokens"] == 0
        assert res["output_tokens"] == 0
        assert res["answer"] == safety.ORDER_HANDOVER_MESSAGE
    finally:
        conn.close()
