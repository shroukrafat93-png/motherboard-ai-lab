import os
import requests
from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    f"gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
)

SCENARIOS = {
    "short_3v_alw": {
        "id": "short_3v_alw",
        "title": "عطل شورت في مسار الاستعداد 3.3V_ALW",
        "symptom": "البوردة لا تعمل والباور سبلاي يسحب تيارًا مرتفعًا فور التوصيل.",
        "fault_component": "CAP_C105",
        "fault_label": "مكثف C105 على مسار 3.3V_ALW",
        "high_amp": "1.85 A (سحب عالي!)",
        "idle_amp": "0.00 A",
        "points": {
            "VIN_19V": {
                "name": "مدخل الشاحن 19V_VIN",
                "volt": "19.00 V",
                "diode": "0.520",
                "status": "normal",
                "hint": "الجهد الداخل سليم ومستقر."
            },
            "ALW_3V": {
                "name": "مسار الاستعداد 3.3V_ALW",
                "volt": "0.02 V",
                "diode": "0.003 (شورت)",
                "status": "fault",
                "hint": "هبوط حاد في الجهد وممانعة شبه منعدمة للأرضي."
            },
            "CAP_C105": {
                "name": "مكثف C105 على مسار 3.3V",
                "volt": "0.02 V",
                "diode": "0.001 (شورت)",
                "status": "hot",
                "hint": "أدنى قراءة دايود على المسار ويسخن بوضوح عند رفع التيار."
            },
            "BIOS_VCC": {
                "name": "تغذية شريحة BIOS",
                "volt": "0.00 V",
                "diode": "0.410",
                "status": "normal",
                "hint": "لا تصله تغذية بسبب انهيار مسار 3.3V_ALW قبلها."
            },
        },
    },
    "no_5v_rail": {
        "id": "no_5v_rail",
        "title": "غياب مسار 5V_ALW بعد مرحلة الدخول",
        "symptom": "الدخل 19V موجود لكن دوائر الاستعداد الثانوية لا تقلع.",
        "fault_component": "ALW_3V",
        "fault_label": "منظم جهد/مسار التغذية ALW",
        "high_amp": "0.42 A (متذبذب)",
        "idle_amp": "0.00 A",
        "points": {
            "VIN_19V": {
                "name": "مدخل الشاحن 19V_VIN",
                "volt": "19.20 V",
                "diode": "0.515",
                "status": "normal",
                "hint": "مدخل الطاقة الرئيسي سليم."
            },
            "ALW_3V": {
                "name": "مسار الاستعداد 3.3V_ALW",
                "volt": "0.05 V",
                "diode": "0.012 (تسريب)",
                "status": "hot",
                "hint": "قراءة منخفضة غير طبيعية تشير لتسريب أو قصور في خرج المسار."
            },
            "CAP_C105": {
                "name": "مكثف C105 على مسار 3.3V",
                "volt": "0.05 V",
                "diode": "0.380",
                "status": "normal",
                "hint": "ممانعة المكثف تبدو طبيعية نسبيًا مقارنة بالمسار."
            },
            "BIOS_VCC": {
                "name": "تغذية شريحة BIOS",
                "volt": "0.00 V",
                "diode": "0.435",
                "status": "normal",
                "hint": "غياب الجهد طبيعي طالما مسار الاستعداد غير مستقر."
            },
        },
    },
}
def fallback_mentor_reply(scenario, point, mode, student_msg, power_on=False, temp=28):
    heat_note = (
        f" (مع ملاحظة ارتفاع الحرارة إلى {temp}°C أثناء تشغيل الباور)"
        if power_on and temp >= 37
        else ""
    )
    if not point and not student_msg:
        return (
            f"أهلاً بكِ في معمل الصيانة — السيناريو الحالي: {scenario['title']}{heat_note}. "
            "لو بدأتِ القياس الآن، بأي نقطة ستبدأين ولماذا اخترتيها؟"
        )
    if point and not student_msg:
        val = point["volt"] if mode == "volt" else point["diode"]
        return (
            f"قستِ نقطة ({point['name']}) بوضع ({mode}) فظهرت القراءة ({val}){heat_note}. "
            "ما دلالة هذه القراءة على سلامة المسار، وما النقطة التالية التي ستختبرينها لتأكيد استنتاجك؟"
        )
    return (
        f"تحليل جدير بالنقاش: '{student_msg}'{heat_note}. "
        "ما الدليل العملي من قراءات الفولت أو الدايود أو الحرارة الذي يدعم رأيك، وكيف تستبعدين الاحتمال الآخر؟"
    )


@app.route("/")
def index():
    default_scenario = SCENARIOS["short_3v_alw"]
    return render_template(
        "index.html",
        scenario=default_scenario,
        scenarios=list(SCENARIOS.values()),
    )


@app.route("/ask_mentor", methods=["POST"])
def ask_mentor():
    data = request.json or {}
    scenario_id = data.get("scenario_id", "short_3v_alw")
    scenario = SCENARIOS.get(scenario_id, SCENARIOS["short_3v_alw"])
    point_id = data.get("point_id", "")
    mode = data.get("mode", "volt")
    student_msg = data.get("message", "")
    power_on = bool(data.get("power_on", False))
    temp = data.get("temp", 28)
    point = scenario["points"].get(point_id, {})

    if not GEMINI_API_KEY:
        return jsonify({
            "reply": fallback_mentor_reply(scenario, point, mode, student_msg, power_on, temp),
            "source": "fallback",
        })

    system_prompt = (
        "أنت مدرب عملي ذكي في معمل صيانة اللوحات الأم (Motherboard Repair Mentor). "
        "اتبع الأسلوب السقراطي: وجّه الطالب بسؤال ذكي واحد أو اثنين يعتمدان على القياسات والحالة الحالية للبوردة "
        "ليصل للاستنتاج بنفسه، ولا تذكر اسم المكون التالف صراحة إلا إذا دافع الطالب عن تشخيصه بدليل منطقي واضح. "
        "اجعل ردك مختصرًا، مشجعًا، وبالعربية الفصحى المبسطة."
    )

    context_info = (
        f"السيناريو: {scenario['title']} - {scenario['symptom']}\n"
        f"الباور سبلاي: {'مفعل' if power_on else 'متوقف'} | الحرارة: {temp}°C\n"
    )
    if point:
        reading_val = point["volt"] if mode == "volt" else point["diode"]
        context_info += (
            f"النقطة المقاسة: {point['name']} ({point_id}) | الوضع: {mode} | القراءة: {reading_val}\n"
        )
    if student_msg:
        context_info += f"رسالة/دفاع الطالب: {student_msg}\n"
    else:
        context_info += "الطالب أجرى قياسًا جديدًا ولم يكتب رسالة بعد.\n"

    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"parts": [{"text": context_info}]}],
    }

    try:
        resp = requests.post(GEMINI_URL, json=payload, timeout=15)
        resp.raise_for_status()
        result = resp.json()
        reply = result["candidates"][0]["content"]["parts"][0]["text"].strip()
        return jsonify({"reply": reply, "source": "gemini"})
    except Exception:
        return jsonify({
            "reply": fallback_mentor_reply(scenario, point, mode, student_msg, power_on, temp),
            "source": "fallback",
        })


if __name__ == "__main__":
    app.run(debug=True)
