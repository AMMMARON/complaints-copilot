"""SQLite: complaints, results (cached by input hash), audit log."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone

from app.config import path

SCHEMA = """
CREATE TABLE IF NOT EXISTS complaints (
  id TEXT PRIMARY KEY, received_at TEXT, text TEXT, language TEXT, carrier_truth TEXT,
  resolved_at TEXT, is_gold INTEGER DEFAULT 0, truth_json TEXT
);
CREATE TABLE IF NOT EXISTS results (
  input_hash TEXT PRIMARY KEY, complaint_id TEXT, created_at TEXT, result_json TEXT,
  category TEXT, subcategory TEXT, carrier TEXT, needs_review INTEGER, status TEXT DEFAULT 'draft',
  final_reply TEXT, decided_at TEXT
);
CREATE INDEX IF NOT EXISTS ix_results_cid ON results(complaint_id);
CREATE TABLE IF NOT EXISTS audit_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, complaint_id TEXT, step TEXT, model TEXT,
  input_hash TEXT, output TEXT, latency_ms INTEGER
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def conn() -> sqlite3.Connection:
    p = path("db")
    p.parent.mkdir(parents=True, exist_ok=True)
    c = sqlite3.connect(p, check_same_thread=False, timeout=10)
    c.row_factory = sqlite3.Row
    c.executescript(SCHEMA)
    return c


def audit(complaint_id: str, step: str, output, model: str = "", input_hash: str = "", latency_ms: int = 0) -> None:
    with conn() as c:
        c.execute("INSERT INTO audit_log(ts, complaint_id, step, model, input_hash, output, latency_ms) VALUES (?,?,?,?,?,?,?)",
                  (now(), complaint_id, step, model, input_hash,
                   output if isinstance(output, str) else json.dumps(output, ensure_ascii=False, default=str), latency_ms))


def cached_result(input_hash: str) -> dict | None:
    with conn() as c:
        r = c.execute("SELECT result_json FROM results WHERE input_hash=?", (input_hash,)).fetchone()
    return json.loads(r["result_json"]) if r else None


def save_result(res: dict) -> None:
    with conn() as c:
        c.execute("""INSERT OR REPLACE INTO results(input_hash, complaint_id, created_at, result_json, category, subcategory,
                     carrier, needs_review, status) VALUES (?,?,?,?,?,?,?,?,COALESCE((SELECT status FROM results WHERE input_hash=?),'draft'))""",
                  (res["input_hash"], res["complaint_id"], now(), json.dumps(res, ensure_ascii=False, default=str),
                   res["category"], res["subcategory"], res["fields"].get("carrier"), int(res["needs_review"]), res["input_hash"]))


def decide(input_hash: str, complaint_id: str, status: str, reply: str) -> None:
    with conn() as c:
        c.execute("UPDATE results SET status=?, final_reply=?, decided_at=? WHERE input_hash=?", (status, reply, now(), input_hash))
    audit(complaint_id, f"officer_{status}", {"reply": reply}, input_hash=input_hash)


def upsert_complaints(rows: list[dict]) -> None:
    with conn() as c:
        c.executemany("""INSERT OR REPLACE INTO complaints(id, received_at, text, language, carrier_truth, resolved_at, is_gold, truth_json)
                         VALUES (:id,:received_at,:text,:language,:carrier,:resolved_at,:is_gold,:truth_json)""", rows)


def query(sql: str, params: tuple = ()) -> list[dict]:
    with conn() as c:
        return [dict(r) for r in c.execute(sql, params).fetchall()]
