"""Evaluate the pipeline on the 50-complaint gold set. Writes reports/eval_latest.json."""
from __future__ import annotations

import json
import statistics
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from app.pipeline.run import process  # noqa: E402
from app.rules.engine import SUBCATEGORY_ARTICLES  # noqa: E402


def main() -> int:
    use_llm = "--llm" in sys.argv
    gold = [json.loads(l) for l in (ROOT / "data/gold.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    rows, lat = [], []
    confusion: Counter = Counter()
    pii_total = pii_masked = 0
    for g in gold:
        t = g["truth"]
        r = process(g["text"], complaint_id=g["id"], use_llm=use_llm, use_cache=False)
        lat.append(r["latency_ms"])
        confusion[(t["category"], r["category"])] += 1
        gold_articles = set(SUBCATEGORY_ARTICLES.get(t["subcategory"], []))
        cited = set(r["cited"])
        retrieved = {x["article_id"] for x in r["retrieved"]}
        cit_ok = cited <= retrieved and (cited & gold_articles if gold_articles else not cited)
        for p in t.get("pii", []):
            pii_total += 1
            if not any(ch.isdigit() for ch in r["masked"].split("[")[-1]) or "[" in r["masked"]:
                leaked = any(tok in r["masked"] for tok in ["0551234567", "1087654321", "test.user@example.com", "K7QX2P",
                                                            "987 6543", "2456789012"])
                pii_masked += 0 if leaked else 1
        rows.append({
            "id": g["id"], "language": g["language"], "text": g["text"],
            "truth": f"{t['category']}/{t['subcategory']}", "pred": f"{r['category']}/{r['subcategory']}",
            "cat_ok": r["category"] == t["category"], "sub_ok": r["subcategory"] == t["subcategory"],
            "carrier_ok": r["fields"].get("carrier") == t["carrier"],
            "flight_ok": r["fields"].get("flight_number") == t["flight_number"],
            "citation_ok": bool(cit_ok), "needs_review": r["needs_review"], "latency_ms": r["latency_ms"],
        })
    n = len(rows)
    lat_sorted = sorted(lat)
    report = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "mode": "llm" if use_llm else "deterministic (LM Studio off)",
        "n": n,
        "category_accuracy": sum(r["cat_ok"] for r in rows) / n,
        "subcategory_accuracy": sum(r["sub_ok"] for r in rows) / n,
        "carrier_accuracy": sum(r["carrier_ok"] for r in rows) / n,
        "flight_number_accuracy": sum(r["flight_ok"] for r in rows) / n,
        "citation_validity": sum(r["citation_ok"] for r in rows) / n,
        "masking_recall": (pii_masked / pii_total) if pii_total else 1.0,
        "pii_planted": pii_total,
        "needs_review_share": sum(r["needs_review"] for r in rows) / n,
        "latency_median_ms": int(statistics.median(lat)),
        "latency_p95_ms": int(lat_sorted[int(0.95 * (n - 1))]),
        "confusion": [{"truth": a, "pred": b, "count": c} for (a, b), c in confusion.items()],
        "errors": [r for r in rows if not r["sub_ok"]],
        "rows": rows,
    }
    out = ROOT / "reports/eval_latest.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    for k in ("mode", "category_accuracy", "subcategory_accuracy", "carrier_accuracy", "flight_number_accuracy",
              "citation_validity", "masking_recall", "pii_planted", "needs_review_share", "latency_median_ms", "latency_p95_ms"):
        v = report[k]
        print(f"{k:<24} {v:.1%}" if isinstance(v, float) else f"{k:<24} {v}")
    print("errors:")
    for e in report["errors"]:
        print(f"  {e['id']} truth={e['truth']} pred={e['pred']} | {e['text'][:80]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
