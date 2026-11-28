"""Arabic text normalization.

light_normalize(): display-safe. Digits to ASCII, tatweel and diacritics removed, whitespace collapsed.
                   This is what the officer sees and what the LLM receives (after masking).
normalize_ar():    aggressive, for matching only (alef variants, taa marbuta, alef maqsura).
"""
from __future__ import annotations

import re

_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")
_TATWEEL = "ـ"
_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭ]")
_ALEF = re.compile(r"[إأآٱ]")
_WS = re.compile(r"[ \t ‏‎]+")


def to_ascii_digits(text: str) -> str:
    return text.translate(_AR_DIGITS).replace("٫", ".").replace("٬", ",")


def light_normalize(text: str) -> str:
    if not text:
        return ""
    t = to_ascii_digits(text)
    t = t.replace(_TATWEEL, "")
    t = _DIACRITICS.sub("", t)
    t = _WS.sub(" ", t)
    t = re.sub(r"\n{3,}", "\n\n", t)
    return t.strip()


def normalize_ar(text: str) -> str:
    if not text:
        return ""
    t = light_normalize(text)
    t = _ALEF.sub("ا", t)
    t = t.replace("ى", "ي").replace("ة", "ه")
    return t
