"""Chat endpoints for Baseline vs. Optimized Brew Buddy."""

from __future__ import annotations

from datetime import datetime, timezone
import json

from fastapi import APIRouter, HTTPException, Query

from app.brewbuddy import baseline, optimized
from app.db import get_connection
from app.schemas import BaselineChatRequest, ChatRequest, ChatResponse

router = APIRouter()


def _log_chat(res: dict) -> None:
    conn = get_connection()
    try:
        conn.execute(
            """
            INSERT INTO chat_logs (
                question, answer, route_used, model, country,
                input_tokens, output_tokens, latency_s, cost_inr,
                retrieved_ids, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                res["question"],
                res["answer"],
                res["route_used"],
                res.get("model", ""),
                res.get("country", "IN"),
                int(res["input_tokens"]),
                int(res["output_tokens"]),
                float(res["latency_s"]),
                float(res.get("cost_inr", 0.0)),
                json.dumps(res.get("retrieved_ids", [])),
                datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            ),
        )
        conn.commit()
    finally:
        conn.close()


@router.post("/baseline", response_model=ChatResponse)
def chat_baseline(req: BaselineChatRequest):
    try:
        res = baseline.answer(req.question)
        _log_chat(res)
        return res
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/optimized", response_model=ChatResponse)
def chat_optimized(req: ChatRequest):
    try:
        res = optimized.answer(req.question, country=req.country)
        _log_chat(res)
        return res
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/logs")
def get_chat_logs(limit: int = Query(default=50, ge=1, le=200)):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT * FROM chat_logs ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        agg = conn.execute(
            """
            SELECT COUNT(*) AS total_queries,
                   COALESCE(SUM(input_tokens), 0) AS total_input_tokens,
                   COALESCE(SUM(output_tokens), 0) AS total_output_tokens,
                   COALESCE(SUM(cost_inr), 0.0) AS total_cost_inr,
                   COALESCE(AVG(latency_s), 0.0) AS avg_latency_s
            FROM chat_logs
            """
        ).fetchone()
        logs = []
        for r in rows:
            item = dict(r)
            item["retrieved_ids"] = json.loads(item["retrieved_ids"] or "[]")
            logs.append(item)
        return {
            "total_queries": int(agg["total_queries"]),
            "total_input_tokens": int(agg["total_input_tokens"]),
            "total_output_tokens": int(agg["total_output_tokens"]),
            "total_cost_inr": round(float(agg["total_cost_inr"]), 6),
            "avg_latency_s": round(float(agg["avg_latency_s"]), 3),
            "logs": logs,
        }
    finally:
        conn.close()


@router.get("/cache")
def get_cache_stats():
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT normalized_question, hits, created_at FROM answer_cache ORDER BY hits DESC, created_at DESC LIMIT 25"
        ).fetchall()
        total_entries = conn.execute("SELECT COUNT(*) FROM answer_cache").fetchone()[0]
        total_hits = conn.execute("SELECT COALESCE(SUM(hits), 0) FROM answer_cache").fetchone()[0]
        return {
            "total_entries": int(total_entries),
            "total_hits": int(total_hits),
            "entries": [dict(r) for r in rows],
        }
    finally:
        conn.close()


@router.delete("/cache")
def clear_cache():
    conn = get_connection()
    try:
        deleted = conn.execute("DELETE FROM answer_cache").rowcount
        conn.commit()
        return {"cleared": int(deleted or 0)}
    finally:
        conn.close()
