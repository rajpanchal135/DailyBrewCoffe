"""Support tickets queue and draft persistence endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.db import get_connection
from app.schemas import DraftUpdateRequest, TicketOut
from app.support import flags, replies, search

router = APIRouter()


@router.get("", response_model=list[TicketOut])
def list_tickets(status: str = Query(default="open", pattern="^(open|closed|all)$")):
    conn = get_connection()
    try:
        if status == "all":
            rows = conn.execute(
                "SELECT * FROM tickets ORDER BY created_at DESC"
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM tickets WHERE status = ? ORDER BY created_at DESC",
                (status,),
            ).fetchall()

        out: list[dict] = []
        for r in rows:
            t = dict(r)
            cust_orders = search.get_orders_by_phone(conn, t["customer_phone"])
            latest = cust_orders[0] if cust_orders else None
            delayed = flags.is_order_delayed(latest) if latest else False
            suggested = replies.build_suggested_reply(latest, is_delayed=delayed)
            open_cnt = flags.count_open_tickets(conn, t["customer_phone"])
            out.append(
                {
                    **t,
                    "latest_order": latest,
                    "suggested_reply": suggested,
                    "is_delayed": delayed,
                    "open_ticket_count": open_cnt,
                }
            )
        return out
    finally:
        conn.close()


@router.put("/{ticket_id}/draft")
def update_ticket_draft(ticket_id: str, payload: DraftUpdateRequest):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT ticket_id FROM tickets WHERE ticket_id = ?",
            (ticket_id,),
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail=f"Ticket {ticket_id} not found")

        if payload.status is not None:
            conn.execute(
                "UPDATE tickets SET reply_draft = ?, status = ? WHERE ticket_id = ?",
                (payload.reply_draft, payload.status, ticket_id),
            )
        else:
            conn.execute(
                "UPDATE tickets SET reply_draft = ? WHERE ticket_id = ?",
                (payload.reply_draft, ticket_id),
            )
        conn.commit()
        return {"ticket_id": ticket_id, "reply_draft": payload.reply_draft, "status": payload.status}
    finally:
        conn.close()
