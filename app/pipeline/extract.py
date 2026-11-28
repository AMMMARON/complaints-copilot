"""Deterministic extraction (regex + dictionaries) and keyword classifier.

The keyword classifier is the fallback when LM Studio is off, and a cross-check when it is on.
"""
from __future__ import annotations

import re

from app.carriers import carrier_by_code, find_airports_in_text, find_carrier_in_text
from app.pipeline.normalize import normalize_ar

FLIGHT_RX = re.compile(r"\b([A-Za-z]{2})\s?-?\s?(\d{2,4})\b")
DATE_RX = re.compile(r"\b(20\d{2})[-/](\d{1,2})[-/](\d{1,2})\b|\b(\d{1,2})[-/](\d{1,2})[-/](20\d{2})\b")

_WORD_NUM = {"ساعه": 1, "ساعة": 1, "ساعتين": 2, "ساعتان": 2, "نص ساعه": 0.5, "نصف ساعه": 0.5,
             "ثلاث": 3, "ثلاثة": 3, "ثلاثه": 3, "اربع": 4, "أربع": 4, "اربعه": 4, "خمس": 5, "خمسه": 5,
             "ست": 6, "سته": 6, "سبع": 7, "سبعه": 7, "ثمان": 8, "ثمانيه": 8, "تسع": 9, "تسعه": 9, "عشر": 10,
             "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
_HOURS_RX = re.compile(r"(\d+(?:\.\d+)?)\s*(?:ساعات|ساعه|ساعة|hours?|hrs?|h\b)", re.I)
_HOURS_WORD_RX = re.compile(r"(" + "|".join(sorted(map(re.escape, _WORD_NUM), key=len, reverse=True)) + r")\s*(?:ساعات|ساعه|hours?|hrs?)?", re.I)
_HALF = re.compile(r"(ونص|ونصف|and a half|\.5)")


def extract_flight_number(text: str) -> str | None:
    for m in FLIGHT_RX.finditer(text):
        code = m.group(1).upper()
        if carrier_by_code(code):
            return f"{code}{m.group(2)}"
    return None


def extract_date(text: str) -> str | None:
    m = DATE_RX.search(text)
    if not m:
        return None
    if m.group(1):
        y, mo, d = m.group(1), m.group(2), m.group(3)
    else:
        d, mo, y = m.group(4), m.group(5), m.group(6)
    return f"{y}-{int(mo):02d}-{int(d):02d}"


def extract_delay_hours(text: str) -> float | None:
    t = normalize_ar(text)
    if not re.search(r"تاخر|تأخر|delay|late|اخرت|أخرت|متأخر|متاخر", t + text, re.I):
        return None
    m = _HOURS_RX.search(t)
    if m:
        h = float(m.group(1))
    else:
        if "ساعتين" in t:
            h = 2.0
        else:
            m2 = re.search(r"(" + "|".join(sorted(map(re.escape, _WORD_NUM), key=len, reverse=True)) + r")\s*(?:ساعات|ساعه|hours?|hrs?)", t, re.I)
            if not m2:
                return None
            h = float(_WORD_NUM[m2.group(1).lower()])
    after = t[(m.end() if m else 0):][:12]
    if _HALF.search(after):
        h += 0.5
    return h


CARE_NOT_PROVIDED_RX = re.compile(
    r"(ما|لم|بدون|دون|no|without|didn.?t|did not|never)\s*(?:\S+\s){0,3}?(اكل|أكل|وجب|موي|ماء|فندق|food|meal|water|hotel|drinks?|refreshments?)"
    r"|ما عطونا|ما قدموا|لا اكل|لا أكل", re.I)


def care_not_provided(text: str) -> bool:
    return bool(CARE_NOT_PROVIDED_RX.search(text))


def extract_fields(text: str) -> dict:
    fn = extract_flight_number(text)
    carrier = find_carrier_in_text(text)
    if not carrier and fn:
        c = carrier_by_code(fn[:2])
        carrier = c["id"] if c else None
    aps = find_airports_in_text(text)
    return {
        "carrier": carrier,
        "flight_number": fn,
        "flight_date": extract_date(text),
        "origin": aps[0] if len(aps) >= 2 else None,
        "destination": aps[1] if len(aps) >= 2 else (aps[0] if aps else None),
        "delay_hours": extract_delay_hours(text),
        "care_not_provided": care_not_provided(text),
        "hotel_not_provided": bool(re.search(r"(ما|لم|بدون|دون|no|without|didn.?t)\s*(?:\S+\s){0,3}?(فندق|سكن|hotel|accommodation)", text, re.I)),
    }


# ---- keyword classifier (ordered: first match wins) -------------------------------------
KEYWORDS: list[tuple[str, str, list[str]]] = [
    ("out_of_scope", "out_of_scope", ["مواقف", "باركنج", "parking", "مطعم", "قهوه", "كوفي", "coffee", "restaurant", "تاشيره", "تأشيرة", "visa",
                                      "جمارك", "customs", "تاكسي", "اوبر", "uber", "taxi", "السوق الحره", "duty free", "واي فاي", "wifi"]),
    ("accessibility", "reduced_mobility_assistance", ["كرسي متحرك", "كرسي", "wheelchair", "اعاقه", "إعاقة", "ذوي الاعاقه", "disab", "كبير بالسن",
                                                      "كبيره بالسن", "كبار السن", "مسن", "elderly", "reduced mobility", "مساعده خاصه"]),
    ("baggage", "damaged", ["مكسور", "مكسوره", "انكسر", "انكسرت", "تالف", "تالفه", "تلف", "مشقوق", "ممزق", "damaged", "broken", "torn", "crushed"]),
    ("baggage", "lost", ["ضاعت", "ضايعه", "ضايعة", "مفقود", "مفقوده", "فقدت", "فقدان", "ضياع", "lost", "missing bag", "never arrived"]),
    ("baggage", "delayed", ["شنطتي ما وصلت", "شنطه ما وصلت", "الشنطه ما وصلت", "الشنط ما وصلت", "حقيبتي لم تصل", "الحقيبه لم تصل", "امتعتي لم تصل",
                            "شنطتي تاخرت", "تاخرت الشنط", "تأخر وصول الأمتعة", "تاخر وصول الامتعه", "baggage delayed", "bag delayed",
                            "bag didn", "luggage didn", "bag has not arrived", "luggage has not arrived", "delayed bag", "delayed luggage"]),
    ("flight", "denied_boarding", ["ما ركبوني", "منعوني", "رفضوا صعودي", "منع من الصعود", "منعت من الصعود", "رفض صعود", "denied boarding",
                                   "not allowed to board", "wouldn't let me board", "offloaded", "نزلوني من الرحله"]),
    ("flight", "downgrade", ["نزلوني للسياحي", "تخفيض درجتي", "تخفيض الدرجه", "خفضوا درجتي", "من الاعمال الي السياحي", "من رجال الاعمال", "downgrad"]),
    ("ticket", "overbooking_or_booking_error", ["الاسم غلط", "خطا في الاسم", "خطأ في الاسم", "اسمي غلط", "حجز مكرر", "انحجز مرتين", "خطا في الحجز",
                                                "خطأ في الحجز", "الحجز ما ظهر", "misspel", "wrong name", "double booked", "booking error", "duplicate booking"]),
    ("ticket", "change_fee", ["رسوم تغيير", "رسوم التغيير", "رسوم تعديل", "رسوم التعديل", "غرامه تغيير", "change fee", "rebooking fee", "modification fee"]),
    ("ticket", "refund", ["استرداد", "استرجاع", "ارجاع المبلغ", "رجعوا الفلوس", "يرجعون فلوسي", "ترجيع", "refund", "money back"]),
    ("ticket", "price_dispute", ["السعر", "سعر التذكره", "رسوم اضافيه", "رسوم إضافية", "خصموا", "انخصم", "مبلغ زايد", "overcharg", "hidden fee",
                                 "extra fee", "price", "charged twice"]),
    ("flight", "cancellation", ["الغيت", "ألغيت", "الغوا", "ألغوا", "انلغت", "الغاء", "إلغاء", "ملغيه", "cancel"]),
    ("flight", "schedule_change", ["انقدمت", "قدموا الرحله", "تقديم الرحله", "تغيير موعد", "غيروا موعد", "غيروا وقت", "تغير وقت", "rescheduled",
                                   "schedule change", "moved earlier", "brought forward", "changed the time"]),
    ("flight", "delay", ["تاخرت", "تأخرت", "تاخير", "تأخير", "متاخر", "متأخر", "تاخر", "تأخر", "delay", "late"]),
    ("passenger_service", "staff_conduct", ["الموظف", "الموظفه", "الموظفين", "المضيف", "المضيفه", "اسلوب", "أسلوب", "وقح", "تعامل", "staff", "rude",
                                            "crew", "attendant", "agent was"]),
    ("passenger_service", "catering", ["وجبه", "الوجبه", "الاكل", "الأكل", "اكل بارد", "meal", "food", "catering", "vegetarian", "drink"]),
    ("passenger_service", "seating", ["مقعد", "المقعد", "كرسيي", "seat", "legroom"]),
    ("passenger_service", "information_provision", ["ما بلغونا", "ما احد بلغنا", "لم يتم ابلاغ", "بدون اشعار", "ما في معلومات", "no information",
                                                    "not informed", "no announcement", "nobody told"]),
]

# baggage-delay must not be confused with flight delay: a bag word near a "not arrived" word
_BAG = re.compile(r"شنط|حقيب|امتع|أمتع|عفش|bag|luggage|suitcase", re.I)
_NOT_ARRIVED = re.compile(r"ما وصل|لم تصل|ما جات|ما جت|للحين|not arrived|hasn.?t arrived|didn.?t arrive|didn.?t come|still waiting", re.I)


def keyword_classify(text: str) -> tuple[str, str, float]:
    t = normalize_ar(text).lower()
    raw = text.lower()
    hits = []
    for cat, sub, words in KEYWORDS:
        for w in words:
            wn = normalize_ar(w).lower()
            if wn in t or w.lower() in raw:
                hits.append((cat, sub))
                break
    if _BAG.search(raw) and not any(c == "baggage" for c, _ in hits) and _NOT_ARRIVED.search(raw):
        hits.insert(0, ("baggage", "delayed"))
    if _BAG.search(raw) and hits and hits[0] == ("flight", "delay") and _NOT_ARRIVED.search(raw):
        hits.insert(0, ("baggage", "delayed"))
    if not hits:
        return "passenger_service", "information_provision", 0.3
    cat, sub = hits[0]
    conf = 0.85 if len({h[0] for h in hits}) == 1 else 0.7
    return cat, sub, conf
