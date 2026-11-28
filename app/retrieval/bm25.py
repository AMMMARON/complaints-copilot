"""BM25 retrieval over regulation articles (fast, no model download).

The query is built from the predicted category (English description) + complaint summary, so it
matches the official text even when the complaint is in Saudi dialect.
(The hybrid embedding index in app/retrieval/index.py is optional and not needed for the demo.)
"""
from __future__ import annotations

import json
import re
from functools import lru_cache

from rank_bm25 import BM25Okapi

from app.config import path
from app.retrieval.index import tokenize

SUB_QUERY = {
    "delay": "flight delays delay duration compensation special drawing rights care refreshments meal hotel",
    "cancellation": "flight cancellation cancel refund compensation alternative flight",
    "denied_boarding": "denial of boarding overbooking denied boarding compensation",
    "downgrade": "downgrading class downgrade refund difference",
    "schedule_change": "bringing flights forward preponing flight schedule change",
    "lost": "checked baggage loss lost baggage compensation special drawing rights",
    "delayed": "checked baggage delay final destination compensation day",
    "damaged": "checked baggage defect damage compensation",
    "refund": "refund and compensation fifteen days payment method",
    "change_fee": "announcements and fees changes modifications fees reservation",
    "overbooking_or_booking_error": "reservation travel ticket booking overbooking air carrier obligations",
    "price_dispute": "announcements and fees additional fees published price misleading information",
    "staff_conduct": "air carrier obligations passenger rights treatment",
    "catering": "air carrier obligations care services food",
    "seating": "air carrier obligations reservation class seat",
    "information_provision": "air carrier obligations inform the passenger information notification",
    "reduced_mobility_assistance": "passengers with disabilities special needs wheelchair assistance",
    "out_of_scope": "scope of application",
}


@lru_cache(maxsize=1)
def articles() -> list[dict]:
    return json.loads(path("articles_json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _bm25() -> BM25Okapi:
    return BM25Okapi([tokenize(a["title_en"] + " " + a["title_en"] + " " + a["text_en"] + " " + a.get("text_ar", ""))
                      for a in articles()])


def search(subcategory: str, summary: str = "", top_k: int = 5) -> list[dict]:
    q = tokenize(SUB_QUERY.get(subcategory, "") + " " + (summary or ""))
    scores = _bm25().get_scores(q)
    order = sorted(range(len(scores)), key=lambda i: -scores[i])[:top_k]
    arts = articles()
    return [{"article_id": arts[i]["id"], "number": arts[i]["number"], "title_en": arts[i]["title_en"],
             "title_ar": arts[i].get("title_ar", ""), "score": round(float(scores[i]), 3), "page": arts[i]["page_en"]}
            for i in order]


def article(aid: str) -> dict | None:
    return next((a for a in articles() if a["id"] == aid), None)


def paragraph(aid: str, ref: str | None) -> str:
    """Quote paragraph(s) like '6-a', '7-8', '3-b', '5-a, 5-d' from the official EN text."""
    a = article(aid)
    if not a:
        return ""
    lines = a["text_en"].split("\n")
    if not ref:
        return "\n".join(lines[:3])
    out: list[str] = []
    for part in re.split(r",\s*", ref):
        m = re.match(r"(\d+)(?:-(\d+|[a-z]))?", part.strip())
        if not m:
            continue
        nums = [m.group(1)]
        letter = None
        if m.group(2) and m.group(2).isdigit():
            nums = [str(n) for n in range(int(m.group(1)), int(m.group(2)) + 1)]
        elif m.group(2):
            letter = m.group(2)
        for n in nums:
            in_par = False
            for ln in lines:
                if re.match(rf"^{n}\.\s", ln):
                    in_par = True
                    if ln not in out:
                        out.append(ln)
                    continue
                if in_par:
                    if re.match(r"^\d+\.\s", ln):
                        break
                    if re.match(r"^[a-z]\.\s", ln) and (letter is None or ln.startswith(f"{letter}.")):
                        if ln not in out:
                            out.append(ln)
    return "\n".join(out) or "\n".join(lines[:2])
