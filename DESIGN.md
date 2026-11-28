# Design spec

Derived from the UI/UX Pro Max rule set (nextlevelbuilder/ui-ux-pro-max-skill), applied in its priority order to an Arabic-first, data-dense officer tool. Neutral official look, no GACA branding.

## 1. Accessibility (critical)
- Text contrast >= 4.5:1 (large text >= 3:1). All token pairs below meet this on their surfaces.
- Status is never color only: every status badge = icon + text (مسودة / بحاجة لمراجعة / معتمد / مرفوض / قاعدة غير متحقق منها).
- Visible focus ring (2px, primary color, 2px offset) on buttons, inputs, tabs.
- Icons: Streamlit Material icons (`:material/...:`), never emoji. Decorative icons sit next to visible text.
- Sequential headings: one page title, then section headings.

## 2. Interaction
- One primary action per screen: "تحليل الشكوى" (analyze) then "اعتماد" (approve). "رفض" (reject) is secondary and asks for confirmation.
- Buttons are disabled while work is running. Pipeline progress is shown step by step (st.status), never a silent spinner.
- Targets >= 44px high, >= 8px apart.

## 3. Performance
- Cache heavy resources (`st.cache_resource` for embeddings / index, `st.cache_data` for queries).
- Batch results cached in SQLite by input hash. Demo mode loads precomputed results instantly.

## 4. Style
- Flat, minimal, official. One elevation level for cards (1px border + very soft shadow). Radius 8px everywhere.

## 5. Layout
- Spacing scale (dense dashboard): 4, 8, 12, 16, 24, 32 px.
- Max content width ~1280px. No horizontal page scroll; wide tables scroll inside their container.
- Reading width for Arabic prose (quotes, draft reply): ~70ch.

## 6. Typography and color
- Font: IBM Plex Sans Arabic, bundled in `app/ui/fonts/` (OFL). Fallback: Segoe UI, Tahoma.
- Base 16px, line-height 1.6 (Arabic), scale 12/14/16/18/24/32, weights 400 / 500 / 700.
- Tabular figures for numbers; flight numbers, dates and amounts wrapped LTR-isolated inside RTL text.
- Tokens (light):
  - `--color-primary` #2B3A67, `--color-on-primary` #FFFFFF
  - `--color-bg` #F7F8FA, `--color-surface` #FFFFFF, `--color-border` #E2E8F0
  - `--color-text` #0F172A, `--color-text-muted` #475569
  - `--color-success` #15803D, `--color-warning` #B45309, `--color-danger` #B91C1C, `--color-info` #1D4ED8
  - tinted backgrounds for badges at ~10% of each semantic color

## 7. Animation
- Minimal. No decorative motion. Respect `prefers-reduced-motion`.

## 8. Forms and feedback
- Visible labels and helper text; never placeholder-only.
- Errors next to the field, with cause and fix ("LM Studio is not running — start the server, then press Retry").
- Input is kept on error. Success confirmed briefly (toast) and logged.

## 9. Navigation
- Six top tabs, each icon + label, current tab highlighted. Same order everywhere.
- Deep link to a complaint: `?complaint=<id>`.

## 10. Charts (Plotly)
- Bars for comparisons, lines for trends; no pie with > 5 slices.
- Visible legend, hover tooltips with exact values, subtle gridlines (#E2E8F0).
- Under each chart: a one-sentence text summary of the key insight and an expandable data table.
- Colorblind-safe palette; red/green never the only difference.
- RTL: category labels on the right for horizontal bars; time axes stay chronological left-to-right (checked per chart).

## Footer (every page)
"نموذج أولي مستقل. غير تابع للهيئة العامة للطيران المدني. بيانات صناعية." / "Independent prototype. Not affiliated with GACA. Synthetic data."
