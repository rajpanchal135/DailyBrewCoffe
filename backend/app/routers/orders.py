"""Order search and operational flag endpoints."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query

from app.db import get_connection
from app.schemas import (
    CheckoutRequest,
    CheckoutResponse,
    DelayedOrderOut,
    MultiTicketCustomerOut,
    OrderSearchResponse,
)
from app.support import flags, search

router = APIRouter()


@router.get("/orders/search", response_model=OrderSearchResponse)
def search_orders_endpoint(q: str = Query(default="", max_length=100)):
    conn = get_connection()
    try:
        orders, matched_by, matched_oid = search.search_orders(conn, q)
        delayed_ids = [o["order_id"] for o in orders if flags.is_order_delayed(o)]
        open_cnt = flags.count_open_tickets(conn, orders[0]["customer_phone"]) if orders else 0
        return {
            "query": q,
            "matched_by": matched_by,
            "matched_order_id": matched_oid,
            "orders": orders,
            "delayed_order_ids": delayed_ids,
            "open_ticket_count": open_cnt,
        }
    finally:
        conn.close()


@router.get("/flags/delayed", response_model=list[DelayedOrderOut])
def delayed_orders_endpoint():
    conn = get_connection()
    try:
        return flags.get_delayed_orders(conn)
    finally:
        conn.close()


@router.get("/flags/multi-ticket", response_model=list[MultiTicketCustomerOut])
def multi_ticket_endpoint():
    conn = get_connection()
    try:
        return flags.get_multi_ticket_customers(conn)
    finally:
        conn.close()


@router.post("/orders/checkout", response_model=CheckoutResponse)
def checkout_order(req: CheckoutRequest):
    norm_phone = search.normalize_phone(req.customer_phone)
    if len(norm_phone) < 10:
        raise HTTPException(status_code=400, detail="Please enter a valid 10-digit phone number.")

    subtotal = round(req.unit_price * req.quantity, 2)
    promo = req.promo_code.strip().upper()
    discount = round(subtotal * 0.15, 2) if promo == "BREW15" else 0.0
    total = round(subtotal - discount, 2)
    created_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    items_str = f"{req.product_name.strip()} x{req.quantity}"

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT COALESCE(MAX(CAST(SUBSTR(order_id, 3) AS INTEGER)), 10234) FROM orders WHERE order_id LIKE 'DB%'"
        ).fetchone()
        next_num = int(row[0]) + 1
        order_id = f"DB{next_num}"

        conn.execute(
            """
            INSERT INTO orders (
                order_id, customer_phone, customer_name, created_at,
                status, courier, awb, pincode, items, total
            ) VALUES (?, ?, ?, ?, 'packed', NULL, NULL, ?, ?, ?)
            """,
            (
                order_id,
                norm_phone,
                req.customer_name.strip(),
                created_at,
                req.pincode.strip(),
                items_str,
                total,
            ),
        )
        conn.commit()
        order_obj = {
            "order_id": order_id,
            "customer_phone": norm_phone,
            "customer_name": req.customer_name.strip(),
            "created_at": created_at,
            "status": "packed",
            "courier": None,
            "awb": None,
            "pincode": req.pincode.strip(),
            "items": items_str,
            "total": total,
        }
        return {
            "order": order_obj,
            "discount_applied": discount,
            "message": f"Order {order_id} placed successfully!",
        }
    finally:
        conn.close()
