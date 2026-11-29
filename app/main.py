"""Streamlit UI — Passenger Complaints Copilot (Arabic RTL first, English toggle).

Run: .venv\\Scripts\\streamlit run app\\main.py
"""
from __future__ import annotations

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
from app.ui.theme import CSS, CSS_LTR, badge, ltr  # noqa: E402

S = settings()
TX = taxonomy()
DEMO_TEXT = "رحلتي من جدة للرياض تأخرت ٧ ساعات وما عطونا لا أكل ولا شي"
EXAMPLES = [
    (("تأخير — لهجة سعودية", "Delay — Saudi dialect"), DEMO_TEXT),
    (("أمتعة مفقودة — مع بيانات شخصية", "Lost bag — with personal data"),
     "شنطتي ضاعت من رحلة طيران الواحة WQ 902 من تبوك، جوالي 0551234567 ورقم هويتي 1098765432، ابي تعويض"),
    (("إلغاء — إنجليزي", "Cancellation — English"),
     "Sky Falcon cancelled my flight SF 455 from Jeddah to Riyadh two hours before departure. I want a full refund."),
    (("كرسي متحرك — فصحى", "Wheelchair — MSA"),
     "طلبت مساعدة لوالدي من ذوي الإعاقة عند الوصول إلى المدينة على رحلة NQ 230 ولم يحضر أحد لمدة ساعة كاملة."),
    (("خارج النطاق", "Out of scope"), "مواقف السيارات في المطار غالية مرة ودفعت ٢٠٠ ريال ليومين"),
]
COLORS = ["#0A2C4E", "#00857A", "#1565A8", "#15803D", "#4A7FB0", "#7FB8AE"]

st.set_page_config(page_title=S["app"]["title_ar"], layout="wide", initial_sidebar_state="auto")
st.markdown(CSS, unsafe_allow_html=True)


@st.cache_resource(show_spinner="جاري تجهيز البيانات لأول مرة… / Preparing data on first start…")
def _bootstrap() -> int:
    from app.bootstrap import ensure_data

    return ensure_data()


_bootstrap()

if "lang" not in st.session_state:
    st.session_state["lang"] = "ar"
AR = st.session_state["lang"] == "ar"
if not AR:
    st.markdown(CSS_LTR, unsafe_allow_html=True)


def t(ar: str, en: str) -> str:
    return ar if AR else en


def L(d: dict, key: str = "label") -> str:
    return d[f"{key}_ar"] if AR else d[f"{key}_en"]


def esc(x) -> str:
    return html.escape(str(x)) if x is not None else "—"


def cat_label(cat: str) -> str:
    return L(TX[cat])


def sub_label(cat: str, sub: str) -> str:
    return L(TX[cat]["subcategories"][sub])


def carrier_label(cid: str | None) -> str:
    c = carrier_by_id(cid)
    return (c["name_ar"] if AR else c["name_en"]) if c else "—"


def airport_label(code: str | None) -> str:
    if not code:
        return "—"
    return airports()[code]["ar"] if AR else code


PLOT = dict(template="plotly_white", font=dict(family="IBM Plex Sans Arabic, Segoe UI, Tahoma", size=14, color="#0B1B2B"),
            margin=dict(l=10, r=10, t=46, b=10), title_font=dict(size=16, color="#0A2C4E"),
            paper_bgcolor="#FFFFFF", plot_bgcolor="#FFFFFF")
YSIDE = "right" if AR else "left"

REASON_EN = {"ثقة التصنيف منخفضة": "Low classification confidence", "تعذر التحقق من المادة المستشهد بها": "Citation could not be verified",
             "خارج نطاق اللائحة — يُحال لجهة أخرى": "Out of scope — route to another channel"}
FIELD_EN = {"الناقل": "carrier", "رقم الرحلة": "flight number", "مدة التأخير": "delay duration"}


def reason_label(r: str) -> str:
    if AR:
        return r
    if r.startswith("بيانات ناقصة: "):
        return "Missing data: " + ", ".join(FIELD_EN.get(x.strip(), x.strip()) for x in r.split(": ", 1)[1].split("،"))
    return REASON_EN.get(r, r)


def footer() -> None:
    st.markdown(f'<div class="footer">{S["app"]["footer_ar"]}<br>{S["app"]["footer_en"]}</div>', unsafe_allow_html=True)


@st.cache_data(ttl=5)
def lm_status() -> dict:
    return server_status(timeout=1.5)


