"""Offline tests for token cost calculation and eval summary."""

from __future__ import annotations

from app.brewbuddy import cost


def test_compute_cost_inr_hand_math() -> None:
    # gemini-3.5-flash-lite: $0.30/1M in, $2.50/1M out, rate 84.0
    # 1,000,000 in + 1,000,000 out = $2.80 * 84 = ₹235.20
    c = cost.compute_cost_inr(1_000_000, 1_000_000, "gemini-3.5-flash-lite", usd_inr_rate=84.0)
    assert c == 235.2


def test_eval_summary_includes_zero_token_rows() -> None:
    rows = [
        {"input_tokens": 300, "output_tokens": 30, "latency_s": 0.9, "model": "gemini-3.5-flash-lite", "good": True},
        {"input_tokens": 0, "output_tokens": 0, "latency_s": 0.0, "model": "", "good": True},
        {"input_tokens": 0, "output_tokens": 0, "latency_s": 0.0, "model": "", "good": False},
    ]
    summary = cost.compute_eval_summary(rows, usd_inr_rate=84.0)
    assert summary["avg_input_tokens"] == 100.0
    assert summary["avg_output_tokens"] == 10.0
    assert summary["good_answers"] == 2
    assert summary["total"] == 3
