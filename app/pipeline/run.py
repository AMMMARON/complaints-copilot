"""End-to-end pipeline for one complaint. Never raises into the UI."""
from __future__ import annotations

import time

from app.carriers import airports, carrier_by_id
from app.config import settings, taxonomy, valid_pairs
from app.db import store
from app.pipeline.extract import extract_fields, keyword_classify
from app.pipeline.masking import mask
from app.pipeline.normalize import light_normalize
from app.retrieval import bm25
from app.rules.engine import SUBCATEGORY_ARTICLES, entitlements

REQUIRED = {"flight": ["carrier", "flight_number"], "baggage": ["carrier"], "accessibility": ["carrier"]}


def _t(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)


def process(text: str, complaint_id: str = "LIVE", use_llm: bool | None = None, use_cache: bool = True) -> dict:
    t_all = time.perf_counter()
    steps: list[dict] = []
    ih = store.sha(text)
    if use_cache:
        cached = store.cached_result(ih)
        if cached:
            cached["from_cache"] = True
            return cached

    def log(step: str, output, t0: float, model: str = "") -> None:
        ms = _t(t0)
        steps.append({"step": step, "ms": ms})
        try:
            store.audit(complaint_id, step, output, model=model, input_hash=ih, latency_ms=ms)
        except Exception:  # noqa: BLE001  audit must never break the demo
            pass

    # 1. normalize
    t0 = time.perf_counter()
    clean = light_normalize(text)
    log("normalize", {"chars": len(clean)}, t0)

    # 2. mask PII
    t0 = time.perf_counter()
    masked, pii = mask(clean)
    log("mask_pii", {"found": pii}, t0)

    # 3. regex/dictionary extraction
    t0 = time.perf_counter()
    fields = extract_fields(masked)
    log("extract_regex", fields, t0)

    # 4. classification: LLM if available, else deterministic keywords
    t0 = time.perf_counter()
    kw_cat, kw_sub, kw_conf = keyword_classify(masked)
    cat, sub, conf, model_used, summary, request = kw_cat, kw_sub, kw_conf, "keyword-rules", "", None
    llm_note = None
    if use_llm is None:
        use_llm = settings().get("pipeline", {}).get("use_llm", True)
    if use_llm:
        try:
            from app.llm.client import call_json, server_status
            from app.llm.prompts import classify_messages
            from app.llm.schemas import Classification

            if server_status(timeout=1.5)["ok"]:
                obj, meta = call_json(classify_messages(masked, fields), Classification,
                                      max_tokens=settings()["llm"]["max_tokens"]["classify"])
                if obj and (obj.category, obj.subcategory) in valid_pairs():
                    cat, sub, conf, model_used = obj.category, obj.subcategory, obj.confidence, meta.model
                    summary, request = obj.what_happened, obj.passenger_request
                    for k in ("flight_number", "flight_date", "delay_hours"):
                        if fields.get(k) is None and getattr(obj, k) is not None:
                            fields[k] = getattr(obj, k)
                    if obj.care_not_provided:
                        fields["care_not_provided"] = True
                    if obj.category != kw_cat:
                        conf = min(conf, 0.65)  # disagreement with rules lowers confidence
                else:
                    llm_note = meta.error or "model output outside taxonomy"
            else:
                llm_note = "LM Studio not running — deterministic classifier used"
        except Exception as e:  # noqa: BLE001
            llm_note = f"LLM error: {e}"
    log("classify", {"category": cat, "subcategory": sub, "confidence": conf, "note": llm_note}, t0, model_used)

    # 5. retrieval
    t0 = time.perf_counter()
    retrieved = bm25.search(sub, summary)
    log("retrieve", [r["article_id"] for r in retrieved], t0)

    # 6. article selection + citation validation (must be inside the retrieved set)
    t0 = time.perf_counter()
    retrieved_ids = {r["article_id"] for r in retrieved}
    mapped = SUBCATEGORY_ARTICLES.get(sub, [])
    cited = [a for a in mapped if a in retrieved_ids]
    citation_valid = bool(cited) or cat == "out_of_scope"
    log("select_articles", {"mapped": mapped, "cited": cited, "valid": citation_valid}, t0)

    # 7. rules engine
    t0 = time.perf_counter()
    ents = entitlements(cat, sub, fields)
    ents = [e for e in ents if f"art_{e['article'].split()[-1]}" in retrieved_ids or not cited]
    log("rules_engine", [e["id"] for e in ents], t0)

    quotes = []
    for aid in cited:
        refs = [e["paragraph"] for e in ents if e["article"] == f"Article {aid.split('_')[1]}"]
        a = bm25.article(aid)
        quotes.append({"article_id": aid, "number": a["number"], "title_en": a["title_en"], "title_ar": a.get("title_ar", ""),
                       "page": a["page_en"], "text": _dedupe_lines([bm25.paragraph(aid, r) for r in refs]) if refs else bm25.paragraph(aid, None)})

    # 8. draft reply (deterministic template: only facts above)
    t0 = time.perf_counter()
    reply = draft_reply(cat, sub, fields, ents, quotes)
    log("draft_reply", {"chars": len(reply)}, t0)

    # 9. confidence + review routing
    missing = [f for f in REQUIRED.get(cat, []) if not fields.get(f)]
    if cat == "flight" and sub == "delay" and fields.get("delay_hours") is None:
        missing.append("delay_hours")
    score = 0.5 * conf + 0.25 * (0 if missing else 1) + 0.25 * (1 if citation_valid else 0)
    reasons = []
    if conf < 0.6:
        reasons.append("ثقة التصنيف منخفضة")
    if missing:
        names = {"carrier": "الناقل", "flight_number": "رقم الرحلة", "delay_hours": "مدة التأخير"}
        reasons.append("بيانات ناقصة: " + "، ".join(names.get(m, m) for m in missing))
    if not citation_valid:
        reasons.append("تعذر التحقق من المادة المستشهد بها")
    if cat == "out_of_scope":
        reasons.append("خارج نطاق اللائحة — يُحال لجهة أخرى")
    needs_review = score < settings()["confidence"]["threshold"] or bool(reasons)

    res = {
        "complaint_id": complaint_id, "input_hash": ih, "original": text, "masked": masked, "pii": pii,
        "fields": fields, "category": cat, "subcategory": sub, "confidence": round(conf, 2), "score": round(score, 2),
        "model": model_used, "llm_note": llm_note, "retrieved": retrieved, "cited": cited, "citation_valid": citation_valid,
        "quotes": quotes, "entitlements": ents, "reply": reply, "needs_review": needs_review, "review_reasons": reasons,
        "missing": missing, "steps": steps, "latency_ms": _t(t_all), "from_cache": False,
    }
    try:
        store.save_result(res)
    except Exception:  # noqa: BLE001
        pass
    return res


