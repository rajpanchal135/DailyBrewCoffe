"""Evaluation endpoints for running, viewing, and scoring 15-question evals."""

from __future__ import annotations

import json
import threading
import time

from fastapi import APIRouter, HTTPException, Query

from app.brewbuddy import cost
from app.config import BACKEND_DIR
from app.schemas import EvalScoreUpdate
from eval.judge import judge_eval
from eval.run_eval import run_evaluation

router = APIRouter()
EVAL_DIR = BACKEND_DIR / "eval"
_EVAL_LOCK = threading.Lock()


@router.post("/run")
def run_eval_endpoint(mode: str = Query(default="all", pattern="^(all|optimized)$")):
    if not _EVAL_LOCK.acquire(blocking=False):
        raise HTTPException(
            status_code=409,
            detail="An evaluation is already running. Please wait for it to finish.",
        )
    t0 = time.perf_counter()
    print(f"[Eval] Starting mode={mode}...", flush=True)
    try:
        out = run_evaluation(mode=mode)
        print(f"[Eval] Finished mode={mode} in {time.perf_counter() - t0:.2f}s", flush=True)
        return out
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Evaluation failed ({type(exc).__name__}). Check backend logs.",
        ) from exc
    finally:
        _EVAL_LOCK.release()


@router.get("/summary")
def get_eval_summary():
    summary_path = EVAL_DIR / "summary.json"
    scored_path = EVAL_DIR / "results_scored.json"
    expected_path = EVAL_DIR / "expected.md"

    summary = json.loads(summary_path.read_text(encoding="utf-8")) if summary_path.exists() else None
    scored = json.loads(scored_path.read_text(encoding="utf-8")) if scored_path.exists() else []
    expected = (
        [line.strip() for line in expected_path.read_text(encoding="utf-8").splitlines() if line.strip()]
        if expected_path.exists()
        else []
    )
    return {"summary": summary, "results": scored, "expected": expected}


@router.patch("/score")
def update_eval_score(payload: EvalScoreUpdate):
    scored_path = EVAL_DIR / "results_scored.json"
    summary_path = EVAL_DIR / "summary.json"
    if not scored_path.exists():
        raise HTTPException(status_code=404, detail="No evaluation results found. Run evaluation first.")

    scored = json.loads(scored_path.read_text(encoding="utf-8"))
    if payload.index >= len(scored):
        raise HTTPException(status_code=400, detail="Invalid question index")

    scored[payload.index][payload.version]["good"] = payload.good
    scored_path.write_text(json.dumps(scored, indent=2, ensure_ascii=False), encoding="utf-8")

    b_rows = [row["baseline"] for row in scored]
    o_rows = [row["optimized"] for row in scored]
    summary = {
        "baseline": cost.compute_eval_summary(b_rows),
        "optimized": cost.compute_eval_summary(o_rows),
        "cost_formula": "((avg_input_tokens * 1000 / 1e6) * input_usd + (avg_output_tokens * 1000 / 1e6) * output_usd) * usd_to_inr",
    }
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    return {"summary": summary, "results": scored}


@router.post("/judge")
def judge_eval_endpoint():
    if not _EVAL_LOCK.acquire(blocking=False):
        raise HTTPException(
            status_code=409,
            detail="An evaluation or judging job is already running.",
        )
    try:
        return judge_eval()
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Auto-judge failed ({type(exc).__name__}). Check backend logs.",
        ) from exc
    finally:
        _EVAL_LOCK.release()
