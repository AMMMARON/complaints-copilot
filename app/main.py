"""Streamlit UI — Passenger Complaints Copilot (Arabic RTL first).

Run: .venv\\Scripts\\streamlit run app\\main.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import html  # noqa: E402

import pandas as pd  # noqa: E402
import plotly.express as px  # noqa: E402
import streamlit as st  # noqa: E402

from app import analytics  # noqa: E402
from app.carriers import airports, carrier_by_id, carriers  # noqa: E402
from app.config import settings, taxonomy  # noqa: E402
from app.db import store  # noqa: E402
from app.llm.client import server_status  # noqa: E402
from app.pipeline.run import process  # noqa: E402
from app.ui.theme import CSS, badge, card_title, ltr  # noqa: E402

S = settings()
TX = taxonomy()
DEMO_TEXT = "رحلتي من جدة للرياض تأخرت ٧ ساعات وما عطونا لا أكل ولا شي"
EXAMPLES = {
    "تأخير — لهجة سعودية": DEMO_TEXT,
    "أمتعة مفقودة — مع بيانات شخصية": "شنطتي ضاعت من رحلة طيران الواحة WQ 902 من تبوك، جوالي 0551234567 ورقم هويتي 1098765432، ابي تعويض",
    "إلغاء — إنجليزي": "Sky Falcon cancelled my flight SF 455 from Jeddah to Riyadh two hours before departure. I want a full refund.",
    "كرسي متحرك — فصحى": "طلبت مساعدة لوالدي من ذوي الإعاقة عند الوصول إلى المدينة على رحلة NQ 230 ولم يحضر أحد لمدة ساعة كاملة.",
    "خارج النطاق": "مواقف السيارات في المطار غالية مرة ودفعت ٢٠٠ ريال ليومين",
}
PLOT = dict(template="plotly_white", font=dict(family="IBM Plex Sans Arabic, Segoe UI, Tahoma", size=14, color="#0B1B2B"),
            margin=dict(l=10, r=10, t=46, b=10), title_font=dict(size=16, color="#0A2C4E"),
            paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF")
COLORS = ["#0A2C4E", "#00857A", "#1565A8", "#15803D", "#4A7FB0", "#7FB8AE"]

st.set_page_config(page_title=S["app"]["title_ar"], layout="wide", initial_sidebar_state="auto")
st.markdown(CSS, unsafe_allow_html=True)


def esc(x) -> str:
    return html.escape(str(x)) if x is not None else "—"


def footer() -> None:
    st.markdown(f'<div class="footer">{S["app"]["footer_ar"]}<br>{S["app"]["footer_en"]}</div>', unsafe_allow_html=True)


@st.cache_data(ttl=5)
def lm_status() -> dict:
    return server_status(timeout=1.5)


# ---------------- sidebar ----------------
with st.sidebar:
    st.markdown("### الإعدادات")
    stt = lm_status()
    if stt["ok"]:
        st.markdown(badge("ok", "LM Studio متصل") + f'<div class="muted">{esc(", ".join(stt["models"][:2]))}</div>', unsafe_allow_html=True)
    else:
        st.markdown(badge("warn", "LM Studio غير متصل"), unsafe_allow_html=True)
        st.caption("يعمل التصنيف بالقواعد الحتمية. لتفعيل النموذج: شغّل الخادم في LM Studio على المنفذ 1234 ثم أعد التحميل.")
    use_llm = st.toggle("استخدام النموذج اللغوي المحلي", value=False, disabled=not stt["ok"],
                        help="عند الإيقاف: تصنيف حتمي بالكلمات المفتاحية. المبالغ والمواد لا تأتي من النموذج في كل الأحوال.")
    st.divider()
    items = ["يعمل محلياً بالكامل دون أي خدمة سحابية", "إخفاء البيانات الشخصية قبل أي معالجة", "المواد والمبالغ من جدول القواعد فقط",
             "كل خطوة وكل قرار مسجّل في السجل", "الموظف يعتمد كل مخرج قبل إرساله"]
    st.markdown('<div class="side-title">ضوابط النظام</div>' + "".join(
        f'<div class="side-item"><span class="side-dot"></span><span>{t}</span></div>' for t in items), unsafe_allow_html=True)
    st.markdown(f'<div class="muted" style="margin-top:10px">1 وحدة حقوق سحب خاصة ≈ {S["currency"]["sdr_to_sar"]} ريال (تقريبي)</div>',
                unsafe_allow_html=True)

_df_all = analytics.frame()
_alerts_all = analytics.alerts(_df_all) if not _df_all.empty else []
_llm_chip = '<span class="chip ok">النموذج المحلي متصل</span>' if stt["ok"] else '<span class="chip warn">وضع القواعد الحتمية</span>'
st.markdown(f"""
<div class="hero">
  <h1>{S['app']['title_ar']}</h1>
  <p class="sub">أداة دعم قرار لمعالجة شكاوى المسافرين وفق لائحة حماية حقوق المسافرين — يعتمد الموظف المختص كل مخرج</p>
  <div class="chips"><span class="chip">تشغيل محلي بالكامل</span><span class="chip">إنسان في الحلقة</span>
  <span class="chip">سجل تدقيق كامل</span>{_llm_chip}</div>
