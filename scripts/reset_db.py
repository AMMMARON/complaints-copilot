"""Delete the SQLite DB, reload the 250 synthetic complaints and re-run the batch + evaluation."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
db = ROOT / "data" / "copilot.db"
if db.exists():
    db.unlink()
for s in ("run_batch.py", "evaluate.py"):
    subprocess.run([sys.executable, str(ROOT / "scripts" / s)], check=True)
print("Database reset.")
