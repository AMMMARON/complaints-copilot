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

(Run, batch and demo steps are added as the phases land.)
