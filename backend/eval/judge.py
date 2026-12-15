"""Concurrent LLM-as-a-judge scorer using SMALL_MODEL."""

from __future__ import annotations

import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.brewbuddy import cost, llm
from app.config import get_settings

EVAL_DIR = BACKEND_DIR / "eval"

JUDGE_PROMPT = (
    "You are a strict QA evaluator for Daily Brew. "
    "Compare the Assistant Answer against the Expected Criteria. "
    "Reply with a single line starting with 'PASS:' or 'FAIL:' followed by a 1-sentence reason."
)


def _judge_one(task: tuple[int, str, str, str, str], model: str) -> tuple[int, str, bool, str]:
    idx, version, question, expected, answer = task
    prompt = (
        f"Question: {question}\n"
        f"Expected Criteria: {expected}\n"
        f"Assistant Answer: {answer}"
    )
    verdict, _, _ = llm.call_llm(JUDGE_PROMPT, prompt, model=model)
    return idx, version, verdict.upper().startswith("PASS"), verdict


def judge_eval() -> dict:
    settings = get_settings()
    scored_path = EVAL_DIR / "results_scored.json"
    if not scored_path.exists():
        raise FileNotFoundError("No evaluation results found. Run evaluation first.")

    scored = json.loads(scored_path.read_text(encoding="utf-8"))
    tasks: list[tuple[int, str, str, str, str]] = []
    for row in scored:
        for version in ("baseline", "optimized"):
            tasks.append(
                (
                    row["index"],
                    version,
                    row["question"],
                    row["expected"],
                    row[version]["answer"],
                )
            )

    with ThreadPoolExecutor(max_workers=5) as pool:
        outcomes = list(pool.map(lambda t: _judge_one(t, settings.small_model), tasks))

    for idx, version, is_pass, verdict in outcomes:
        scored[idx][version]["good"] = is_pass
        scored[idx][version]["judge_reason"] = verdict

    scored_path.write_text(json.dumps(scored, indent=2, ensure_ascii=False), encoding="utf-8")
    summary = {
        "baseline": cost.compute_eval_summary([r["baseline"] for r in scored]),
        "optimized": cost.compute_eval_summary([r["optimized"] for r in scored]),
        "cost_formula": "((avg_input_tokens * 1000 / 1e6) * input_usd + (avg_output_tokens * 1000 / 1e6) * output_usd) * usd_to_inr",
    }
    (EVAL_DIR / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    expected = [row["expected"] for row in scored]
    return {"summary": summary, "results": scored, "expected": expected}


if __name__ == "__main__":
    print(json.dumps(judge_eval()["summary"], indent=2))
