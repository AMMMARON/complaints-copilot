"""Regex PII masking. Runs before any text reaches the LLM or the database's model inputs."""
from __future__ import annotations

import re

PATTERNS = [
    ("EMAIL", re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")),
    # Saudi national ID (1xxxxxxxxx) / iqama (2xxxxxxxxx): 10 digits
    ("ID", re.compile(r"(?<!\d)[12]\d{9}(?!\d)")),
    # Saudi mobile: 05xxxxxxxx, +9665xxxxxxxx, 009665xxxxxxxx (spaces/dashes allowed)
    ("PHONE", re.compile(r"(?:(?:\+|00)966[\s-]?|0)5(?:[\s-]?\d){8}(?!\d)")),
    # IBAN
    ("IBAN", re.compile(r"\bSA\d{2}(?:\s?[A-Z0-9]){20}\b", re.I)),
    # Booking reference (PNR) after a keyword: 6 alphanumerics
    ("PNR", re.compile(r"(?i)(?:(?<=pnr)|(?<=booking ref)|(?<=booking reference)|(?<=رقم الحجز)|(?<=الحجز)|(?<=المرجع))[\s:#-]*([A-Z0-9]{6})\b")),
]


def mask(text: str) -> tuple[str, list[dict]]:
    found: list[dict] = []
    out = text
    for label, rx in PATTERNS:
        def _sub(m: re.Match) -> str:
            val = m.group(1) if m.groups() else m.group(0)
            found.append({"type": label, "value_len": len(val)})
            return m.group(0).replace(val, f"[{label}]")
        out = rx.sub(_sub, out)
    return out, found