# ---------------- top bar: language ----------------
_, lang_col = st.columns([3, 1])
def _flip_lang() -> None:
    st.session_state["lang"] = "en" if st.session_state["lang"] == "ar" else "ar"


with lang_col:
    st.button("English" if AR else "العربية", icon=":material/translate:", on_click=_flip_lang, key="lang_btn",
              help=t("تبديل لغة الواجهة", "Switch interface language"), use_container_width=True)

# ---------------- sidebar ----------------
with st.sidebar:
    st.markdown(f"### {t('الإعدادات', 'Settings')}")
    stt = lm_status()
    if stt["ok"]:
        st.markdown(badge("ok", t("LM Studio متصل", "LM Studio connected")) + f'<div class="muted">{esc(", ".join(stt["models"][:2]))}</div>',
                    unsafe_allow_html=True)
    else:
        st.markdown(badge("warn", t("LM Studio غير متصل", "LM Studio not connected")), unsafe_allow_html=True)
        st.caption(t("يعمل التصنيف بالقواعد الحتمية. لتفعيل النموذج: شغّل الخادم في LM Studio على المنفذ 1234 ثم أعد التحميل.",
                     "Classification runs on deterministic rules. To enable the model: start the LM Studio server on port 1234, then reload."))
    use_llm = st.toggle(t("استخدام النموذج اللغوي المحلي", "Use local language model"), value=False, disabled=not stt["ok"],
                        help=t("عند الإيقاف: تصنيف حتمي بالكلمات المفتاحية. المبالغ والمواد لا تأتي من النموذج في كل الأحوال.",
                               "When off: deterministic keyword classification. Amounts and articles never come from the model."))
    st.divider()
    items = [t("يعمل محلياً بالكامل دون أي خدمة سحابية", "Runs fully local, no cloud services"),
             t("إخفاء البيانات الشخصية قبل أي معالجة", "Personal data masked before any processing"),
             t("المواد والمبالغ من جدول القواعد فقط", "Articles and amounts come only from the rules table"),
             t("كل خطوة وكل قرار مسجّل في السجل", "Every step and decision is in the audit log"),
             t("الموظف يعتمد كل مخرج قبل إرساله", "An officer approves every output")]
    st.markdown(f'<div class="side-title">{t("ضوابط النظام", "System safeguards")}</div>' + "".join(
        f'<div class="side-item"><span class="side-dot"></span><span>{x}</span></div>' for x in items), unsafe_allow_html=True)
    st.markdown(f'<div class="muted" style="margin-top:10px">'
                f'{t("1 وحدة حقوق سحب خاصة ≈", "1 SDR ≈")} {S["currency"]["sdr_to_sar"]} {t("ريال (تقريبي)", "SAR (approximate)")}</div>',
                unsafe_allow_html=True)

# ---------------- hero + KPIs ----------------
_df_all = analytics.frame()
_alerts_all = analytics.alerts(_df_all) if not _df_all.empty else []
_llm_chip = (f'<span class="chip ok">{t("النموذج المحلي متصل", "Local model connected")}</span>' if stt["ok"]
             else f'<span class="chip warn">{t("وضع القواعد الحتمية", "Deterministic rules mode")}</span>')
st.markdown(f"""
<div class="hero">
  <h1>{t(S['app']['title_ar'], S['app']['title_en'])}</h1>
  <p class="sub">{t("أداة دعم قرار لمعالجة شكاوى المسافرين وفق لائحة حماية حقوق المسافرين — يعتمد الموظف المختص كل مخرج",
                    "Decision support for passenger complaints under the Passenger Rights Protection Regulations — an officer approves every output")}</p>
  <div class="chips"><span class="chip">{t("تشغيل محلي بالكامل", "Fully local")}</span><span class="chip">{t("إنسان في الحلقة", "Human in the loop")}</span>
  <span class="chip">{t("سجل تدقيق كامل", "Full audit trail")}</span>{_llm_chip}</div>
</div>""", unsafe_allow_html=True)
if not _df_all.empty:
    _rev = int(_df_all["needs_review"].sum())
    _ontime = _df_all["on_time"].mean()
    st.markdown(f"""<div class="kpis">
      <div class="kpi navy"><div class="v">{len(_df_all):,}</div><div class="l">{t("شكوى معالجة (بيانات صناعية)", "Complaints processed (synthetic)")}</div></div>
      <div class="kpi blue"><div class="v">{_ontime:.0%}</div><div class="l">{t("المعالجة في الوقت المحدد", "Resolved on time")}</div></div>
      <div class="kpi"><div class="v">{_rev}</div><div class="l">{t("محالة للمراجعة البشرية", "Routed to human review")}</div></div>
      <div class="kpi {'alert' if _alerts_all else ''}"><div class="v">{len(_alerts_all)}</div><div class="l">{t("تنبيهات اتجاه نشطة", "Active trend alerts")}</div></div>
    </div>""", unsafe_allow_html=True)

