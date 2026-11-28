"""Deterministic entitlement engine. The LLM never computes amounts."""
from __future__ import annotations

import operator
import re
from functools import lru_cache

import yaml

from app.config import CONFIG_DIR, settings

_OPS = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le, "==": operator.eq, "!=": operator.ne}
_CLAUSE = re.compile(r"^\s*([a-z_]+)\s*(>=|<=|==|!=|>|<)\s*(true|false|-?\d+(?:\.\d+)?)\s*$")

# Which article(s) each sub-category falls under (from the parsed regulation). Reviewed by a human.
SUBCATEGORY_ARTICLES = {
    "delay": ["art_10", "art_17"], "cancellation": ["art_12", "art_17"], "denied_boarding": ["art_13", "art_17"],
    "downgrade": ["art_14"], "schedule_change": ["art_9"],
    "lost": ["art_15"], "delayed": ["art_15"], "damaged": ["art_15"],
    "refund": ["art_21"], "change_fee": ["art_8"], "overbooking_or_booking_error": ["art_13", "art_7"],
    "price_dispute": ["art_8"],
    "staff_conduct": ["art_7"], "catering": ["art_7"], "seating": ["art_7"], "information_provision": ["art_7"],
    "reduced_mobility_assistance": ["art_18"],
    "out_of_scope": [],
}


def eval_condition(cond: str, facts: dict) -> bool:
    """Tiny safe evaluator: clauses joined by ' and '. Missing fact => False."""
    if not cond or not cond.strip():
        return True
    for clause in cond.split(" and "):
        m = _CLAUSE.match(clause)
        if not m:
            raise ValueError(f"bad condition clause: {clause!r}")
        field, op, raw = m.groups()
        val = facts.get(field)
        if val is None:
            return False
        rhs = {"true": True, "false": False}.get(raw)
        rhs = float(raw) if rhs is None else rhs
        if not _OPS[op](val if isinstance(rhs, bool) else float(val), rhs):
            return False
    return True


@lru_cache(maxsize=1)
def rules() -> list[dict]:
    with open(CONFIG_DIR / "entitlements.yaml", encoding="utf-8") as f:
        rs = yaml.safe_load(f)["rules"]
    for r in rs:  # validate conditions at load time
        eval_condition(r.get("condition", ""), {})
    return rs


def entitlements(category: str, subcategory: str, facts: dict) -> list[dict]:
    rate = settings()["currency"]["sdr_to_sar"]
    out = []
    for r in rules():
        if r["category"] == category and r["subcategory"] == subcategory and eval_condition(r.get("condition", ""), facts):
            e = dict(r)
            e["amount_sar_approx"] = round(r["amount_sdr"] * rate) if r.get("amount_sdr") else None
            out.append(e)
    return out
