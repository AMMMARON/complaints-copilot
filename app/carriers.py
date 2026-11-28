"""Fictional carrier / airport dictionaries and resolvers."""
from __future__ import annotations

from functools import lru_cache

import yaml

from app.config import CONFIG_DIR
from app.pipeline.normalize import normalize_ar


@lru_cache(maxsize=1)
def _data() -> dict:
    with open(CONFIG_DIR / "carriers.yaml", encoding="utf-8") as f:
        return yaml.safe_load(f)


def carriers() -> list[dict]:
    return _data()["carriers"]


def airports() -> dict:
    return _data()["airports"]


def carrier_by_id(cid: str | None) -> dict | None:
    return next((c for c in carriers() if c["id"] == cid), None)


def carrier_by_code(code: str) -> dict | None:
    return next((c for c in carriers() if c["code"] == code.upper()), None)


@lru_cache(maxsize=1)
def _carrier_aliases() -> list[tuple[str, str]]:
    """(normalized alias, carrier id), longest first so 'طيران الواحة' beats 'الواحة'."""
    out = []
    for c in carriers():
        for a in [c["name_ar"], c["name_en"], *c["variants"]]:
            out.append((normalize_ar(a).lower(), c["id"]))
    return sorted(out, key=lambda x: -len(x[0]))


def find_carrier_in_text(text: str) -> str | None:
    t = normalize_ar(text).lower()
    for alias, cid in _carrier_aliases():
        if alias and alias in t:
            return cid
    return None


def resolve_carrier(name: str | None) -> str | None:
    """Map any written form (Arabic/English/variant/code) to a carrier id."""
    if not name:
        return None
    c = carrier_by_code(name.strip()) if len(name.strip()) == 2 else None
    return c["id"] if c else find_carrier_in_text(name)


@lru_cache(maxsize=1)
def _airport_aliases() -> list[tuple[str, str]]:
    out = []
    for code, a in airports().items():
        for alias in [a["ar"], *a["variants"]]:
            out.append((normalize_ar(alias).lower(), code))
    return sorted(out, key=lambda x: -len(x[0]))


def find_airports_in_text(text: str) -> list[str]:
    """Airport codes in order of first appearance (used for origin -> destination)."""
    t = normalize_ar(text).lower()
    hits: dict[str, int] = {}
    for alias, code in _airport_aliases():
        if len(alias) < 3:
            continue
        pos = t.find(alias)
        if pos != -1 and (code not in hits or pos < hits[code]):
            hits[code] = pos
    return [c for c, _ in sorted(hits.items(), key=lambda x: x[1])]
