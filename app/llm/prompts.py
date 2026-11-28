"""Prompts. The fixed system part comes first so LM Studio can reuse its KV cache."""
from __future__ import annotations

import json

CLASSIFY_SYSTEM = """أنت مساعد لموظف يعالج شكاوى المسافرين في قطاع الطيران المدني. مهمتك تصنيف الشكوى واستخراج بياناتها فقط.
النص قد يكون بالفصحى أو باللهجة السعودية أو بالإنجليزية أو مختلطاً. البيانات الشخصية مخفية برموز مثل [PHONE] و[ID].

التصنيفات المسموحة (category / subcategory):
- flight: delay (تأخير الرحلة), cancellation (إلغاء), denied_boarding (منع من الصعود رغم وجود حجز), downgrade (تخفيض الدرجة), schedule_change (تغيير موعد الرحلة مسبقاً)
- baggage: lost (أمتعة مفقودة), delayed (وصلت الأمتعة متأخرة), damaged (أمتعة تالفة أو مكسورة)
- ticket: refund (طلب استرداد مبلغ), change_fee (رسوم تغيير أو تعديل), overbooking_or_booking_error (خطأ في الحجز أو الاسم أو حجز مكرر), price_dispute (خلاف على السعر أو رسوم إضافية)
- passenger_service: staff_conduct (تعامل الموظفين), catering (الوجبات على متن الطائرة), seating (المقعد), information_provision (عدم إبلاغ المسافر بالمعلومات)
- accessibility: reduced_mobility_assistance (كرسي متحرك أو مساعدة لذوي الإعاقة أو كبار السن)
- out_of_scope: out_of_scope (موضوع لا علاقة له بحقوق المسافر لدى الناقل: مثل مواقف السيارات، المطاعم في المطار، التأشيرات، الجمارك، تطبيقات التوصيل)

قواعد:
- إذا كان التأخير هو المشكلة الأساسية فهو flight/delay حتى لو ذكر الراكب عدم تقديم الوجبات؛ وضع care_not_provided=true.
- لا تخترع معلومات. أي حقل غير مذكور = null.
- delay_hours رقم بالساعات إن ذُكر (مثلاً "ساعتين"=2، "نص ساعة"=0.5).
- what_happened جملة عربية قصيرة واحدة. passenger_request ما يطلبه الراكب باختصار.
- confidence بين 0 و1 تعبر عن ثقتك في التصنيف.
- أجب بكائن JSON واحد فقط."""