def _dedupe_lines(parts: list[str]) -> str:
    groups: dict[str, list[str]] = {}
    for p in parts:
        head = None
        for ln in p.split("\n"):
            if not ln:
                continue
            if ln.split(".")[0].isdigit():
                head = ln
                groups.setdefault(head, [])
            elif head is not None and ln not in groups[head]:
                groups[head].append(ln)
    out = []
    for head in sorted(groups, key=lambda h: int(h.split(".")[0])):
        out.append(head)
        out += sorted(groups[head])
    return "\n".join(out)


def draft_reply(cat: str, sub: str, fields: dict, ents: list[dict], quotes: list[dict]) -> str:
    tx = taxonomy()
    c = carrier_by_id(fields.get("carrier"))
    sub_ar = tx[cat]["subcategories"][sub]["label_ar"]
    lines = ["[مسودة — تتطلب اعتماد الموظف المختص]", "", "المكرم/ المسافر الكريم،", "السلام عليكم ورحمة الله وبركاته،", ""]
    ctx = f"نشكركم على تواصلكم، ونفيدكم بأنه تم استلام شكواكم المتعلقة بـ«{sub_ar}»"
    if fields.get("flight_number"):
        ctx += f" على الرحلة رقم ⁦{fields['flight_number']}⁩"
    if c:
        ctx += f" لدى {c['name_ar']}"
    if fields.get("origin") and fields.get("destination"):
        ap = airports()
        ctx += f" من {ap[fields['origin']]['ar']} إلى {ap[fields['destination']]['ar']}"
    if fields.get("delay_hours"):
        h = float(fields["delay_hours"])
        unit = "ساعات" if 3 <= h <= 10 and h == int(h) else "ساعة"
        ctx += f"، والتي أفدتم بتأخرها مدة {h:g} {unit}"
    lines.append(ctx + ".")
    lines.append("")
    if cat == "out_of_scope":
        lines.append("ونفيدكم بأن موضوع الشكوى لا يندرج ضمن نطاق لائحة حماية حقوق المسافرين، وسيتم توجيهكم إلى الجهة المختصة.")
    elif ents:
        arts = "، ".join(sorted({e["article"].replace("Article", "المادة") for e in ents}))
        lines.append(f"ووفقاً للائحة حماية حقوق المسافرين ({arts})، فإن ما قد يترتب لكم بعد التحقق من صحة البيانات لدى الناقل:")
        for e in ents:
            amt = f" (ما يعادل تقريباً {e['amount_sar_approx']:,} ريال)" if e.get("amount_sar_approx") else ""
            lines.append(f"• {e['entitlement_ar']}{amt}")
    elif quotes:
        arts = "، ".join(f"المادة {q['number']}" for q in quotes)
        lines.append(f"وستتم دراسة الشكوى في ضوء أحكام لائحة حماية حقوق المسافرين ({arts}) ومخاطبة الناقل الجوي بشأنها.")
    lines += ["", "وسيتم إشعاركم بنتيجة المعالجة، علماً بأن الناقل ملزم بإتمام أي استرداد أو تعويض مستحق خلال 15 يوماً.",
              "", "وتقبلوا خالص التحية،", "[اسم الموظف المختص]"]
    return "\n".join(lines)
