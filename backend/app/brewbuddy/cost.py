"""Real token cost calculation using backend/config/pricing.json."""

from __future__ import annotations

import json
from functools import lru_cache

from app.config import BACKEND_DIR, get_settings


@lru_cache(maxsize=1)
def load_pricing() -> dict:
    return json.loads((BACKEND_DIR / "config" / "pricing.json").read_text(encoding="utf-8"))


def get_model_rates(model: str) -> tuple[float, float]:
    pricing = load_pricing()
    models = pricing.get("models", {})
    if model in models:
        m = models[model]
        return float(m["input_per_1m_usd"]), float(m["output_per_1m_usd"])
    # Fallback to first configured model rate if custom model name is used
    first = next(iter(models.values()))
    return float(first["input_per_1m_usd"]), float(first["output_per_1m_usd"])


def compute_cost_inr(
    input_tokens: int,
    output_tokens: int,
    model: str,
    usd_inr_rate: float | None = None,
) -> float:
    rate = usd_inr_rate if usd_inr_rate is not None else get_settings().usd_inr_rate
    in_usd, out_usd = get_model_rates(model)
    total_usd = (input_tokens / 1_000_000.0) * in_usd + (output_tokens / 1_000_000.0) * out_usd
    return round(total_usd * rate, 6)


def compute_eval_summary(rows: list[dict], usd_inr_rate: float | None = None) -> dict:
    """Compute averages (including 0-token cached/skipped rows) and cost per 1,000 Qs (INR)."""
    if not rows:
        return {
            "avg_input_tokens": 0.0,
            "avg_output_tokens": 0.0,
            "est_cost_per_1000_inr": 0.0,
            "avg_latency_s": 0.0,
            "good_answers": 0,
            "total": 0,
        }

    n = len(rows)
    avg_in = sum(r["input_tokens"] for r in rows) / n
    avg_out = sum(r["output_tokens"] for r in rows) / n
    avg_lat = sum(r["latency_s"] for r in rows) / n
    total_cost_inr = sum(
        compute_cost_inr(r["input_tokens"], r["output_tokens"], r.get("model", ""), usd_inr_rate)
        for r in rows
    )
    est_per_1k = (total_cost_inr / n) * 1000.0
    good_cnt = sum(1 for r in rows if r.get("good") is True)

    return {
        "avg_input_tokens": round(avg_in, 1),
        "avg_output_tokens": round(avg_out, 1),
        "est_cost_per_1000_inr": round(est_per_1k, 2),
        "avg_latency_s": round(avg_lat, 3),
        "good_answers": good_cnt,
        "total": n,
    }