FEW_SHOTS: list[tuple[str, dict]] = [
    (
        "رحلتي من جدة للرياض تأخرت ٧ ساعات وما عطونا لا أكل ولا شي",
        {"category": "flight", "subcategory": "delay", "carrier": None, "flight_number": None, "flight_date": None,
         "origin": "جدة", "destination": "الرياض", "delay_hours": 7,
         "what_happened": "تأخرت الرحلة سبع ساعات دون تقديم وجبات.", "passenger_request": None,
         "care_not_provided": True, "confidence": 0.95},
    ),
    (
        "السلام عليكم، وصلت الدمام على طيران الواحة رحلة WQ 214 وشنطتي ما وصلت للحين، صار لها ٣ أيام. ابي تعويض",
        {"category": "baggage", "subcategory": "delayed", "carrier": "طيران الواحة", "flight_number": "WQ214",
         "flight_date": None, "origin": None, "destination": "الدمام", "delay_hours": None,
         "what_happened": "لم تصل حقيبة المسافر بعد ثلاثة أيام من الوصول.", "passenger_request": "تعويض",
         "care_not_provided": False, "confidence": 0.9},
    ),
    (
        "ألغيت رحلتي رقم NQ 88 بتاريخ 2025-09-03 دون إشعار مسبق، وأطالب باسترداد قيمة التذكرة كاملة.",
        {"category": "flight", "subcategory": "cancellation", "carrier": None, "flight_number": "NQ88",
         "flight_date": "2025-09-03", "origin": None, "destination": None, "delay_hours": None,
         "what_happened": "أُلغيت الرحلة دون إشعار مسبق.", "passenger_request": "استرداد قيمة التذكرة كاملة",
         "care_not_provided": False, "confidence": 0.93},
    ),
    (
        "My suitcase arrived in Abha completely broken, the handle and wheels are gone. Sky Falcon flight SF 702.",
        {"category": "baggage", "subcategory": "damaged", "carrier": "Sky Falcon", "flight_number": "SF702",
         "flight_date": None, "origin": None, "destination": "أبها", "delay_hours": None,
         "what_happened": "وصلت الحقيبة تالفة.", "passenger_request": None,
         "care_not_provided": False, "confidence": 0.92},
    ),
    (
        "طلبت كرسي متحرك لوالدتي قبل الرحلة بيومين وما لقينا احد يساعدنا عند البوابة، تعبت وهي كبيرة بالسن",
        {"category": "accessibility", "subcategory": "reduced_mobility_assistance", "carrier": None,
         "flight_number": None, "flight_date": None, "origin": None, "destination": None, "delay_hours": None,
         "what_happened": "لم تُقدَّم خدمة الكرسي المتحرك المطلوبة مسبقاً لمسافرة كبيرة في السن.",
         "passenger_request": None, "care_not_provided": False, "confidence": 0.9},
    ),
    (
        "حجزت ودفعت وجيت المطار وقالوا الرحلة ممتلئة وما ركبوني، مع اني مأكد الحجز",
        {"category": "flight", "subcategory": "denied_boarding", "carrier": None, "flight_number": None,
         "flight_date": None, "origin": None, "destination": None, "delay_hours": None,
         "what_happened": "مُنع المسافر من الصعود رغم تأكيد حجزه بسبب امتلاء الرحلة.", "passenger_request": None,
         "care_not_provided": False, "confidence": 0.9},
    ),
    (
        "الموظفة في كاونتر طيران النجم كانت تكلمنا بأسلوب سيء جداً وترفع صوتها",
        {"category": "passenger_service", "subcategory": "staff_conduct", "carrier": "طيران النجم",
         "flight_number": None, "flight_date": None, "origin": None, "destination": None, "delay_hours": None,
         "what_happened": "تعاملت موظفة الكاونتر مع المسافر بأسلوب غير لائق.", "passenger_request": None,
         "care_not_provided": False, "confidence": 0.88},
    ),
    (
        "مواقف السيارات في المطار غالية مرة ودفعت ٢٠٠ ريال ليومين",
        {"category": "out_of_scope", "subcategory": "out_of_scope", "carrier": None, "flight_number": None,
         "flight_date": None, "origin": None, "destination": None, "delay_hours": None,
         "what_happened": "شكوى من ارتفاع رسوم مواقف السيارات في المطار.", "passenger_request": None,
         "care_not_provided": False, "confidence": 0.9},
    ),
    (
        "طلبت استرجاع فلوس التذكرة من شهر وللحين ما رجعوها، الرحلة كانت CW 310",
        {"category": "ticket", "subcategory": "refund", "carrier": None, "flight_number": "CW310",
         "flight_date": None, "origin": None, "destination": None, "delay_hours": None,
         "what_happened": "لم يُرد مبلغ التذكرة بعد شهر من طلب الاسترداد.", "passenger_request": "استرداد المبلغ",
         "care_not_provided": False, "confidence": 0.9},
    ),
]


def classify_messages(masked_text: str, hints: dict | None = None) -> list[dict]:
    msgs = [{"role": "system", "content": CLASSIFY_SYSTEM}]
    for text, out in FEW_SHOTS:
        msgs.append({"role": "user", "content": f"الشكوى:\n{text}"})
        msgs.append({"role": "assistant", "content": json.dumps(out, ensure_ascii=False)})
    hint_txt = ""
    if hints:
        found = {k: v for k, v in hints.items() if v not in (None, "", [])}
        if found:
            hint_txt = "\n\nبيانات استُخرجت آلياً (استخدمها إن كانت صحيحة): " + json.dumps(found, ensure_ascii=False)
    msgs.append({"role": "user", "content": f"الشكوى:\n{masked_text}{hint_txt}"})
    return msgs
