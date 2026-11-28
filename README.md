# Passenger Complaints Copilot

Local decision-support prototype for handling passenger complaints under the Saudi Passenger Rights Protection Regulations. An officer approves every output.

> Independent prototype. Not affiliated with GACA. Synthetic data.

## Setup (Windows PowerShell)

```powershell
py -m pip install --user uv
$uv = "$env:APPDATA\Python\Python314\Scripts\uv.exe"   # adjust if your Python version differs
& $uv python install 3.11
& $uv venv --python 3.11 .venv
$env:VIRTUAL_ENV = "$PWD\.venv"; $env:UV_HTTP_TIMEOUT = "300"
& $uv pip install -r requirements.txt --index-strategy unsafe-best-match
Copy-Item .env.example .env
```

## LM Studio
1. Download a model (recommended in `reports/model_comparison.json`).
2. Developer tab, then Start Server on port 1234, with the model loaded.
3. Check the connection:

```powershell
.venv\Scripts\python scripts\check_lmstudio.py
```

## Tests

```powershell
.venv\Scripts\python -m pytest -q
```

## Data, batch, evaluation

```powershell
.venv\Scripts\python scripts\generate_complaints.py
.venv\Scripts\python scripts\reset_db.py
```

## Run the app

```powershell
.venv\Scripts\streamlit run app\main.py
```

Works with LM Studio off: classification falls back to deterministic keyword rules. Amounts and articles never come from the LLM.

## Demo (5 minutes)
1. Problem: thousands of complaints a month, and a monthly index built by hand.
2. Tab "شكوى جديدة": the dialect complaint is prefilled. Press "تحليل الشكوى", then walk through masking, extraction, category, the quoted Article 10/17, entitlement 150 SDR ≈ 765 SAR with rule id, and the draft reply. Press "اعتماد" (approve).
3. Tab "المؤشر الشهري": November index, per 100k passengers, change vs October, DOCX export.
4. Tab "التنبيهات": Oasis Air baggage +260% in the last 14 days.
5. Tab "التقييم": gold-set numbers, and what it gets wrong (one MSA denied-boarding complaint misclassified). Synthetic, template data means the numbers are optimistic.
6. Close: fully local, a human approves everything, every step is in "السجل", next step is a pilot on real anonymized complaints.

## Known limits (prototype)
- Article quotes are from the official English text. The Arabic PDF (the governing text) was not downloadable from the given link; drop it into `data/regulations/prpr_ar.pdf` and rerun `scripts/ingest_regulations.py`.
- All entitlement rules are `verified_by_human: false` until checked against the Arabic PDF.
- Retrieval is BM25 only. The embedding index (`app/retrieval/index.py`) is written but not built.
