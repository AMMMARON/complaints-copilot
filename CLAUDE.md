# Passenger Complaints Copilot — conventions

Interview demo prototype. Reliability in a live demo beats features.

## Hard rules
- Everything local. LLM only via LM Studio's OpenAI-compatible server (`LLM_BASE_URL`). No cloud APIs.
- The LLM never produces article numbers, amounts or facts on its own:
  - article citations must be a subset of the retrieved set (`app/pipeline/citations.py` validates);
  - entitlements and amounts come only from `config/entitlements.yaml` via `app/rules/engine.py`.
- Every LLM call: temperature 0, JSON validated with Pydantic, one retry on invalid JSON, then `needs_review`. Never raise into the UI (`app/llm/client.py::call_json`).
- PII is masked (`app/pipeline/masking.py`) before any text reaches the LLM.
- Every pipeline step and every officer decision is written to the `audit_log` table.
- Synthetic data only. Fictional carriers only. No GACA logo or branding. Footer disclaimer on every page.
- Rule conditions are parsed by a tiny safe evaluator (`app/rules/condition.py`), never `eval`.
- Ask the user before adding heavy dependencies or anything needing GPU driver changes.

## Layout
- `config/` taxonomy, entitlements (rules table), settings
- `app/` Streamlit UI (`main.py`) + packages `pipeline/ retrieval/ rules/ llm/ db/ ui/`
- `scripts/` ingestion, data generation, batch, evaluation, LM Studio check
- `tests/` pytest; run `.venv\Scripts\python -m pytest -q`

## UI
Follow `DESIGN.md` (derived from the UI/UX Pro Max rules). Arabic RTL first. Colors only via CSS tokens in `app/ui/theme.py`.

## Workflow
Phases are approved one by one by the user. After each phase: tests green, commit, 3-line status.