</div>""", unsafe_allow_html=True)
if not _df_all.empty:
    _rev = int(_df_all["needs_review"].sum())
    _ontime = _df_all["on_time"].mean()
    st.markdown(f"""<div class="kpis">
      <div class="kpi navy"><div class="v">{len(_df_all):,}</div><div class="l">شكوى معالجة (بيانات صناعية)</div></div>
      <div class="kpi blue"><div class="v">{_ontime:.0%}</div><div class="l">المعالجة في الوقت المحدد</div></div>
      <div class="kpi"><div class="v">{_rev}</div><div class="l">محالة للمراجعة البشرية</div></div>
      <div class="kpi {'alert' if _alerts_all else ''}"><div class="v">{len(_alerts_all)}</div><div class="l">تنبيهات اتجاه نشطة</div></div>
    </div>""", unsafe_allow_html=True)

tabs = st.tabs([":material/edit_note: شكوى جديدة", ":material/list_alt: قائمة الشكاوى", ":material/bar_chart: المؤشر الشهري",
                ":material/notifications_active: التنبيهات", ":material/fact_check: التقييم", ":material/history: السجل"])


def render_result(r: dict, key: str) -> None:
    f = r["fields"]
    cat_ar0 = TX[r["category"]]["label_ar"]
    sub_ar0 = TX[r["category"]]["subcategories"][r["subcategory"]]["label_ar"]
    arts0 = "، ".join(str(q["number"]) for q in r["quotes"]) or "—"
    sdr = sum(e.get("amount_sdr") or 0 for e in r["entitlements"])
    money = f'{sdr:,} SDR ≈ {round(sdr * S["currency"]["sdr_to_sar"]):,} ر.س' if sdr else "حسب الحالة"
    st.markdown(f"""<div class="summary">
      <div class="sum"><div class="l">التصنيف</div><div class="v">{esc(cat_ar0)} / {esc(sub_ar0)}</div></div>
      <div class="sum teal"><div class="l">المواد النظامية</div><div class="v">المادة {esc(arts0)}</div></div>
      <div class="sum green"><div class="l">إجمالي التعويض المحدد</div><div class="v">{ltr(money)}</div></div>
      <div class="sum"><div class="l">زمن المعالجة</div><div class="v">{ltr(str(r["latency_ms"]) + " ms")}</div></div>
    </div>""", unsafe_allow_html=True)
    names = {"normalize": "تطبيع النص", "mask_pii": "إخفاء البيانات", "extract_regex": "الاستخراج", "classify": "التصنيف",
             "retrieve": "استرجاع المواد", "select_articles": "التحقق من الاستشهاد", "rules_engine": "محرك القواعد",
             "draft_reply": "مسودة الرد"}
    st.markdown('<div class="stepper">' + "".join(f'<span>✓ {names.get(s["step"], s["step"])}</span>' for s in r["steps"]) + "</div>",
                unsafe_allow_html=True)
    state = badge("review", "بحاجة لمراجعة بشرية") if r["needs_review"] else badge("draft", "مسودة جاهزة للاعتماد")
    st.markdown(state + "".join(badge("warn", esc(x)) for x in r["review_reasons"])
                + f'<span class="muted"> · المصنِّف: {ltr(esc(r["model"]))}</span>', unsafe_allow_html=True)
    if r.get("llm_note"):
        st.caption(r["llm_note"])

    c1, c2 = st.columns(2)
    with c1:
        pii = "، ".join(sorted({p["type"] for p in r["pii"]})) or "لا يوجد"
        st.markdown(f'<div class="card accent"><h4><span class="step">1</span>النص بعد إخفاء البيانات الشخصية</h4><div>{esc(r["masked"])}</div>'
                    f'<div class="muted">بيانات مخفية: {esc(pii)}</div></div>', unsafe_allow_html=True)
        ap = airports()
        c = carrier_by_id(f.get("carrier"))
        route = f'{ap[f["origin"]]["ar"]} ← {ap[f["destination"]]["ar"]}' if f.get("origin") and f.get("destination") else (
            ap[f["destination"]]["ar"] if f.get("destination") else "—")
        rows = [("الناقل", esc(c["name_ar"]) if c else "—"), ("رقم الرحلة", ltr(esc(f.get("flight_number")))),
                ("التاريخ", ltr(esc(f.get("flight_date")))), ("المسار", esc(route)),
                ("مدة التأخير", ltr(f'{f["delay_hours"]:g} h') if f.get("delay_hours") else "—"),
                ("الرعاية لم تُقدَّم", "نعم" if f.get("care_not_provided") else "لا")]
        kv = "".join(f"<div>{k}</div><div>{v}</div>" for k, v in rows)
        st.markdown(f'<div class="card"><h4><span class="step">2</span>البيانات المستخرجة</h4><div class="kv">{kv}</div></div>', unsafe_allow_html=True)
        cat_ar = TX[r["category"]]["label_ar"]
        sub_ar = TX[r["category"]]["subcategories"][r["subcategory"]]["label_ar"]
        st.markdown(f'<div class="card"><h4><span class="step">3</span>التصنيف</h4><div><b>{esc(cat_ar)}</b> / {esc(sub_ar)} '
                    f'<span class="muted">({ltr(r["category"] + "/" + r["subcategory"])})</span></div>'
                    f'<div class="muted">الثقة: {ltr(r["confidence"])} · الدرجة المركبة: {ltr(r["score"])}</div></div>',
                    unsafe_allow_html=True)
    with c2:
        if r["quotes"]:
            q_html = ""
            for q in r["quotes"]:
                q_html += (f'<div style="margin-bottom:8px"><b>المادة {q["number"]}</b> — {ltr(esc(q["title_en"]))} '
                           f'<span class="muted">(ص {q["page"]}، النص الإنجليزي الرسمي)</span>'
                           f'<div class="quote">{esc(q["text"])}</div></div>')
            ret = "، ".join(str(x["number"]) for x in r["retrieved"])
            st.markdown(f'<div class="card accent"><h4><span class="step">4</span>المادة النظامية</h4>{q_html}'
                        f'<div class="muted">المواد المسترجعة: {ltr(ret)} · الاستشهاد ضمن المسترجع: '
                        f'{"نعم" if r["citation_valid"] else "لا"}</div></div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="card accent"><h4><span class="step">4</span>المادة النظامية</h4><div>لا توجد مادة منطبقة — خارج النطاق</div></div>',
                        unsafe_allow_html=True)
        if r["entitlements"]:
            e_html = ""
            for e in r["entitlements"]:
                amt = (f' — <b>{ltr(str(e["amount_sdr"]) + " SDR")}</b> ≈ {ltr(format(e["amount_sar_approx"], ",") + " SAR")}'
                       if e.get("amount_sdr") else "")
                ver = "" if e.get("verified_by_human") else badge("warn", "قاعدة غير متحقق منها")
                e_html += (f'<div style="margin-bottom:8px">{esc(e["entitlement_ar"])}{amt}<br>'
                           f'<span class="muted">{ltr(e["id"])} · {esc(e["article"])} ({esc(e["paragraph"])})</span> {ver}</div>')
            st.markdown(f'<div class="card money"><h4><span class="step">5</span>الاستحقاق (من جدول القواعد)</h4>{e_html}</div>', unsafe_allow_html=True)
        else:
            st.markdown('<div class="card money"><h4><span class="step">5</span>الاستحقاق (من جدول القواعد)</h4>'
                        '<div>لا توجد قاعدة منطبقة على البيانات الحالية</div></div>', unsafe_allow_html=True)

    st.markdown('<div class="card" style="margin-bottom:0"><h4><span class="step">6</span>مسودة الرد (قابلة للتعديل)</h4></div>', unsafe_allow_html=True)
    reply = st.text_area("نص الرد", value=r["reply"], height=330, key=f"reply_{key}", label_visibility="collapsed")
    b1, b2, _ = st.columns([1, 1, 3])
    if b1.button("اعتماد", type="primary", key=f"ok_{key}", icon=":material/check_circle:", use_container_width=True):
        store.decide(r["input_hash"], r["complaint_id"], "approved", reply)
        st.toast("تم اعتماد الرد وتسجيله في السجل")
        st.session_state[f"decided_{key}"] = "approved"
    with b2.popover("رفض", icon=":material/cancel:", use_container_width=True):
        st.write("تأكيد رفض المسودة؟")
        if st.button("تأكيد الرفض", key=f"rej_{key}"):
            store.decide(r["input_hash"], r["complaint_id"], "rejected", reply)
            st.session_state[f"decided_{key}"] = "rejected"
            st.rerun()
    d = st.session_state.get(f"decided_{key}")
    if d:
        st.markdown(badge("ok", "معتمد") if d == "approved" else badge("bad", "مرفوض"), unsafe_allow_html=True)
    with st.expander("تفاصيل الخطوات وزمن كل خطوة"):
        st.dataframe(pd.DataFrame(r["steps"]), hide_index=True, use_container_width=True)


# ---------------- tab 1: new complaint ----------------
with tabs[0]:
    st.markdown('<div class="sec">إدخال الشكوى</div>', unsafe_allow_html=True)
    ex = st.pills("أمثلة جاهزة", list(EXAMPLES), default=list(EXAMPLES)[0], key="example")
    text = st.text_area("نص الشكوى", value=EXAMPLES.get(ex or "", DEMO_TEXT), height=110, key=f"txt_{ex}",
                        help="الصق شكوى بالعربية الفصحى أو اللهجة السعودية أو الإنجليزية. تُخفى البيانات الشخصية تلقائياً.")
    if st.button("تحليل الشكوى", type="primary", icon=":material/play_arrow:"):
        if not text.strip():
            st.error("نص الشكوى فارغ. الصق نص الشكوى ثم اضغط «تحليل الشكوى».")
        else:
            with st.status("جاري المعالجة…", expanded=False) as s:
                try:
                    res = process(text, complaint_id=f"LIVE-{store.sha(text)[:6]}", use_llm=use_llm, use_cache=False)
                    for stp in res["steps"]:
                        s.write(f"✓ {stp['step']} — {stp['ms']} ms")
                    s.update(label=f"اكتملت المعالجة في {res['latency_ms']} ms", state="complete")
                    st.session_state["live"] = res
                except Exception as e:  # noqa: BLE001
                    s.update(label="تعذرت المعالجة", state="error")
                    st.error(f"حدث خطأ أثناء المعالجة: {e}. أعد المحاولة، وإن تكرر فعطّل خيار النموذج اللغوي.")
    if st.session_state.get("live"):
        st.markdown('<div class="sec">نتيجة التحليل</div>', unsafe_allow_html=True)
        render_result(st.session_state["live"], f"live_{st.session_state['live']['input_hash']}")
    footer()

# ---------------- tab 2: list ----------------
with tabs[1]:
    df = analytics.frame()
    if df.empty:
        st.info("لا توجد شكاوى بعد. شغّل: scripts\\run_batch.py")
    else:
        f1, f2, f3, f4 = st.columns(4)
        car = f1.selectbox("الناقل", ["الكل"] + [c["name_ar"] for c in carriers()])
        cat = f2.selectbox("الفئة", ["الكل"] + [v["label_ar"] for v in TX.values()])
        stat = f3.selectbox("الحالة", ["الكل", "draft", "approved", "rejected"])
        rev = f4.selectbox("بحاجة لمراجعة", ["الكل", "نعم", "لا"])
        d = df.copy()
        if car != "الكل":
            d = d[d["carrier_ar"] == car]
        if cat != "الكل":
            d = d[d["category_ar"] == cat]
        if stat != "الكل":
            d = d[d["status"] == stat]
        if rev != "الكل":
            d = d[d["needs_review"] == (1 if rev == "نعم" else 0)]
        d = d.sort_values("received_at", ascending=False)
        st.caption(f"{len(d)} شكوى")
        view = d[["id", "received_at", "carrier_ar", "category_ar", "subcategory", "needs_review", "status", "text"]].rename(columns={
            "id": "الرقم", "received_at": "التاريخ", "carrier_ar": "الناقل", "category_ar": "الفئة", "subcategory": "الفرعية",
            "needs_review": "مراجعة", "status": "الحالة", "text": "النص"})
        ev = st.dataframe(view, hide_index=True, use_container_width=True, height=380, on_select="rerun", selection_mode="single-row")
        sel = ev.selection.rows if ev and ev.selection else []
        cid = d.iloc[sel[0]]["id"] if sel else st.query_params.get("complaint")
        if cid and cid in set(df["id"]):
            st.query_params["complaint"] = cid
            row = df[df["id"] == cid].iloc[0]
            cached = store.cached_result(row["input_hash"])
            if cached:
                st.markdown(f"#### الشكوى {cid}")
                render_result(cached, f"list_{cid}")
    footer()

# ---------------- tab 3: monthly index ----------------
with tabs[2]:
    df = analytics.frame()
    if not df.empty:
        months = sorted(df["month"].unique())
        m = st.selectbox("الشهر", months, index=len(months) - 1)
        ix = analytics.monthly_index(df, m)
        k1, k2, k3, k4 = st.columns(4)
        delta = (ix["total"] - ix["prev_total"]) if ix["prev_total"] is not None else None
        k1.metric("إجمالي الشكاوى", ix["total"], delta=delta, delta_color="inverse")
        k2.metric("المعالجة في الوقت المحدد", f"{ix['on_time_rate']:.0%}")
        k3.metric("بحاجة لمراجعة", ix["needs_review"])
        k4.metric("الناقلون", len(ix["carriers"]))
        st.markdown(badge("draft", "مسودة آلية — تتطلب مراجعة قبل النشر"), unsafe_allow_html=True)
        cdf = ix["carriers"]
        c1, c2 = st.columns(2)
        with c1:
            fig = px.bar(cdf, x="per_100k", y="carrier_ar", orientation="h", text="per_100k", color_discrete_sequence=COLORS,
                         labels={"per_100k": "شكاوى لكل 100 ألف مسافر", "carrier_ar": ""}, title="الشكاوى لكل 100 ألف مسافر")
            fig.update_layout(**PLOT, yaxis=dict(side="right"))
            st.plotly_chart(fig, use_container_width=True)
            best, worst = cdf.iloc[0], cdf.iloc[-1]
            st.caption(f"الأقل شكاوى نسبةً: {best['carrier_ar']} ({best['per_100k']:.2f})؛ الأعلى: {worst['carrier_ar']} ({worst['per_100k']:.2f}).")
        with c2:
            fig2 = px.bar(ix["categories"], x="count", y="category_ar", orientation="h", text="count", color_discrete_sequence=COLORS[1:],
                          labels={"count": "عدد الشكاوى", "category_ar": ""}, title="أعلى الفئات")
            fig2.update_layout(**PLOT, yaxis=dict(side="right", autorange="reversed"))
            st.plotly_chart(fig2, use_container_width=True)
            top = ix["categories"].iloc[0]
            st.caption(f"الفئة الأعلى هذا الشهر: {top['category_ar']} ({top['count']} شكوى).")
        with st.expander("جدول البيانات"):
            st.dataframe(cdf[["carrier_ar", "complaints", "passengers", "per_100k", "prev_per_100k", "change_pct", "on_time_rate"]].rename(columns={
                "carrier_ar": "الناقل", "complaints": "الشكاوى", "passengers": "المسافرون (صناعي)", "per_100k": "لكل 100 ألف",
                "prev_per_100k": "الشهر السابق", "change_pct": "التغير %", "on_time_rate": "في الوقت المحدد"}),
                hide_index=True, use_container_width=True)
        e1, e2, _ = st.columns([1, 1, 3])
        e1.download_button("تصدير Markdown", analytics.index_markdown(ix), file_name=f"index_{m}.md", icon=":material/description:")
        e2.download_button("تصدير DOCX", analytics.index_docx(ix), file_name=f"index_{m}.docx", icon=":material/download:",
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    footer()

# ---------------- tab 4: alerts ----------------
with tabs[3]:
    df = analytics.frame()
    a = S["alerts"]
    st.caption(f"قاعدة التنبيه: ارتفاع ≥ {a['min_increase_pct']}% في آخر {2 * a['window_days']} يوماً مقارنة بالفترة السابقة، "
               f"وبحد أدنى {a['min_count_current']} شكاوى حتى لا تُطلق الأعداد الصغيرة تنبيهات.")
    al = analytics.alerts(df) if not df.empty else []
    if not al:
        st.success("لا توجد تنبيهات حالياً.")
    for x in al:
        st.markdown(f'<div class="card"><h4>{badge("bad", "تنبيه")} ارتفاع شكاوى {esc(x["category_ar"])} لدى {esc(x["carrier_ar"])}</h4>'
                    f'<div>{ltr(x["current"])} شكوى في آخر {x["window_days"]} يوماً مقابل {ltr(x["previous"])} في الفترة السابقة '
                    f'(<b>{ltr("+" + str(x["pct"]) + "%")}</b>)</div></div>', unsafe_allow_html=True)
        w = x["weekly"].rename(columns={"received_at": "الأسبوع", "id": "الشكاوى"})
        fig = px.line(w, x="الأسبوع", y="الشكاوى", markers=True, color_discrete_sequence=["#00857A"],
                      title=f"الشكاوى الأسبوعية — {x['category_ar']} / {x['carrier_ar']}")
        fig.update_layout(**PLOT)
        st.plotly_chart(fig, use_container_width=True)
        with st.expander("جدول البيانات"):
            st.dataframe(w, hide_index=True)
    footer()

# ---------------- tab 5: evaluation ----------------
with tabs[4]:
    rep = analytics.eval_report()
    if not rep:
        st.info("لا يوجد تقرير. شغّل: scripts\\evaluate.py")
    else:
        st.caption(f"مجموعة التقييم: {rep['n']} شكوى محجوزة (gold) · الوضع: {rep['mode']} · {rep['generated_at']}")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("دقة الفئة", f"{rep['category_accuracy']:.0%}")
        m2.metric("دقة الفئة الفرعية", f"{rep['subcategory_accuracy']:.0%}")
        m3.metric("صحة الاستشهاد", f"{rep['citation_validity']:.0%}")
        m4.metric("استدعاء إخفاء البيانات", f"{rep['masking_recall']:.0%}", help=f"{rep['pii_planted']} عناصر مزروعة")
        n1, n2, n3, n4 = st.columns(4)
        n1.metric("دقة الناقل", f"{rep['carrier_accuracy']:.0%}")
        n2.metric("دقة رقم الرحلة", f"{rep['flight_number_accuracy']:.0%}")
        n3.metric("نسبة الإحالة للمراجعة", f"{rep['needs_review_share']:.0%}")
        n4.metric("الزمن (الوسيط / p95)", f"{rep['latency_median_ms']} / {rep['latency_p95_ms']} ms")
        st.warning("تنبيه منهجي: البيانات صناعية ومولَّدة من قوالب، لذا الأرقام متفائلة. الخطوة التالية: تجربة على شكاوى حقيقية مجهولة الهوية.")
        conf = pd.DataFrame(rep["confusion"]).pivot_table(index="truth", columns="pred", values="count", fill_value=0)
        fig = px.imshow(conf, text_auto=True, color_continuous_scale=[[0, "#F3F6F9"], [0.5, "#4A9BC9"], [1, "#0A2C4E"]], labels=dict(x="المتوقع", y="الصحيح", color="العدد"),
                        title="مصفوفة الالتباس (الفئة)")
        fig.update_layout(**PLOT)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("**ما يخطئ فيه النظام**")
        if rep["errors"]:
            st.dataframe(pd.DataFrame(rep["errors"])[["id", "truth", "pred", "text"]], hide_index=True, use_container_width=True)
        else:
            st.write("لا أخطاء في الفئة الفرعية على هذه المجموعة.")
        with st.expander("كل النتائج"):
            st.dataframe(pd.DataFrame(rep["rows"]), hide_index=True, use_container_width=True)
    footer()

# ---------------- tab 6: audit log ----------------
with tabs[5]:
    q = st.text_input("بحث برقم الشكوى", placeholder="مثال: C0012 أو LIVE")
    sql = "SELECT ts, complaint_id, step, model, input_hash, latency_ms, output FROM audit_log"
    params: tuple = ()
    if q:
        sql += " WHERE complaint_id LIKE ?"
        params = (f"%{q}%",)
    logs = store.query(sql + " ORDER BY id DESC LIMIT 500", params)
    st.caption("آخر 500 حدث · يشمل كل خطوة معالجة وكل قرار للموظف")
    st.dataframe(pd.DataFrame(logs), hide_index=True, use_container_width=True, height=480)
    footer()