tabs = st.tabs([f":material/edit_note: {t('شكوى جديدة', 'New complaint')}", f":material/list_alt: {t('قائمة الشكاوى', 'Complaints')}",
                f":material/bar_chart: {t('المؤشر الشهري', 'Monthly index')}", f":material/notifications_active: {t('التنبيهات', 'Alerts')}",
                f":material/fact_check: {t('التقييم', 'Evaluation')}", f":material/history: {t('السجل', 'Audit log')}"])

STEP_NAMES = {"normalize": ("تطبيع النص", "Normalize"), "mask_pii": ("إخفاء البيانات", "Mask PII"), "extract_regex": ("الاستخراج", "Extract"),
              "classify": ("التصنيف", "Classify"), "retrieve": ("استرجاع المواد", "Retrieve articles"),
              "select_articles": ("التحقق من الاستشهاد", "Validate citation"), "rules_engine": ("محرك القواعد", "Rules engine"),
              "draft_reply": ("مسودة الرد", "Draft reply")}


def render_result(r: dict, key: str) -> None:
    f = r["fields"]
    arts0 = ", ".join(str(q["number"]) for q in r["quotes"]) or "—"
    sdr = sum(e.get("amount_sdr") or 0 for e in r["entitlements"])
    money = f'{sdr:,} SDR ≈ {round(sdr * S["currency"]["sdr_to_sar"]):,} SAR' if sdr else t("حسب الحالة", "Case dependent")
    st.markdown(f"""<div class="summary">
      <div class="sum"><div class="l">{t("التصنيف", "Classification")}</div><div class="v">{esc(cat_label(r["category"]))} / {esc(sub_label(r["category"], r["subcategory"]))}</div></div>
      <div class="sum teal"><div class="l">{t("المواد النظامية", "Regulation articles")}</div><div class="v">{t("المادة", "Article")} {esc(arts0)}</div></div>
      <div class="sum green"><div class="l">{t("إجمالي التعويض المحدد", "Fixed compensation total")}</div><div class="v">{ltr(money)}</div></div>
      <div class="sum"><div class="l">{t("زمن المعالجة", "Processing time")}</div><div class="v">{ltr(str(r["latency_ms"]) + " ms")}</div></div>
    </div>""", unsafe_allow_html=True)
    st.markdown('<div class="stepper">' + "".join(
        f'<span>✓ {t(*STEP_NAMES.get(s["step"], (s["step"], s["step"])))}</span>' for s in r["steps"]) + "</div>", unsafe_allow_html=True)
    state = (badge("review", t("بحاجة لمراجعة بشرية", "Needs human review")) if r["needs_review"]
             else badge("draft", t("مسودة جاهزة للاعتماد", "Draft ready for approval")))
    st.markdown(state + "".join(badge("warn", esc(reason_label(x))) for x in r["review_reasons"])
                + f'<span class="muted"> · {t("المصنِّف", "Classifier")}: {ltr(esc(r["model"]))}</span>', unsafe_allow_html=True)
    if r.get("llm_note"):
        st.caption(r["llm_note"])

    c1, c2 = st.columns(2)
    with c1:
        pii = ", ".join(sorted({p["type"] for p in r["pii"]})) or t("لا يوجد", "None")
        st.markdown(f'<div class="card accent"><h4><span class="step">1</span>{t("النص بعد إخفاء البيانات الشخصية", "Text after masking personal data")}</h4>'
                    f'<div dir="auto">{esc(r["masked"])}</div>'
                    f'<div class="muted">{t("بيانات مخفية", "Masked")}: {esc(pii)}</div></div>', unsafe_allow_html=True)
        if f.get("origin") and f.get("destination"):
            route = f'{airport_label(f["origin"])} → {airport_label(f["destination"])}' if not AR else \
                f'{airport_label(f["origin"])} ← {airport_label(f["destination"])}'
        else:
            route = airport_label(f.get("destination"))
        rows = [(t("الناقل", "Carrier"), esc(carrier_label(f.get("carrier")))), (t("رقم الرحلة", "Flight no."), ltr(esc(f.get("flight_number")))),
                (t("التاريخ", "Date"), ltr(esc(f.get("flight_date")))), (t("المسار", "Route"), esc(route)),
                (t("مدة التأخير", "Delay"), ltr(f'{f["delay_hours"]:g} h') if f.get("delay_hours") else "—"),
                (t("الرعاية لم تُقدَّم", "Care not provided"), t("نعم", "Yes") if f.get("care_not_provided") else t("لا", "No"))]
        kv = "".join(f"<div>{k}</div><div>{v}</div>" for k, v in rows)
        st.markdown(f'<div class="card"><h4><span class="step">2</span>{t("البيانات المستخرجة", "Extracted fields")}</h4>'
                    f'<div class="kv">{kv}</div></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="card"><h4><span class="step">3</span>{t("التصنيف", "Classification")}</h4>'
                    f'<div><b>{esc(cat_label(r["category"]))}</b> / {esc(sub_label(r["category"], r["subcategory"]))} '
                    f'<span class="muted">({ltr(r["category"] + "/" + r["subcategory"])})</span></div>'
                    f'<div class="muted">{t("الثقة", "Confidence")}: {ltr(r["confidence"])} · {t("الدرجة المركبة", "Combined score")}: {ltr(r["score"])}</div></div>',
                    unsafe_allow_html=True)
    with c2:
        if r["quotes"]:
            q_html = ""
            for q in r["quotes"]:
                q_html += (f'<div style="margin-bottom:8px"><b>{t("المادة", "Article")} {q["number"]}</b> — {ltr(esc(q["title_en"]))} '
                           f'<span class="muted">({t("ص", "p.")} {q["page"]}{t("، ", ", ")}{t("النص الإنجليزي الرسمي", "official English text")})</span>'
                           f'<div class="quote">{esc(q["text"])}</div></div>')
            ret = ", ".join(str(x["number"]) for x in r["retrieved"])
            st.markdown(f'<div class="card accent"><h4><span class="step">4</span>{t("المادة النظامية", "Regulation article")}</h4>{q_html}'
                        f'<div class="muted">{t("المواد المسترجعة", "Retrieved articles")}: {ltr(ret)} · '
                        f'{t("الاستشهاد ضمن المسترجع", "Citation within retrieved set")}: '
                        f'{t("نعم", "Yes") if r["citation_valid"] else t("لا", "No")}</div></div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="card accent"><h4><span class="step">4</span>{t("المادة النظامية", "Regulation article")}</h4>'
                        f'<div>{t("لا توجد مادة منطبقة — خارج النطاق", "No applicable article — out of scope")}</div></div>', unsafe_allow_html=True)
        title5 = t("الاستحقاق — من جدول القواعد", "Entitlement — from the rules table")
        if r["entitlements"]:
            e_html = ""
            for e in r["entitlements"]:
                amt = (f'<span class="amt">{ltr(str(e["amount_sdr"]) + " SDR ≈ " + format(e["amount_sar_approx"], ",") + " SAR")}</span>'
                       if e.get("amount_sdr") else "")
                ver = "" if e.get("verified_by_human") else badge("warn", t("قاعدة غير متحقق منها", "Unverified rule"))
                e_html += (f'<div class="ent">{esc(e["entitlement_ar"] if AR else e["entitlement_en"])} {amt}<br>'
                           f'<span class="muted">{ltr(e["id"])} · {esc(e["article"])} ({esc(e["paragraph"])})</span> {ver}</div>')
            st.markdown(f'<div class="card money"><h4><span class="step">5</span>{title5}</h4>{e_html}</div>', unsafe_allow_html=True)
        else:
            st.markdown(f'<div class="card money"><h4><span class="step">5</span>{title5}</h4>'
                        f'<div>{t("لا توجد قاعدة منطبقة على البيانات الحالية", "No rule applies to the current data")}</div></div>',
                        unsafe_allow_html=True)

    st.markdown(f'<div class="card" style="margin-bottom:0"><h4><span class="step">6</span>'
                f'{t("مسودة الرد — قابلة للتعديل", "Draft reply (Arabic, formal) — editable")}</h4></div>', unsafe_allow_html=True)
    reply = st.text_area(t("نص الرد", "Reply text"), value=r["reply"], height=330, key=f"reply_{key}", label_visibility="collapsed")
    b1, b2, _ = st.columns([1, 1, 3])
    if b1.button(t("اعتماد", "Approve"), type="primary", key=f"ok_{key}", icon=":material/check_circle:", use_container_width=True):
        store.decide(r["input_hash"], r["complaint_id"], "approved", reply)
        st.toast(t("تم اعتماد الرد وتسجيله في السجل", "Reply approved and logged"))
        st.session_state[f"decided_{key}"] = "approved"
    with b2.popover(t("رفض", "Reject"), icon=":material/cancel:", use_container_width=True):
        st.write(t("تأكيد رفض المسودة؟", "Confirm rejecting this draft?"))
        if st.button(t("تأكيد الرفض", "Confirm reject"), key=f"rej_{key}"):
            store.decide(r["input_hash"], r["complaint_id"], "rejected", reply)
            st.session_state[f"decided_{key}"] = "rejected"
            st.rerun()
    d = st.session_state.get(f"decided_{key}")
    if d:
        st.markdown(badge("ok", t("معتمد", "Approved")) if d == "approved" else badge("bad", t("مرفوض", "Rejected")), unsafe_allow_html=True)
    with st.expander(t("تفاصيل الخطوات وزمن كل خطوة", "Step details and timing")):
        st.dataframe(pd.DataFrame(r["steps"]), hide_index=True, use_container_width=True)


