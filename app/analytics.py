"""Monthly index + trend alerts, computed from SQLite results."""
from __future__ import annotations

import io
import json
from datetime import datetime, timedelta

import pandas as pd

from app.carriers import carrier_by_id
from app.config import path, settings, taxonomy
from app.db import store


def frame() -> pd.DataFrame:
    rows = store.query("""SELECT c.id, c.received_at, c.resolved_at, c.language, c.text, r.category, r.subcategory,
                                 r.carrier, r.needs_review, r.status, r.input_hash
                          FROM complaints c JOIN results r ON r.complaint_id = c.id""")
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df["received_at"] = pd.to_datetime(df["received_at"])
    df["resolved_at"] = pd.to_datetime(df["resolved_at"])
    df["month"] = df["received_at"].dt.strftime("%Y-%m")
    sla = settings()["resolution"]["on_time_days"]
    df["on_time"] = (df["resolved_at"] - df["received_at"]).dt.days <= sla
    df.loc[df["resolved_at"].isna(), "on_time"] = False
    df["carrier_ar"] = df["carrier"].map(lambda c: (carrier_by_id(c) or {}).get("name_ar", "غير محدد"))
    df["carrier_en"] = df["carrier"].map(lambda c: (carrier_by_id(c) or {}).get("name_en", "Unknown"))
    tx = taxonomy()
    df["category_ar"] = df["category"].map(lambda c: tx[c]["label_ar"])
    df["category_en"] = df["category"].map(lambda c: tx[c]["label_en"])
    return df


def volumes() -> pd.DataFrame:
    return pd.read_csv(path("volumes"))


def monthly_index(df: pd.DataFrame, month: str) -> dict:
    months = sorted(df["month"].unique())
    prev = months[months.index(month) - 1] if months.index(month) > 0 else None
    vol = volumes()

    def per_carrier(m: str | None) -> pd.DataFrame:
        if m is None:
            return pd.DataFrame(columns=["carrier", "complaints", "on_time_rate", "passengers", "per_100k"])
        d = df[(df["month"] == m) & df["carrier"].notna()]
        g = d.groupby("carrier").agg(complaints=("id", "count"), on_time_rate=("on_time", "mean")).reset_index()
        v = vol[vol["month"] == m][["carrier", "passengers"]]
        g = g.merge(v, on="carrier", how="left")
        g["per_100k"] = (g["complaints"] / g["passengers"] * 100_000).round(2)
        return g

    cur, prv = per_carrier(month), per_carrier(prev)
    cur = cur.merge(prv[["carrier", "per_100k"]].rename(columns={"per_100k": "prev_per_100k"}), on="carrier", how="left")
    cur["change_pct"] = ((cur["per_100k"] - cur["prev_per_100k"]) / cur["prev_per_100k"] * 100).round(1)
    cur["carrier_ar"] = cur["carrier"].map(lambda c: carrier_by_id(c)["name_ar"])
    cur["carrier_en"] = cur["carrier"].map(lambda c: carrier_by_id(c)["name_en"])
    cur = cur.sort_values("per_100k")
    dm = df[df["month"] == month]
    cats = dm.groupby(["category", "category_ar", "category_en"]).size().sort_values(ascending=False).reset_index(name="count")
    return {
        "month": month, "prev": prev, "total": int(len(dm)),
        "prev_total": int((df["month"] == prev).sum()) if prev else None,
        "on_time_rate": float(dm["on_time"].mean()) if len(dm) else 0.0,
        "needs_review": int(dm["needs_review"].sum()),
        "carriers": cur, "categories": cats,
    }


def alerts(df: pd.DataFrame) -> list[dict]:
    a = settings()["alerts"]
    w = timedelta(days=a["window_days"])
    end = df["received_at"].max().normalize() + timedelta(days=1)
    out = []
    for (carrier, cat), d in df[df["carrier"].notna()].groupby(["carrier", "category"]):
        last2 = d[d["received_at"] >= end - 2 * w]
        prior = d[(d["received_at"] >= end - 4 * w) & (d["received_at"] < end - 2 * w)]
        cur_n, prev_n = len(last2), len(prior)
        if cur_n < a["min_count_current"]:
            continue
        pct = (cur_n - prev_n) / max(prev_n, 1) * 100
        if pct >= a["min_increase_pct"]:
            weekly = d.set_index("received_at").resample("W-MON")["id"].count().reset_index()
            out.append({"carrier": carrier, "carrier_ar": carrier_by_id(carrier)["name_ar"], "category": cat,
                        "carrier_en": carrier_by_id(carrier)["name_en"], "category_en": taxonomy()[cat]["label_en"],
                        "category_ar": taxonomy()[cat]["label_ar"], "current": cur_n, "previous": prev_n,
                        "pct": round(pct), "weekly": weekly, "window_days": 2 * a["window_days"]})
    return sorted(out, key=lambda x: -x["pct"])


