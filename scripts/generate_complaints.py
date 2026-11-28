"""Generate 250 SYNTHETIC complaints over two months with ground-truth labels.

Planted trend: Oasis Air (طيران الواحة) baggage complaints jump in the last two weeks.
Outputs: data/complaints.jsonl (200), data/gold.jsonl (50 held out), data/passenger_volumes.csv
"""
from __future__ import annotations

import csv
import json
import random
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

random.seed(42)
START, END = date(2025, 10, 1), date(2025, 11, 30)
SPIKE_FROM = END - timedelta(days=13)

CARRIERS = {
    "oasis": ("WQ", ["طيران الواحة", "طيران الواحه", "الواحة"], "Oasis Air"),
    "desert": ("NQ", ["ناقل الصحراء", "ناقل الصحرا"], "Desert Carrier"),
    "skyfalcon": ("SF", ["سكاي فالكون", "طيران الصقر"], "Sky Falcon Air"),
    "najm": ("NJ", ["طيران النجم", "النجم"], "Najm Airways"),
    "coastal": ("CW", ["الأجنحة الساحلية", "الاجنحة الساحلية"], "Coastal Wings"),
}
CITIES = [("جدة", "Jeddah"), ("الرياض", "Riyadh"), ("الدمام", "Dammam"), ("أبها", "Abha"), ("المدينة", "Madinah"),
          ("تبوك", "Tabuk"), ("جازان", "Jazan"), ("الطائف", "Taif")]