# ---------------- tab 1: new complaint ----------------
with tabs[0]:
    st.markdown(f'<div class="sec">{t("إدخال الشكوى", "Complaint input")}</div>', unsafe_allow_html=True)
    labels = [t(*lab) for lab, _ in EXAMPLES]
    ex = st.pills(t("أمثلة جاهزة", "Ready examples"), list(range(len(EXAMPLES))), default=0, key="example",
                  format_func=lambda i: labels[i])
    ex_text = EXAMPLES[ex][1] if ex is not None else DEMO_TEXT
    text = st.text_area(t("نص الشكوى", "Complaint text"), value=ex_text, height=110, key=f"txt_{ex}",
                        help=t("الصق شكوى بالعربية الفصحى أو اللهجة السعودية أو الإنجليزية. تُخفى البيانات الشخصية تلقائياً.",
                               "Paste a complaint in MSA, Saudi dialect or English. Personal data is masked automatically."))
    if st.button(t("تحليل الشكوى", "Analyze complaint"), type="primary", icon=":material/play_arrow:"):
        if not text.strip():
            st.error(t("نص الشكوى فارغ. الصق نص الشكوى ثم اضغط «تحليل الشكوى».", "The complaint is empty. Paste the text, then press Analyze."))
        else:
            with st.status(t("جاري المعالجة…", "Processing…"), expanded=False) as s:
                try:
                    res = process(text, complaint_id=f"LIVE-{store.sha(text)[:6]}", use_llm=use_llm, use_cache=False)
                    for stp in res["steps"]:
                        s.write(f"✓ {t(*STEP_NAMES.get(stp['step'], (stp['step'], stp['step'])))} — {stp['ms']} ms")
                    s.update(label=t(f"اكتملت المعالجة في {res['latency_ms']} ms", f"Done in {res['latency_ms']} ms"), state="complete")
                    st.session_state["live"] = res
                except Exception as e:  # noqa: BLE001
                    s.update(label=t("تعذرت المعالجة", "Processing failed"), state="error")
                    st.error(t(f"حدث خطأ أثناء المعالجة: {e}. أعد المحاولة، وإن تكرر فعطّل خيار النموذج اللغوي.",
                               f"Processing error: {e}. Retry; if it repeats, turn off the language model option."))
    if st.session_state.get("live"):
        st.markdown(f'<div class="sec">{t("نتيجة التحليل", "Analysis result")}</div>', unsafe_allow_html=True)
        render_result(st.session_state["live"], f"live_{st.session_state['live']['input_hash']}")
    footer()

