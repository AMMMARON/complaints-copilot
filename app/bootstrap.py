"""First-start bootstrap: if the SQLite DB has no results (fresh clone / cloud), load and process the synthetic complaints.

Deterministic mode only (no LLM), ~10 s for 250 complaints.
"""
from __future__ import annotations

import json

from app.config import ROOT
from app.db import store


def ensure_data() -> int:
    try:
        n = store.query("SELECT COUNT(*) AS n FROM results")[0]["n"]
    except Exception:  # noqa: BLE001
        n = 0
    if n:
        return n
    from app.pipeline.run import process

    rows = []
    for name in ("complaints.jsonl", "gold.jsonl"):
        p = ROOT / "data" / name
        if p.exists():
            rows += [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    store.upsert_complaints([{**r, "carrier": r["truth"]["carrier"], "is_gold": int(r.get("is_gold", False)),
                              "truth_json": json.dumps(r["truth"], ensure_ascii=False)} for r in rows])
    for r in rows:
        process(r["text"], complaint_id=r["id"], use_llm=False, use_cache=True)
    return len(rows)
