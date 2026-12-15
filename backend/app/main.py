"""FastAPI application entry point for Daily Brew Support Suite."""

from __future__ import annotations

from contextlib import asynccontextmanager
import os

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.db import init_db
from app.routers import chat, eval as eval_router, orders, tickets


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Daily Brew Support Suite API",
    version="1.0.0",
    lifespan=lifespan,
)

allowed_origins = [
    origin.strip()
    for origin in os.getenv(
        "ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    if request.url.path.startswith(("/api/orders", "/api/tickets")):
        response.headers["Cache-Control"] = "no-store"
    return response

app.include_router(chat.router, prefix="/api/chat", tags=["chat"])
app.include_router(orders.router, prefix="/api", tags=["orders"])
app.include_router(tickets.router, prefix="/api/tickets", tags=["tickets"])
app.include_router(eval_router.router, prefix="/api/eval", tags=["eval"])


@app.get("/api/health")
def health():
    settings = get_settings()
    return {
        "status": "ok",
        "provider": settings.llm_provider,
        "today_override": settings.today_override,
    }


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return Response(status_code=204)
