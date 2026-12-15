"""Run 15-question Baseline vs. Optimized evaluation concurrently and write summary JSONs."""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.brewbuddy import baseline, cost, optimized
from app.db import get_connection

EVAL_DIR = BACKEND_DIR / "eval"


def _eval_baseline_one(q: str) -> dict:
    res = baseline.answer(q)
    res["good"] = None
    return res


def _eval_optimized_one(q: str, use_cache: bool) -> dict:
    conn = get_connection()
    try:
        res = optimized.answer(q, country="IN", conn=conn, use_cache=use_cache)
        res["good"] = None
        return res
    finally:
        conn.close()


def run_evaluation(use_cache: bool = False, mode: str = "all") -> dict:
    questions = [
        line.strip()
        for line in (EVAL_DIR / "questions.txt").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    expected = [
        line.strip()
        for line in (EVAL_DIR / "expected.md").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    baseline_path = EVAL_DIR / "results_baseline.json"
    if mode == "optimized" and baseline_path.exists():
        baseline_results = json.loads(baseline_path.read_text(encoding="utf-8"))
    else:
        with ThreadPoolExecutor(max_workers=5) as pool:
            baseline_results = list(pool.map(_eval_baseline_one, questions))

    with ThreadPoolExecutor(max_workers=5) as pool:
        optimized_results = list(
            pool.map(lambda q: _eval_optimized_one(q, use_cache), questions)
        )

    scored = [
        {
            "index": idx,
            "question": q,
            "expected": expected[idx] if idx < len(expected) else "",
            "baseline": baseline_results[idx],
            "optimized": optimized_results[idx],
        }
        for idx, q in enumerate(questions)
    ]

    summary = {
        "baseline": cost.compute_eval_summary(baseline_results),
        "optimized": cost.compute_eval_summary(optimized_results),
        "cost_formula": "((avg_input_tokens * 1000 / 1e6) * input_usd + (avg_output_tokens * 1000 / 1e6) * output_usd) * usd_to_inr",
    }

    baseline_path.write_text(
        json.dumps(baseline_results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (EVAL_DIR / "results_optimized.json").write_text(
        json.dumps(optimized_results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (EVAL_DIR / "results_scored.json").write_text(
        json.dumps(scored, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    (EVAL_DIR / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return {"summary": summary, "results": scored, "expected": expected}


if __name__ == "__main__":
    out = run_evaluation()
    print(json.dumps(out["summary"], indent=2))