# templates: {c}=carrier (ar), {ce}=carrier (en), {f}=flight, {o}/{d}=cities, {h}=hours
T = {
    ("flight", "delay"): {
        "dialect": ["رحلتي {f} من {o} ل{d} تأخرت {h} ساعات وما عطونا لا اكل ولا موية",
                    "تأخرت رحلة {c} {h} ساعات وقعدنا بالمطار ومحد عطانا خبر",
                    "يا جماعة الرحلة {f} تاخرت {h} ساعات ومافي اي تعويض، ابي حقي",
                    "{c} رحلة {o} {d} تأخرت {h} ساعات والموظفين ما يردون"],
        "msa": ["تأخرت الرحلة رقم {f} من {o} إلى {d} لمدة {h} ساعات دون تقديم أي وجبات، وأطالب بالتعويض.",
                "أفيدكم بأن رحلتي على {c} تأخرت {h} ساعات عن موعدها المحدد."],
        "en": ["My flight {f} from {oe} to {de} was delayed {h} hours and we got no food or water.",
               "{ce} flight {f} delayed {h} hrs, no hotel offered. I want compensation."],
    },
    ("flight", "cancellation"): {
        "dialect": ["الغوا رحلتي {f} قبل الاقلاع بساعتين وما عطوني بديل", "رحلة {c} انلغت وانا بالمطار ومحد عوضني",
                    "ليش يلغون الرحلة {f} بدون اي سبب؟ ابي فلوسي"],
        "msa": ["تم إلغاء الرحلة رقم {f} من {o} إلى {d} دون إشعار مسبق، وأطالب بالتعويض المقرر نظاماً."],
        "en": ["{ce} cancelled flight {f} the night before, no alternative was offered."],
    },
    ("flight", "denied_boarding"): {
        "dialect": ["حجزت على {c} ولما وصلت البوابة قالوا الرحلة ممتلئة وما ركبوني", "منعوني من الصعود للرحلة {f} مع ان حجزي مأكد"],
        "msa": ["تم منعي من الصعود إلى الطائرة على الرحلة {f} رغم تأكيد الحجز بحجة امتلاء الرحلة."],
        "en": ["I was denied boarding on {f} because the flight was overbooked."],
    },
    ("flight", "downgrade"): {
        "dialect": ["دافع درجة اعمال على {c} ونزلوني للسياحي بدون ما يرجعون الفرق"],
        "msa": ["تم تخفيض درجتي من درجة الأعمال إلى الدرجة السياحية على الرحلة {f}."],
        "en": ["I was downgraded from business to economy on {ce} flight {f}."],
    },
    ("flight", "schedule_change"): {
        "dialect": ["وصلتني رسالة ان رحلتي {f} انقدمت ثلاث ساعات بدون ما يسألوني", "غيروا موعد رحلتي على {c} وانا عندي ارتباط"],
        "msa": ["تم تغيير موعد الرحلة {f} وتقديمها دون موافقتي."],
        "en": ["{ce} rescheduled my flight {f} and moved it earlier by 4 hours."],
    },
    ("baggage", "lost"): {
        "dialect": ["شنطتي ضاعت من رحلة {c} {f} وقدمت بلاغ ومحد رد", "الشنطة مفقودة من اسبوعين، رحلة {f} من {o}"],
        "msa": ["فُقدت حقيبتي على الرحلة {f} القادمة من {o} ولم يتم العثور عليها حتى الآن."],
        "en": ["My bag is lost since my {ce} flight {f} from {oe}, nobody answers."],
    },
    ("baggage", "delayed"): {
        "dialect": ["وصلت {d} على {c} وشنطتي ما وصلت للحين", "الشنط ما وصلت مع رحلة {f} وصار لنا يومين ننتظر"],
        "msa": ["لم تصل أمتعتي مع الرحلة {f} إلى {d} وما زلت أنتظرها منذ ثلاثة أيام."],
        "en": ["My luggage didn't arrive with flight {f} to {de}, still waiting after 2 days."],
    },
    ("baggage", "damaged"): {
        "dialect": ["استلمت شنطتي من رحلة {c} مكسورة والعجلات طايرة", "الشنطة وصلت مشقوقة وأغراضي متبهدلة، رحلة {f}"],
        "msa": ["استلمت حقيبتي تالفة بعد الرحلة {f}، وأطالب بالتعويض."],
        "en": ["My suitcase arrived broken after {ce} flight {f}."],
    },
    ("ticket", "refund"): {
        "dialect": ["طلبت استرجاع فلوس التذكرة من {c} من شهر وللحين ما رجعوها", "ابي استرداد مبلغ التذكرة {f} وكل مرة يقولون انتظر"],
        "msa": ["تقدمت بطلب استرداد قيمة التذكرة لدى {c} منذ أكثر من شهر ولم يتم الاسترداد."],
        "en": ["I requested a refund from {ce} 5 weeks ago and still haven't received it."],
    },
    ("ticket", "change_fee"): {
        "dialect": ["غيرت موعد رحلتي يوم واحد وخصموا علي رسوم تغيير كبيرة", "{c} حاطين رسوم تعديل غالية مرة"],
        "msa": ["فُرضت علي رسوم تغيير مرتفعة لم يتم الإفصاح عنها عند الحجز."],
        "en": ["{ce} charged me a huge change fee to move my flight by one day."],
    },
    ("ticket", "overbooking_or_booking_error"): {
        "dialect": ["اسمي غلط في التذكرة ويبون مني ادفع عشان يعدلونه", "انحجز لي مرتين على {c} وانخصم المبلغ مرتين"],
        "msa": ["يوجد خطأ في الاسم في الحجز على الرحلة {f}، ويطلب الناقل رسوماً لتصحيحه."],
        "en": ["My name is misspelled on my {ce} booking and they want me to pay to fix it."],
    },
    ("ticket", "price_dispute"): {
        "dialect": ["السعر اللي بالموقع غير اللي انخصم من بطاقتي، {c}", "انخصم مبلغ زايد على التذكرة بدون ما يوضحون"],
        "msa": ["تم احتساب رسوم إضافية على سعر التذكرة لم تكن معلنة في الإعلان."],
        "en": ["I was overcharged by {ce}, the price shown was lower than what I paid."],
    },
    ("passenger_service", "staff_conduct"): {
        "dialect": ["الموظف في كاونتر {c} كان اسلوبه سيء ويرفع صوته", "المضيف تعامل معنا بقلة احترام في رحلة {f}"],
        "msa": ["تعامل موظف الناقل معي بأسلوب غير لائق عند كاونتر الشحن."],
        "en": ["The {ce} staff at the counter were extremely rude to my family."],
    },
    ("passenger_service", "catering"): {
        "dialect": ["الوجبة في رحلة {f} كانت باردة وما فيها شي", "طلبت وجبة نباتية مسبقاً وما جابوها"],
        "msa": ["كانت الوجبة المقدمة على متن الرحلة {f} رديئة وباردة."],
        "en": ["The meal on {ce} flight {f} was cold and they had no vegetarian option."],
    },
    ("passenger_service", "seating"): {
        "dialect": ["دفعت رسوم اختيار مقعد وعطوني مقعد ثاني بالخلف", "المقعد كان خربان وما يرجع ورا، رحلة {f}"],
        "msa": ["لم أحصل على المقعد الذي دفعت رسوم اختياره على الرحلة {f}."],
        "en": ["I paid for seat selection on {ce} but was given a different seat."],
    },
    ("passenger_service", "information_provision"): {
        "dialect": ["ما احد بلغنا بأي شي عن البوابة ولا الموعد، {c}", "ما في معلومات ولا اعلانات واحنا ننتظر"],
        "msa": ["لم يتم إبلاغ المسافرين بأي معلومات عن حالة الرحلة {f}."],
        "en": ["Nobody told us anything about the gate change, no announcement at all."],
    },
    ("accessibility", "reduced_mobility_assistance"): {
        "dialect": ["طلبت كرسي متحرك لابوي على {c} وما حضر احد", "امي كبيرة بالسن وطلبنا مساعدة وانتظرنا ساعة"],
        "msa": ["لم تُقدَّم خدمة الكرسي المتحرك المطلوبة مسبقاً على الرحلة {f}."],
        "en": ["I requested wheelchair assistance on {ce} flight {f} but nobody came."],
    },
    ("out_of_scope", "out_of_scope"): {
        "dialect": ["مواقف السيارات بالمطار غالية مرة", "القهوة في صالة المغادرة غالية والموظف ما رد"],
        "msa": ["أشتكي من ارتفاع أسعار المطاعم في صالة المطار."],
        "en": ["The airport parking is way too expensive."],
    },
}

