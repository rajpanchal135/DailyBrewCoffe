"""Offline security and architecture hardening tests."""

from __future__ import annotations

from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.brewbuddy import llm
from app.main import app


def test_gemini_api_key_sent_in_header_not_url(monkeypatch: pytest.MonkeyPatch) -> None:
    """API key must be passed in x-goog-api-key header, never in URL query params."""
    captured: dict = {}

    class FakeResp:
        status_code = 200

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {
                "candidates": [{"content": {"parts": [{"text": "OK"}]}}],
                "usageMetadata": {"promptTokenCount": 5, "candidatesTokenCount": 2},
            }

    class FakeClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        def __enter__(self):
            return self

        def __exit__(self, *args) -> None:
            return None

        def post(self, url, headers=None, params=None, json=None):
            captured["url"] = url
            captured["headers"] = headers or {}
            captured["params"] = params
            return FakeResp()

    monkeypatch.setattr("app.config._reload_env", lambda: None)
    monkeypatch.setattr(llm.httpx, "Client", FakeClient)
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("LLM_API_KEY", "secret-test-key-xyz")

    text, in_tok, out_tok = llm.call_llm("sys", "hi", model="gemini-3.5-flash-lite")
    assert text == "OK"
    assert in_tok == 5 and out_tok == 2
    assert captured["headers"].get("x-goog-api-key") == "secret-test-key-xyz"
    assert not captured["params"]
    assert "secret-test-key-xyz" not in captured["url"]


def test_security_headers_and_pii_no_store() -> None:
    """Responses must include security headers, and PII routes must set Cache-Control: no-store."""
    client = TestClient(app)

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.headers.get("X-Content-Type-Options") == "nosniff"
    assert r_health.headers.get("X-Frame-Options") == "DENY"
    assert r_health.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"

    r_orders = client.get("/api/orders/search?q=DB10231")
    assert r_orders.status_code == 200
    assert r_orders.headers.get("Cache-Control") == "no-store"


def test_oversized_input_rejected_and_cors_restricted() -> None:
    """Oversized chat payload must return 422 and untrusted origins must not get ACAO."""
    client = TestClient(app)

    too_long = "a" * 1001
    r_chat = client.post("/api/chat/optimized", json={"question": too_long, "country": "IN"})
    assert r_chat.status_code == 422

    r_cors = client.get("/api/health", headers={"Origin": "https://evil.example.com"})
    assert "access-control-allow-origin" not in {k.lower(): v for k, v in r_cors.headers.items()}