# ---------------- tab 2: list ----------------
with tabs[1]:
    df = analytics.frame()
    if df.empty:
        st.info(t("لا توجد شكاوى بعد. شغّل: scripts\\run_batch.py", "No complaints yet. Run: scripts\\run_batch.py"))
    else:
        ALL = t("الكل", "All")
        ccol, catcol = ("carrier_ar", "category_ar") if AR else ("carrier_en", "category_en")
        f1, f2, f3, f4 = st.columns(4)
        car = f1.selectbox(t("الناقل", "Carrier"), [ALL] + [c["name_ar"] if AR else c["name_en"] for c in carriers()])
        cat = f2.selectbox(t("الفئة", "Category"), [ALL] + [L(v) for v in TX.values()])
        status_map = {"draft": t("مسودة", "Draft"), "approved": t("معتمد", "Approved"), "rejected": t("مرفوض", "Rejected")}
        stat = f3.selectbox(t("الحالة", "Status"), [ALL] + list(status_map), format_func=lambda s: status_map.get(s, s))
        yes, no = t("نعم", "Yes"), t("لا", "No")
        rev = f4.selectbox(t("بحاجة لمراجعة", "Needs review"), [ALL, yes, no])
        d = df.copy()
        if car != ALL:
            d = d[d[ccol] == car]
        if cat != ALL:
            d = d[d[catcol] == cat]
        if stat != ALL:
            d = d[d["status"] == stat]
        if rev != ALL:
            d = d[d["needs_review"] == (1 if rev == yes else 0)]
        d = d.sort_values("received_at", ascending=False)
        st.caption(f"{len(d)} {t('شكوى', 'complaints')}")
        view = d[["id", "received_at", ccol, catcol, "subcategory", "needs_review", "status", "text"]].rename(columns={
            "id": t("الرقم", "ID"), "received_at": t("التاريخ", "Received"), ccol: t("الناقل", "Carrier"), catcol: t("الفئة", "Category"),
            "subcategory": t("الفرعية", "Sub-category"), "needs_review": t("مراجعة", "Review"), "status": t("الحالة", "Status"),
            "text": t("النص", "Text")})
        ev = st.dataframe(view, hide_index=True, use_container_width=True, height=380, on_select="rerun", selection_mode="single-row")
        sel = ev.selection.rows if ev and ev.selection else []
        cid = d.iloc[sel[0]]["id"] if sel else st.query_params.get("complaint")
        if cid and cid in set(df["id"]):
            st.query_params["complaint"] = cid
            row = df[df["id"] == cid].iloc[0]
            cached = store.cached_result(row["input_hash"])
            if cached:
                st.markdown(f'<div class="sec">{t("الشكوى", "Complaint")} {esc(cid)}</div>', unsafe_allow_html=True)
                render_result(cached, f"list_{cid}")
    footer()