DIST = [("flight", 0.40), ("baggage", 0.25), ("ticket", 0.20), ("passenger_service", 0.10), ("accessibility", 0.03), ("out_of_scope", 0.02)]
SUBS = {c: [k[1] for k in T if k[0] == c] for c, _ in DIST}
SUB_W = {"flight": [0.5, 0.2, 0.12, 0.08, 0.1], "baggage": [0.3, 0.45, 0.25]}

PII_SUFFIX = ["، جوالي 0551234567", "، رقم هويتي 1087654321", "، ايميلي test.user@example.com", " رقم الحجز: K7QX2P",
              " my number +966 55 987 6543", ", iqama 2456789012"]
TYPOS = [("الرحلة", "الرحله"), ("تأخرت", "تاخرت"), ("delayed", "delaid"), ("الشنطة", "الشنطه")]


def pick(seq, w=None):
    return random.choices(seq, weights=w)[0]


def make(i: int, day: date, cat: str, sub: str, carrier: str) -> dict:
    lang = pick(["dialect", "msa", "en"], [0.5, 0.3, 0.2])
    code, names, en_name = CARRIERS[carrier]
    o, d = random.sample(CITIES, 2)
    fn_known = random.random() > 0.25
    fnum = f"{code} {random.randint(100, 999)}" if fn_known else "اللي الساعة 5"
    h = random.choice([2, 3, 4, 5, 7, 8, 9]) if sub == "delay" else 0
    tpl = random.choice(T[(cat, sub)][lang])
    text = tpl.format(c=random.choice(names), ce=en_name, f=fnum, o=o[0], d=d[0], oe=o[1], de=d[1], h=h)
    if "{c}" not in tpl and "{ce}" not in tpl and random.random() < 0.6 and cat != "out_of_scope":
        text += f" ({random.choice(names) if lang != 'en' else en_name})"
    pii = None
    if random.random() < 0.08:
        pii = random.choice(PII_SUFFIX)
        text += pii
    if random.random() < 0.15:
        a, b = random.choice(TYPOS)
        text = text.replace(a, b)
    if random.random() < 0.05:
        text = text + " " + " ".join(["والله تعبنا من هالمعاملة وكل مرة نتصل ما احد يرد علينا."] * 3)
    received = datetime.combine(day, datetime.min.time()) + timedelta(hours=random.randint(6, 23), minutes=random.randint(0, 59))
    days_to_resolve = random.choice([3, 5, 7, 9, 12, 14, 18, 22, 30])
    resolved = received + timedelta(days=days_to_resolve)
    has_carrier = cat != "out_of_scope" and ("{c}" in tpl or "{ce}" in tpl or "(" in text)
    return {
        "id": f"C{i:04d}", "received_at": received.isoformat(timespec="minutes"),
        "resolved_at": resolved.isoformat(timespec="minutes") if resolved.date() <= END + timedelta(days=5) else None,
        "language": lang, "text": text,
        "truth": {"category": cat, "subcategory": sub, "carrier": carrier if has_carrier else None,
                  "flight_number": fnum.replace(" ", "") if fn_known and "{f}" in tpl else None,
                  "delay_hours": h or None, "pii": [pii] if pii else []},
    }


