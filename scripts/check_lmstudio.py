"""Print the LM Studio server status, loaded model(s) and a test completion.

Usage:  .venv\\Scripts\\python scripts\\check_lmstudio.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

from app.config import settings  # noqa: E402
from app.llm.client import active_model, complete_text, server_status  # noqa: E402


def main() -> int:
    url = settings()["llm"]["base_url"]
    st = server_status()
    print(f"Server: {url}")
    if not st["ok"]:
        print(f"  NOT REACHABLE -> {st['error']}")
        print("  Fix: open LM Studio > Developer tab > Start Server (port 1234), and load a model.")
        return 1
    print(f"  Models listed: {st['models'] or '(none)'}")
    model = active_model()
    if not model:
        print("  No chat model loaded. Load one in LM Studio.")
        return 1
    print(f"  Using model: {model}")
    out, meta = complete_text("أجب بكلمة واحدة: ما عاصمة المملكة العربية السعودية؟", max_tokens=20, model=model)
    if meta.error:
        print(f"  Test completion FAILED: {meta.error}")
        return 1
    print(f"  Test completion ({meta.latency_ms} ms): {out.strip()!r}")
    if meta.extra.get("usage"):
        print(f"  Usage: {meta.extra['usage']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
