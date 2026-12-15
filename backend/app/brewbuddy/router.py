"""Small vs Big model routing based on safety and retrieval confidence."""

from __future__ import annotations

from app.config import get_settings


def select_model(
    *,
    is_medical: bool = False,
    is_angry: bool = False,
    low_confidence: bool = False,
) -> tuple[str, str]:
    """Return (model_name, route_used) where route_used is 'small' or 'big'."""
    settings = get_settings()
    if is_medical or is_angry or low_confidence:
        return settings.big_model, "big"
    return settings.small_model, "small"