def index_markdown(ix: dict) -> str:
    lines = [f"# مسودة المؤشر الشهري لشكاوى المسافرين — {ix['month']}", "",
             "> مسودة آلية للمراجعة. نموذج أولي مستقل، غير تابع للهيئة العامة للطيران المدني. بيانات صناعية.", "",
             f"- إجمالي الشكاوى: {ix['total']}" + (f" (الشهر السابق: {ix['prev_total']})" if ix["prev_total"] is not None else ""),
             f"- نسبة المعالجة في الوقت المحدد: {ix['on_time_rate']:.0%}",
             f"- بحاجة لمراجعة: {ix['needs_review']}", "",
             "## الشكاوى لكل 100 ألف مسافر", "", "| الناقل | الشكاوى | لكل 100 ألف | التغير عن الشهر السابق | في الوقت المحدد |", "|---|---|---|---|---|"]
    for _, r in ix["carriers"].iterrows():
        ch = "—" if pd.isna(r["change_pct"]) else f"{r['change_pct']:+.1f}%"
        lines.append(f"| {r['carrier_ar']} | {int(r['complaints'])} | {r['per_100k']:.2f} | {ch} | {r['on_time_rate']:.0%} |")
    lines += ["", "## أعلى الفئات", ""] + [f"- {r['category_ar']}: {r['count']}" for _, r in ix["categories"].iterrows()]
    return "\n".join(lines)


def index_docx(ix: dict) -> bytes:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.oxml import OxmlElement

    doc = Document()

    def rtl(p):
        p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        pPr = p._p.get_or_add_pPr()
        b = OxmlElement("w:bidi"); b.set(qn("w:val"), "1"); pPr.append(b)
        for run in p.runs:
            rPr = run._r.get_or_add_rPr()
            r = OxmlElement("w:rtl"); r.set(qn("w:val"), "1"); rPr.append(r)
        return p

    rtl(doc.add_heading(f"مسودة المؤشر الشهري لشكاوى المسافرين — {ix['month']}", level=1))
    rtl(doc.add_paragraph("مسودة آلية للمراجعة. نموذج أولي مستقل، غير تابع للهيئة العامة للطيران المدني. بيانات صناعية."))
    rtl(doc.add_paragraph(f"إجمالي الشكاوى: {ix['total']}"
                          + (f" (الشهر السابق: {ix['prev_total']})" if ix["prev_total"] is not None else "")))
    rtl(doc.add_paragraph(f"نسبة المعالجة في الوقت المحدد: {ix['on_time_rate']:.0%}"))
    rtl(doc.add_heading("الشكاوى لكل 100 ألف مسافر", level=2))
    t = doc.add_table(rows=1, cols=5)
    t.style = "Table Grid"
    hdr = ["في الوقت المحدد", "التغير", "لكل 100 ألف", "الشكاوى", "الناقل"]
    for i, h in enumerate(hdr):
        t.rows[0].cells[i].text = h
    for _, r in ix["carriers"].iterrows():
        cells = t.add_row().cells
        ch = "—" if pd.isna(r["change_pct"]) else f"{r['change_pct']:+.1f}%"
        for i, v in enumerate([f"{r['on_time_rate']:.0%}", ch, f"{r['per_100k']:.2f}", str(int(r["complaints"])), r["carrier_ar"]]):
            cells[i].text = v
    for row in t.rows:
        for c in row.cells:
            for p in c.paragraphs:
                rtl(p)
    rtl(doc.add_heading("أعلى الفئات", level=2))
    for _, r in ix["categories"].iterrows():
        rtl(doc.add_paragraph(f"{r['category_ar']}: {r['count']}"))
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def eval_report() -> dict | None:
    p = path("eval_report")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
