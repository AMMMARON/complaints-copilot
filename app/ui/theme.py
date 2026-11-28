"""RTL theme. Colors are tokens only (see DESIGN.md)."""

CSS = """
<style>
:root{
  --color-primary:#2B3A67; --color-on-primary:#FFFFFF; --color-bg:#F7F8FA; --color-surface:#FFFFFF;
  --color-border:#E2E8F0; --color-text:#0F172A; --color-text-muted:#475569;
  --color-success:#15803D; --color-warning:#B45309; --color-danger:#B91C1C; --color-info:#1D4ED8;
  --space-1:4px; --space-2:8px; --space-3:12px; --space-4:16px; --space-5:24px; --space-6:32px; --radius:8px;
}
html, body, [class*="css"], .stApp, .stMarkdown, .stTextArea textarea, .stButton button, .stTabs, .stDataFrame,
input, textarea, select, label { font-family: "IBM Plex Sans Arabic","Segoe UI","Tahoma",sans-serif; }
.stApp { background: var(--color-bg); color: var(--color-text); }
.main .block-container, [data-testid="stMainBlockContainer"] { direction: rtl; text-align: right; max-width: 1280px; padding-top: var(--space-5); }
[data-testid="stSidebar"] { direction: rtl; text-align: right; }
.stTextArea textarea { direction: rtl; text-align: right; font-size: 16px; line-height: 1.6; }
.stTabs [data-baseweb="tab-list"] { direction: rtl; gap: var(--space-2); }
.stTabs [data-baseweb="tab"] { min-height: 44px; font-size: 15px; }
.stTabs [aria-selected="true"] { color: var(--color-primary) !important; font-weight: 700; }
p, li { font-size: 16px; line-height: 1.6; }
.ltr { direction: ltr; unicode-bidi: isolate; display: inline-block; font-variant-numeric: tabular-nums; }
.card { background: var(--color-surface); border: 1px solid var(--color-border); border-radius: var(--radius);
        padding: var(--space-4); margin-bottom: var(--space-3); box-shadow: 0 1px 2px rgba(15,23,42,.04); }
.card h4 { margin: 0 0 var(--space-2) 0; font-size: 16px; font-weight: 700; color: var(--color-primary); }
.muted { color: var(--color-text-muted); font-size: 14px; }
.quote { border-right: 3px solid var(--color-primary); padding: var(--space-2) var(--space-3); background: #F1F5F9;
         direction: ltr; text-align: left; font-size: 14px; white-space: pre-wrap; border-radius: 4px; max-width: 75ch; }
.badge { display:inline-flex; align-items:center; gap:4px; padding:2px 10px; border-radius:999px; font-size:13px; font-weight:500; margin-inline-end:6px; }
.b-draft  { background:#E0E7FF; color:#1E3A8A; }
.b-review { background:#FEF3C7; color:#92400E; }
.b-ok     { background:#DCFCE7; color:#14532D; }
.b-bad    { background:#FEE2E2; color:#7F1D1D; }
.b-warn   { background:#FEF3C7; color:#92400E; }
.kv { display:grid; grid-template-columns: 140px 1fr; gap: 4px 12px; font-size: 15px; }
.kv div:nth-child(odd){ color: var(--color-text-muted); }
.footer { margin-top: var(--space-6); padding-top: var(--space-3); border-top: 1px solid var(--color-border);
          color: var(--color-text-muted); font-size: 13px; text-align: center; }
button:focus-visible, textarea:focus-visible, [role="tab"]:focus-visible { outline: 2px solid var(--color-primary) !important; outline-offset: 2px; }
[data-testid="stMetricValue"] { font-variant-numeric: tabular-nums; }
@media (prefers-reduced-motion: reduce){ *{ animation:none !important; transition:none !important; } }
</style>
"""


def badge(kind: str, text: str) -> str:
    icons = {"draft": "&#9998;", "review": "&#9888;", "ok": "&#10003;", "bad": "&#10007;", "warn": "&#9888;"}
    return f'<span class="badge b-{kind}" role="status">{icons.get(kind, "")} {text}</span>'


def ltr(x) -> str:
    return f'<span class="ltr">{x}</span>'
