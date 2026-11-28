"""Load all complaints into SQLite and process them (cached by input hash).

Usage: .venv\\Scripts\\python scripts\\run_batch.py [--llm] [--fresh]
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from app.db import store  # noqa: E402
from app.pipeline.run import process  # noqa: E402


def load_all() -> list[dict]:
    rows = []
    for name in ("complaints.jsonl", "gold.jsonl"):
        p = ROOT / "data" / name
        rows += [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]
    return rows


def main() -> int:
    use_llm = "--llm" in sys.argv
    fresh = "--fresh" in sys.argv
    rows = load_all()
    store.upsert_complaints([{**r, "carrier": r["truth"]["carrier"], "is_gold": int(r.get("is_gold", False)),
                              "truth_json": json.dumps(r["truth"], ensure_ascii=False)} for r in rows])
    n = len(rows)
    for k, r in enumerate(rows, 1):
        process(r["text"], complaint_id=r["id"], use_llm=use_llm, use_cache=not fresh)
        if k % 25 == 0 or k == n:
            print(f"  {k}/{n}")
    print("Batch done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
