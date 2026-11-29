"""RTL theme — navy / blue / teal-green civil-aviation palette. Colors are tokens only (see DESIGN.md)."""

CSS = """
<style>
:root{
  --navy-900:#06203A; --navy-800:#0A2C4E; --navy-700:#0F3B66; --blue-600:#1565A8; --blue-500:#1E7FC8;
  --teal-600:#00857A; --teal-500:#00A090; --green-600:#15803D; --green-100:#DCF5E8;
  --color-primary:var(--navy-800); --color-accent:var(--teal-600); --color-on-primary:#FFFFFF;
  --color-bg:#F3F6F9; --color-surface:#FFFFFF; --color-border:#DCE3EA; --color-text:#0B1B2B; --color-text-muted:#4A5B6C;
  --color-success:#15803D; --color-warning:#B45309; --color-danger:#B91C1C; --color-info:#1565A8;
  --radius:10px; --shadow:0 1px 2px rgba(6,32,58,.06), 0 4px 14px rgba(6,32,58,.05);
}
html, body, .stApp, .stMarkdown, .stTextArea textarea, .stButton button, .stTabs, input, textarea, select, label, h1, h2, h3, h4 {
  font-family: "IBM Plex Sans Arabic","Segoe UI","Tahoma",sans-serif !important; }
.stApp { background: var(--color-bg); color: var(--color-text); }
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stDecoration"] { background-image: linear-gradient(90deg, #06203A 0%, #1565A8 55%, #00A090 100%) !important; height: 3px; }
.stTextArea textarea { unicode-bidi: plaintext; }
[data-testid="stMainBlockContainer"], .main .block-container { direction: rtl; text-align: right; max-width: 1320px; padding-top: 1.2rem; }
p, li { font-size: 16px; line-height: 1.65; }

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] { direction: rtl; text-align: right; background: linear-gradient(180deg, var(--navy-900), var(--navy-700)); }
[data-testid="stSidebar"] * { color: #E6EEF6 !important; }
[data-testid="stSidebar"] .muted { color: #A9BCD0 !important; }
[data-testid="stSidebar"] .b-warn, [data-testid="stSidebar"] .b-review { color: #92400E !important; }
[data-testid="stSidebar"] .b-ok { color: #0F5132 !important; }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,.15); }
.side-title { font-weight: 700; font-size: 15px; letter-spacing: .2px; margin: 4px 0 8px; color: #fff !important; }
.side-item { display:flex; gap:8px; align-items:flex-start; padding:6px 0; font-size:14px; border-bottom:1px solid rgba(255,255,255,.08); }
.side-dot { width:8px; height:8px; border-radius:50%; background: var(--teal-500); margin-top:8px; flex:none; }

/* ---------- hero ---------- */
.hero { background: linear-gradient(120deg, var(--navy-900) 0%, var(--navy-700) 55%, var(--blue-600) 100%);
        color:#fff; border-radius: 14px; padding: 22px 26px; margin-bottom: 14px; position: relative; overflow: hidden; box-shadow: var(--shadow); }
.hero:after { content:""; position:absolute; inset:auto -60px -80px auto; width:260px; height:260px; border-radius:50%;
              background: radial-gradient(circle, rgba(0,160,144,.45), rgba(0,160,144,0) 70%); }
.hero h1 { color:#fff !important; font-size: 26px; font-weight: 700; margin: 0 0 4px; padding:0; }
.hero .sub { color:#C9D8E8; font-size: 15px; margin:0; }
.hero .chips { margin-top: 12px; display:flex; flex-wrap:wrap; gap:8px; }
.chip { background: rgba(255,255,255,.12); border:1px solid rgba(255,255,255,.22); color:#fff; padding: 3px 12px; border-radius: 999px; font-size: 13px; }
.chip.ok { background: rgba(0,160,144,.28); border-color: rgba(0,160,144,.6); }
.chip.warn { background: rgba(245,158,11,.22); border-color: rgba(245,158,11,.55); }

/* ---------- KPI strip ---------- */
.kpis { display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 12px; margin-bottom: 14px; }
.kpi { background: var(--color-surface); border:1px solid var(--color-border); border-radius: var(--radius); padding: 14px 16px; box-shadow: var(--shadow);
       border-top: 3px solid var(--teal-600); }
.kpi .v { font-size: 26px; font-weight: 700; color: var(--navy-800); font-variant-numeric: tabular-nums; line-height:1.2; }
.kpi .l { font-size: 13px; color: var(--color-text-muted); }
.kpi.alert { border-top-color: var(--color-danger); } .kpi.alert .v { color: var(--color-danger); }
.kpi.blue { border-top-color: var(--blue-600); } .kpi.navy { border-top-color: var(--navy-800); }
@media (max-width: 900px){ .kpis { grid-template-columns: repeat(2, minmax(0,1fr)); } }

/* ---------- tabs ---------- */
.stTabs [data-baseweb="tab-list"] { direction: rtl; gap: 6px; background: var(--color-surface); padding: 6px; border-radius: 12px;
                                    border:1px solid var(--color-border); box-shadow: var(--shadow); }
.stTabs [data-baseweb="tab"] { min-height: 44px; padding: 0 16px; border-radius: 8px; font-size: 15px; color: var(--color-text-muted); }
.stTabs [data-baseweb="tab"]:hover { background: #EEF3F8; color: var(--navy-800); }
.stTabs [aria-selected="true"] { background: var(--navy-800) !important; color: #fff !important; font-weight: 700; }
.stTabs [aria-selected="true"] p { color:#fff !important; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display:none; }
.stTabs [data-baseweb="tab-panel"] { padding-top: 14px; }

/* ---------- buttons / inputs ---------- */
.stButton button[kind="primary"], .stDownloadButton button { background: var(--navy-800); border-color: var(--navy-800); color:#fff; min-height:44px; border-radius: 8px; }
.stButton button[kind="primary"]:hover { background: var(--blue-600); border-color: var(--blue-600); }
.stButton button { min-height: 44px; border-radius: 8px; white-space: nowrap; }
.stButton button p { white-space: nowrap; }
.st-key-lang_btn button { min-width: 120px; }
.stTextArea textarea { direction: rtl; text-align: right; font-size: 16px; line-height: 1.65; background: #fff; border-radius: 8px; }
button:focus-visible, textarea:focus-visible, [role="tab"]:focus-visible { outline: 2px solid var(--teal-600) !important; outline-offset: 2px; }

/* ---------- cards ---------- */
.card { background: var(--color-surface); border:1px solid var(--color-border); border-radius: var(--radius); padding: 16px 18px;
        margin-bottom: 12px; box-shadow: var(--shadow); }
.card h4 { display:flex; align-items:center; gap:10px; margin: 0 0 10px; font-size: 16px; font-weight: 700; color: var(--navy-800); padding:0; }
.step { width: 26px; height: 26px; border-radius: 50%; background: var(--navy-800); color:#fff; display:inline-flex; align-items:center;
        justify-content:center; font-size: 13px; font-weight:700; flex:none; }
.card.accent { border-inline-start: 4px solid var(--teal-600); }
.card.money { border-inline-start: 4px solid var(--green-600); }
.muted { color: var(--color-text-muted); font-size: 14px; }
.quote { border-inline-start: 3px solid var(--blue-600); padding: 10px 12px; background: #F2F7FC; direction: ltr; text-align: left;
         font-size: 14px; white-space: pre-wrap; border-radius: 6px; max-width: 80ch; color:#13283D; }
.ent { padding: 10px 12px; border:1px solid var(--color-border); border-radius: 8px; margin-bottom: 8px; background:#FBFDFC; }
.ent .amt { display:inline-block; background: var(--green-100); color: #0F5132; font-weight:700; padding: 2px 10px; border-radius: 6px; margin-inline-start: 6px; }
.kv { display:grid; grid-template-columns: 130px 1fr; gap: 6px 12px; font-size: 15px; }
.kv div:nth-child(odd){ color: var(--color-text-muted); }

/* ---------- result summary ---------- */
.summary { display:grid; grid-template-columns: repeat(4, minmax(0,1fr)); gap: 10px; margin: 6px 0 12px; }
.sum { background: linear-gradient(135deg, var(--navy-800), var(--blue-600)); color:#fff; border-radius: 10px; padding: 12px 14px; }
.sum .l { font-size: 12px; color: #C9D8E8; } .sum .v { font-size: 18px; font-weight: 700; }
.sum.teal { background: linear-gradient(135deg, var(--teal-600), #00A38F); }
.sum.green { background: linear-gradient(135deg, #0E6B35, var(--green-600)); }
@media (max-width: 900px){ .summary { grid-template-columns: repeat(2, minmax(0,1fr)); } }

/* ---------- stepper ---------- */
.stepper { display:flex; flex-wrap:wrap; gap:6px; margin: 4px 0 10px; }
.stepper span { font-size: 12px; background:#E8F4F2; color:#0B5E56; border:1px solid #BFE3DD; padding: 3px 10px; border-radius: 999px; }

/* ---------- badges ---------- */
.badge { display:inline-flex; align-items:center; gap:4px; padding:3px 10px; border-radius:999px; font-size:13px; font-weight:500; margin-inline-end:6px; }
.b-draft  { background:#E3EEF9; color:#0F3B66; }
.b-review { background:#FEF3C7; color:#92400E; }
.b-ok     { background:#DCF5E8; color:#0F5132; }
.b-bad    { background:#FEE2E2; color:#7F1D1D; }
.b-warn   { background:#FEF3C7; color:#92400E; }
.ltr { direction: ltr; unicode-bidi: isolate; display: inline-block; font-variant-numeric: tabular-nums; }

/* ---------- section titles / footer ---------- */
.sec { font-size: 18px; font-weight: 700; color: var(--navy-800); margin: 6px 0 10px; display:flex; align-items:center; gap:8px; }
.sec:before { content:""; width:4px; height:18px; background: var(--teal-600); border-radius: 2px; display:inline-block; }
.footer { margin-top: 28px; padding: 12px; border-top: 1px solid var(--color-border); color: var(--color-text-muted); font-size: 13px; text-align: center; }
[data-testid="stMetric"] { background: var(--color-surface); border:1px solid var(--color-border); border-radius: var(--radius); padding: 12px 14px;
                           box-shadow: var(--shadow); border-top: 3px solid var(--teal-600); }
[data-testid="stMetricValue"] { color: var(--navy-800); font-variant-numeric: tabular-nums; }
[data-testid="stExpander"] { background: var(--color-surface); border-radius: var(--radius); }
#MainMenu, [data-testid="stToolbar"] [data-testid="stToolbarActions"], .stDeployButton { display:none !important; }
@media (prefers-reduced-motion: reduce){ *{ animation:none !important; transition:none !important; } }
</style>
"""


CSS_LTR = """
<style>
[data-testid="stMainBlockContainer"], .main .block-container, [data-testid="stSidebar"] { direction: ltr !important; text-align: left !important; }
.stTabs [data-baseweb="tab-list"] { direction: ltr !important; }
.hero:after { inset: auto auto -80px -60px; }
.kv { grid-template-columns: 150px 1fr; }
</style>
"""


def badge(kind: str, text: str) -> str:
    icons = {"draft": "&#9998;", "review": "&#9888;", "ok": "&#10003;", "bad": "&#10007;", "warn": "&#9888;"}
    return f'<span class="badge b-{kind}" role="status">{icons.get(kind, "")} {text}</span>'


def ltr(x) -> str:
    return f'<span class="ltr">{x}</span>'


def card_title(n: str, title: str) -> str:
    return f'<h4><span class="step">{n}</span>{title}</h4>'