# ---------------- tab 3: monthly index ----------------
with tabs[2]:
    df = analytics.frame()
    if not df.empty:
        months = sorted(df["month"].unique())
        m = st.selectbox(t("الشهر", "Month"), months, index=len(months) - 1)
        ix = analytics.monthly_index(df, m)
        k1, k2, k3, k4 = st.columns(4)
        delta = (ix["total"] - ix["prev_total"]) if ix["prev_total"] is not None else None
        k1.metric(t("إجمالي الشكاوى", "Total complaints"), ix["total"], delta=delta, delta_color="inverse")
        k2.metric(t("المعالجة في الوقت المحدد", "Resolved on time"), f"{ix['on_time_rate']:.0%}")
        k3.metric(t("بحاجة لمراجعة", "Needs review"), ix["needs_review"])
        k4.metric(t("الناقلون", "Carriers"), len(ix["carriers"]))
        st.markdown(badge("draft", t("مسودة آلية — تتطلب مراجعة قبل النشر", "Automated draft — review before publishing")), unsafe_allow_html=True)
        cdf = ix["carriers"]
        ccol = "carrier_ar" if AR else "carrier_en"
        catcol = "category_ar" if AR else "category_en"
        c1, c2 = st.columns(2)
        with c1:
            fig = px.bar(cdf, x="per_100k", y=ccol, orientation="h", text="per_100k", color_discrete_sequence=COLORS,
                         labels={"per_100k": t("شكاوى لكل 100 ألف مسافر", "Complaints per 100k passengers"), ccol: ""},
                         title=t("الشكاوى لكل 100 ألف مسافر", "Complaints per 100,000 passengers"))
            fig.update_layout(**PLOT, yaxis=dict(side=YSIDE))
            st.plotly_chart(fig, use_container_width=True)
            best, worst = cdf.iloc[0], cdf.iloc[-1]
            st.caption(t(f"الأقل شكاوى نسبةً: {best[ccol]} ({best['per_100k']:.2f})؛ الأعلى: {worst[ccol]} ({worst['per_100k']:.2f}).",
                         f"Lowest rate: {best[ccol]} ({best['per_100k']:.2f}); highest: {worst[ccol]} ({worst['per_100k']:.2f})."))
        with c2:
            fig2 = px.bar(ix["categories"], x="count", y=catcol, orientation="h", text="count", color_discrete_sequence=COLORS[1:],
                          labels={"count": t("عدد الشكاوى", "Complaints"), catcol: ""}, title=t("أعلى الفئات", "Top categories"))
            fig2.update_layout(**PLOT, yaxis=dict(side=YSIDE, autorange="reversed"))
            st.plotly_chart(fig2, use_container_width=True)
            top = ix["categories"].iloc[0]
            st.caption(t(f"الفئة الأعلى هذا الشهر: {top[catcol]} ({top['count']} شكوى).",
                         f"Top category this month: {top[catcol]} ({top['count']} complaints)."))
        with st.expander(t("جدول البيانات", "Data table")):
            st.dataframe(cdf[[ccol, "complaints", "passengers", "per_100k", "prev_per_100k", "change_pct", "on_time_rate"]].rename(columns={
                ccol: t("الناقل", "Carrier"), "complaints": t("الشكاوى", "Complaints"), "passengers": t("المسافرون (صناعي)", "Passengers (synthetic)"),
                "per_100k": t("لكل 100 ألف", "Per 100k"), "prev_per_100k": t("الشهر السابق", "Previous month"),
                "change_pct": t("التغير %", "Change %"), "on_time_rate": t("في الوقت المحدد", "On time")}),
                hide_index=True, use_container_width=True)
        e1, e2, _ = st.columns([1, 1, 3])
        e1.download_button(t("تصدير Markdown", "Export Markdown"), analytics.index_markdown(ix), file_name=f"index_{m}.md",
                           icon=":material/description:")
        e2.download_button(t("تصدير DOCX", "Export DOCX"), analytics.index_docx(ix), file_name=f"index_{m}.docx", icon=":material/download:",
                           mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        st.caption(t("ملف التصدير باللغة العربية.", "The exported report is in Arabic."))
    footer()

# ---------------- tab 4: alerts ----------------
with tabs[3]:
    df = analytics.frame()
    a = S["alerts"]
    st.caption(t(f"قاعدة التنبيه: ارتفاع ≥ {a['min_increase_pct']}% في آخر {2 * a['window_days']} يوماً مقارنة بالفترة السابقة، "
                 f"وبحد أدنى {a['min_count_current']} شكاوى حتى لا تُطلق الأعداد الصغيرة تنبيهات.",
                 f"Alert rule: increase ≥ {a['min_increase_pct']}% in the last {2 * a['window_days']} days vs the previous period, "
                 f"with a minimum of {a['min_count_current']} complaints so small numbers do not trigger alerts."))
    al = analytics.alerts(df) if not df.empty else []
    if not al:
        st.success(t("لا توجد تنبيهات حالياً.", "No alerts right now."))
    for x in al:
        cat_x = x["category_ar"] if AR else x["category_en"]
        car_x = x["carrier_ar"] if AR else x["carrier_en"]
        head = t(f"ارتفاع شكاوى {esc(cat_x)} لدى {esc(car_x)}", f"{esc(cat_x)} complaints rising at {esc(car_x)}")
        body = t(f'{ltr(x["current"])} شكوى في آخر {x["window_days"]} يوماً مقابل {ltr(x["previous"])} في الفترة السابقة',
                 f'{ltr(x["current"])} complaints in the last {x["window_days"]} days vs {ltr(x["previous"])} in the previous period')
        st.markdown(f'<div class="card"><h4>{badge("bad", t("تنبيه", "Alert"))} {head}</h4>'
                    f'<div>{body} (<b>{ltr("+" + str(x["pct"]) + "%")}</b>)</div></div>', unsafe_allow_html=True)
        wk, cn = t("الأسبوع", "Week"), t("الشكاوى", "Complaints")
        w = x["weekly"].rename(columns={"received_at": wk, "id": cn})
        fig = px.line(w, x=wk, y=cn, markers=True, color_discrete_sequence=["#00857A"],
                      title=t(f"الشكاوى الأسبوعية — {cat_x} / {car_x}", f"Weekly complaints — {cat_x} / {car_x}"))
        fig.update_layout(**PLOT)
        st.plotly_chart(fig, use_container_width=True)
        with st.expander(t("جدول البيانات", "Data table")):
            st.dataframe(w, hide_index=True)
    footer()

# ---------------- tab 5: evaluation ----------------
with tabs[4]:
    rep = analytics.eval_report()
    if not rep:
        st.info(t("لا يوجد تقرير. شغّل: scripts\\evaluate.py", "No report yet. Run: scripts\\evaluate.py"))
    else:
        st.caption(t(f"مجموعة التقييم: {rep['n']} شكوى محجوزة (gold) · الوضع: {rep['mode']} · {rep['generated_at']}",
                     f"Gold set: {rep['n']} held-out complaints · mode: {rep['mode']} · {rep['generated_at']}"))
        m1, m2, m3, m4 = st.columns(4)
        m1.metric(t("دقة الفئة", "Category accuracy"), f"{rep['category_accuracy']:.0%}")
        m2.metric(t("دقة الفئة الفرعية", "Sub-category accuracy"), f"{rep['subcategory_accuracy']:.0%}")
        m3.metric(t("صحة الاستشهاد", "Citation validity"), f"{rep['citation_validity']:.0%}")
        m4.metric(t("استدعاء إخفاء البيانات", "PII masking recall"), f"{rep['masking_recall']:.0%}",
                  help=t(f"{rep['pii_planted']} عناصر مزروعة", f"{rep['pii_planted']} planted items"))
        n1, n2, n3, n4 = st.columns(4)
        n1.metric(t("دقة الناقل", "Carrier accuracy"), f"{rep['carrier_accuracy']:.0%}")
        n2.metric(t("دقة رقم الرحلة", "Flight no. accuracy"), f"{rep['flight_number_accuracy']:.0%}")
        n3.metric(t("نسبة الإحالة للمراجعة", "Routed to review"), f"{rep['needs_review_share']:.0%}")
        n4.metric(t("الزمن (الوسيط / p95)", "Latency (median / p95)"), f"{rep['latency_median_ms']} / {rep['latency_p95_ms']} ms")
        st.warning(t("تنبيه منهجي: البيانات صناعية ومولَّدة من قوالب، لذا الأرقام متفائلة. الخطوة التالية: تجربة على شكاوى حقيقية مجهولة الهوية.",
                     "Method note: the data is synthetic and template-generated, so these numbers are optimistic. "
                     "Next step: a pilot on real anonymized complaints."))
        conf = pd.DataFrame(rep["confusion"]).pivot_table(index="truth", columns="pred", values="count", fill_value=0)
        fig = px.imshow(conf, text_auto=True, color_continuous_scale=[[0, "#F3F6F9"], [0.5, "#4A9BC9"], [1, "#0A2C4E"]],
                        labels=dict(x=t("المتوقع", "Predicted"), y=t("الصحيح", "Actual"), color=t("العدد", "Count")),
                        title=t("مصفوفة الالتباس (الفئة)", "Confusion matrix (category)"))
        fig.update_layout(**PLOT)
        st.plotly_chart(fig, use_container_width=True)
        st.markdown(f'<div class="sec">{t("ما يخطئ فيه النظام", "What it gets wrong")}</div>', unsafe_allow_html=True)
        if rep["errors"]:
            st.dataframe(pd.DataFrame(rep["errors"])[["id", "truth", "pred", "text"]], hide_index=True, use_container_width=True)
        else:
            st.write(t("لا أخطاء في الفئة الفرعية على هذه المجموعة.", "No sub-category errors on this set."))
        with st.expander(t("كل النتائج", "All results")):
            st.dataframe(pd.DataFrame(rep["rows"]), hide_index=True, use_container_width=True)
    footer()

# ---------------- tab 6: audit log ----------------
with tabs[5]:
    q = st.text_input(t("بحث برقم الشكوى", "Search by complaint ID"), placeholder=t("مثال: C0012 أو LIVE", "e.g. C0012 or LIVE"))
    sql = "SELECT ts, complaint_id, step, model, input_hash, latency_ms, output FROM audit_log"
    params: tuple = ()
    if q:
        sql += " WHERE complaint_id LIKE ?"
        params = (f"%{q}%",)
    logs = store.query(sql + " ORDER BY id DESC LIMIT 500", params)
    st.caption(t("آخر 500 حدث · يشمل كل خطوة معالجة وكل قرار للموظف", "Last 500 events · every processing step and every officer decision"))
    st.dataframe(pd.DataFrame(logs), hide_index=True, use_container_width=True, height=480)
    footer()
