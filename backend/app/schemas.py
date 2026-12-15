"""Pydantic v2 request and response schemas for Daily Brew Support Suite."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=0, max_length=1000)
    country: Literal["IN", "AE"] = "IN"


class BaselineChatRequest(BaseModel):
    question: str = Field(..., min_length=0, max_length=1000)


class ChatResponse(BaseModel):
    question: str
    answer: str
    input_tokens: int
    output_tokens: int
    latency_s: float
    route_used: Literal["baseline", "cached", "skipped", "small", "big"]
    model: str = ""
    retrieved_ids: list[str] = Field(default_factory=list)
    cost_inr: float = 0.0
    country: str = "IN"


class OrderOut(BaseModel):
    order_id: str
    customer_phone: str
    customer_name: str
    created_at: str
    status: str
    courier: str | None = None
    awb: str | None = None
    pincode: str
    items: str
    total: float


class OrderSearchResponse(BaseModel):
    query: str
    matched_by: str | None = None
    matched_order_id: str | None = None
    orders: list[OrderOut]
    delayed_order_ids: list[str] = Field(default_factory=list)
    open_ticket_count: int = 0


class DelayedOrderOut(OrderOut):
    days_since_order: int


class MultiTicketCustomerOut(BaseModel):
    customer_phone: str
    open_count: int
    ticket_ids: list[str]


class TicketOut(BaseModel):
    ticket_id: str
    customer_phone: str
    created_at: str
    channel: str
    message: str
    status: str
    reply_draft: str = ""
    latest_order: OrderOut | None = None
    suggested_reply: str = ""
    is_delayed: bool = False
    open_ticket_count: int = 0


class DraftUpdateRequest(BaseModel):
    reply_draft: str = Field(..., max_length=2000)
    status: Literal["open", "closed"] | None = None


class EvalScoreUpdate(BaseModel):
    index: int = Field(..., ge=0, le=14)
    version: Literal["baseline", "optimized"]
    good: bool


class CheckoutRequest(BaseModel):
    customer_name: str = Field(..., min_length=2, max_length=80)
    customer_phone: str = Field(..., min_length=7, max_length=20)
    pincode: str = Field(..., min_length=4, max_length=10)
    product_name: str = Field(..., min_length=2, max_length=120)
    unit_price: float = Field(..., gt=0, le=10000)
    quantity: int = Field(..., ge=1, le=20)
    promo_code: str = Field(default="", max_length=20)


class CheckoutResponse(BaseModel):
    order: OrderOut
    discount_applied: float
    message: str
