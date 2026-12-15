"""Offline tests for BM25Okapi retriever, Hinglish expansion, and AE overlay."""

from __future__ import annotations

from app.brewbuddy.kb_loader import load_kb
from app.brewbuddy.retriever import retrieve


def test_hinglish_shelf_life_retrieves_kb001() -> None:
    entries, _, _ = retrieve("cold brew kitne din chalega?", country="IN", top_k=3)
    assert "kb-001" in [e["id"] for e in entries]


def test_hinglish_caffeine_retrieves_kb005() -> None:
    entries, _, _ = retrieve("instant coffee me kitna caffeine hota hai?", country="IN", top_k=3)
    assert "kb-005" in [e["id"] for e in entries]


def test_unknown_qualifier_decaf_flags_low_confidence() -> None:
    _, low_conf, _ = retrieve("Do you sell decaf coffee?", country="IN", top_k=3)
    assert low_conf is True


def test_ae_country_overlay_replaces_shipping_kb() -> None:
    kb_ae = {e["id"]: e for e in load_kb("AE")}
    assert "AED" in kb_ae["kb-013"]["text"]
    assert "Dubai" in kb_ae["kb-004"]["text"]
    assert "dubai-support@dailybrew.in" in kb_ae["kb-015"]["text"]


def test_leaking_order_and_shipping_retrieve_exact_entries() -> None:
    entries_leak, _, _ = retrieve("My cold brew bottle arrived leaking everywhere!", country="IN", top_k=4)
    assert "kb-016" in [e["id"] for e in entries_leak]

    entries_ship, _, _ = retrieve("Do I get free shipping if I buy one Cold Brew 6-pack?", country="IN", top_k=4)
    ids_ship = [e["id"] for e in entries_ship]
    assert "kb-006" in ids_ship
    assert "kb-013" in ids_ship
