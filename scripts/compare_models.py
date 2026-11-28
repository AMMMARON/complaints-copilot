"""Compare local models on the 10-complaint bench (classification + extraction).

Usage:
  .venv\\Scripts\\python scripts\\compare_models.py                 # every chat model LM Studio lists
  .venv\\Scripts\\python scripts\\compare_models.py <model_id> ...  # specific models

LM Studio loads a requested model on demand if "Just-in-time model loading" is on;
otherwise load each model manually and run the script once per model.
Results: reports/model_comparison.json
"""
from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.stdout.reconfigure(encoding="utf-8")

from app.carriers import resolve_carrier  # noqa: E402
from app.llm.client import call_json, server_status  # noqa: E402
from app.llm.prompts import classify_messages  # noqa: E402
from app.llm.schemas import Classification  # noqa: E402


def norm_fn(x: str | None) -> str | None:
    return x.replace(" ", "").replace("-", "").upper() if x else None


def run(model: str, bench: list[dict]) -> dict:
    rows, lat = [], []
    # warm-up (model load) is excluded from latency
    call_json(classify_messages("تأخرت رحلتي ساعة"), Classification, max_tokens=300, model=model)
    for b in bench:
        obj, meta = call_json(classify_messages(b["text"]), Classification, max_tokens=350, model=model)
        lat.append(meta.latency_ms)
        if obj is None:
            rows.append({"id": b["id"], "ok": False, "error": meta.error})
            continue
        rows.append({
            "id": b["id"], "ok": True,
            "cat": obj.category == b["category"],
            "sub": obj.subcategory == b["subcategory"],
            "carrier": resolve_carrier(obj.carrier) == b["carrier"],
            "flight": norm_fn(obj.flight_number) == b["flight_number"],
            "pred": f"{obj.category}/{obj.subcategory}",
            "latency_ms": meta.latency_ms,
        })
        print(f"  {b['id']} {rows[-1]['pred']:<45} {meta.latency_ms} ms")
    ok = [r for r in rows if r["ok"]]
    n = len(bench)
    return {
        "model": model,
        "valid_json": len(ok) / n,
        "category_acc": sum(r["cat"] for r in ok) / n,
        "subcategory_acc": sum(r["sub"] for r in ok) / n,
        "carrier_acc": sum(r["carrier"] for r in ok) / n,
        "flight_number_acc": sum(r["flight"] for r in ok) / n,
        "latency_median_ms": int(statistics.median(lat)),
        "latency_max_ms": max(lat),
        "rows": rows,
    }


def main() -> int:
    bench = [json.loads(l) for l in (ROOT / "data/model_bench.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    st = server_status()
    if not st["ok"]:
        print("LM Studio not reachable:", st["error"])
        return 1
    models = sys.argv[1:] or [m for m in st["models"] if "embed" not in m.lower()]
    results = []
    for m in models:
        print(f"\n=== {m}")
        results.append(run(m, bench))
    print(f"\n{'model':<45} json  cat   sub   carr  fn    med_ms  max_ms")
    for r in results:
        print(f"{r['model']:<45} {r['valid_json']:.0%}  {r['category_acc']:.0%}  {r['subcategory_acc']:.0%}  "
              f"{r['carrier_acc']:.0%}  {r['flight_number_acc']:.0%}  {r['latency_median_ms']:>6}  {r['latency_max_ms']:>6}")
    out = ROOT / "reports/model_comparison.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