def main() -> None:
    rows = []
    i = 1
    days = (END - START).days + 1
    for _ in range(232):
        day = START + timedelta(days=random.randrange(days))
        cat = pick([c for c, _ in DIST], [w for _, w in DIST])
        sub = pick(SUBS[cat], SUB_W.get(cat))
        carrier = pick(list(CARRIERS), [0.3, 0.25, 0.2, 0.15, 0.1])
        if cat == "baggage" and carrier == "oasis" and day >= SPIKE_FROM:
            carrier = pick(["desert", "skyfalcon", "najm"])  # keep spike only from planted rows below
        rows.append(make(i, day, cat, sub, carrier)); i += 1
    # planted trend: Oasis Air baggage spike in the last two weeks
    for _ in range(18):
        day = SPIKE_FROM + timedelta(days=random.randrange(14))
        rows.append(make(i, day, "baggage", pick(["lost", "delayed", "damaged"], [0.3, 0.5, 0.2]), "oasis")); i += 1
    # a few exact duplicates
    for r in random.sample(rows, 3):
        dup = dict(r, id=f"C{i:04d}"); rows.append(dup); i += 1
    rows = rows[:250]
    random.shuffle(rows)
    gold_ids = set(r["id"] for r in random.sample(rows, 50))
    (ROOT / "data").mkdir(exist_ok=True)
    with open(ROOT / "data/complaints.jsonl", "w", encoding="utf-8") as f, open(ROOT / "data/gold.jsonl", "w", encoding="utf-8") as g:
        for r in sorted(rows, key=lambda r: r["received_at"]):
            r["is_gold"] = r["id"] in gold_ids
            (g if r["is_gold"] else f).write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(ROOT / "data/passenger_volumes.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["carrier", "month", "passengers", "note"])
        base = {"oasis": 1_450_000, "desert": 1_200_000, "skyfalcon": 900_000, "najm": 650_000, "coastal": 420_000}
        for c, b in base.items():
            for m, k in (("2025-10", 1.0), ("2025-11", 1.04)):
                w.writerow([c, m, int(b * k), "SYNTHETIC"])
    print(f"{len(rows)} complaints ({len(gold_ids)} gold)")


if __name__ == "__main__":
    main()
