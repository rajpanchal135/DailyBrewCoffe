"""Knowledge base loader with IN/AE country overlay support."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from app.config import BACKEND_DIR


def load_countries() -> dict:
    """Load country metadata from backend/config/countries.json."""
    cfg_path = BACKEND_DIR / "config" / "countries.json"
    return json.loads(cfg_path.read_text(encoding="utf-8"))


@lru_cache(maxsize=4)
def load_kb(country: str = "IN") -> tuple[dict, ...]:
    """Load base KB JSONs and apply country overlay if configured."""
    base_dir = BACKEND_DIR / "kb"
    entries_by_id: dict[str, dict] = {}
    for p in sorted(base_dir.glob("kb-*.json")):
        item = json.loads(p.read_text(encoding="utf-8"))
        entries_by_id[item["id"]] = item

    countries_cfg = load_countries().get("countries", {})
    overlay_rel = (countries_cfg.get(country.upper()) or {}).get("overlay_dir")
    if overlay_rel:
        overlay_dir = BACKEND_DIR / overlay_rel
        if overlay_dir.exists():
            for p in sorted(overlay_dir.glob("kb-*.json")):
                item = json.loads(p.read_text(encoding="utf-8"))
                entries_by_id[item["id"]] = item

    return tuple(entries_by_id[k] for k in sorted(entries_by_id))
