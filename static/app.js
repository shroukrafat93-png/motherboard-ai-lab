let currentScenario = window.INITIAL_SCENARIO || {
    id: "short_3v_alw",
    symptom: "",
    high_amp: "1.85 A (سحب عالي!)",
    idle_amp: "0.00 A",
    points: {
        VIN_19V: { name: "مدخل الشاحن 19V_VIN", volt: "19.00 V", diode: "0.520" },
        ALW_3V: { name: "مسار الاستعداد 3.3V_ALW", volt: "0.02 V", diode: "0.003 (شورت)" },
        CAP_C105: { name: "مكثف C105 على مسار 3.3V", volt: "0.02 V", diode: "0.001 (شورت)" },
        BIOS_VCC: { name: "تغذية شريحة BIOS", volt: "0.00 V", diode: "0.410" }
    }
};

let powerOn = false;
let temp = 28;
let tempTimer = null;
let lastPoint = "";

function updateHeatVisuals() {
    const tempEl = document.getElementById("tempDisplay");
    const heatGlow = document.getElementById("heatGlow");
    if (tempEl) tempEl.innerText = temp + "°C";
    if (heatGlow) {
        if (powerOn && temp >= 37) {
            heatGlow.classList.add("overheating");
        } else {
            heatGlow.classList.remove("overheating");
        }
    }
}

function togglePower() {
    powerOn = !powerOn;
    const btn = document.getElementById("powerBtn");
    const amp = document.getElementById("ampDisplay");

    if (powerOn) {
        if (btn) {
            btn.innerText = "إيقاف الباور سبلاي";
            btn.classList.add("is-on");
        }
        if (amp) amp.innerText = currentScenario.high_amp || "1.85 A (سحب عالي!)";
        clearInterval(tempTimer);
        tempTimer = setInterval(() => {
            temp += 3;
            updateHeatVisuals();
        }, 1200);
    } else {
        if (btn) {
            btn.innerText = "تشغيل الباور سبلاي";
            btn.classList.remove("is-on");
        }
        if (amp) amp.innerText = currentScenario.idle_amp || "0.00 A";
        clearInterval(tempTimer);
        temp = 28;
        updateHeatVisuals();
    }
}

function highlightBoardPoint(pointId) {
    document.querySelectorAll(".probe-node").forEach((el) => el.classList.remove("selected"));
    document.querySelectorAll(".trace-line").forEach((el) => el.classList.remove("active-trace"));

    const node = document.getElementById("node-" + pointId);
    if (node) node.classList.add("selected");

    const traceMap = {
        VIN_19V: "trace-vin",
        ALW_3V: "trace-alw",
        CAP_C105: "trace-cap",
        BIOS_VCC: "trace-bios"
    };
    const trace = document.getElementById(traceMap[pointId]);
    if (trace) trace.classList.add("active-trace");

    const badge = document.getElementById("activePointBadge");
    const pt = currentScenario.points && currentScenario.points[pointId];
    if (badge && pt) {
        badge.innerText = "النقطة النشطة: " + pt.name;
    }
}

function addMessage(text, cls) {
    const chat = document.getElementById("chatBox");
    if (!chat) return;
    const msg = document.createElement("div");
    msg.className = "msg " + cls;
    msg.innerText = text;
    chat.appendChild(msg);
    chat.scrollTop = chat.scrollHeight;
}

async function askMentorRequest(payload) {
    addMessage("جاري تحليل القياس...", "bot-msg");
    const chat = document.getElementById("chatBox");
    const loadingMsg = chat ? chat.lastChild : null;

    try {
        const res = await fetch("/ask_mentor", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                scenario_id: currentScenario.id,
                power_on: powerOn,
                temp: temp,
                ...payload
            })
        });
        const data = await res.json();
        if (loadingMsg) loadingMsg.innerText = data.reply;
    } catch (err) {
        if (loadingMsg) loadingMsg.innerText = "تعذر الاتصال بالمدرب حاليًا، حاولي مرة أخرى.";
    }
}

async function probePoint(pointId) {
    lastPoint = pointId;
    highlightBoardPoint(pointId);

    const modeEl = document.getElementById("meterMode");
    const meterEl = document.getElementById("meterDisplay");
    const mode = modeEl ? modeEl.value : "volt";
    const pt = currentScenario.points && currentScenario.points[pointId];
    if (meterEl && pt) {
        meterEl.innerText = pt[mode] || pt.volt;
    }

    await askMentorRequest({
        point_id: pointId,
        mode: mode,
        message: ""
    });
}

function measure(pointId) {
    return probePoint(pointId);
}

async function sendMessage(customText = "") {
    const input = document.getElementById("userInput");
    const text = customText || (input ? input.value.trim() : "");
    if (!text) return;

    addMessage(text, "user-msg");
    if (!customText && input) input.value = "";

    await askMentorRequest({
        point_id: lastPoint,
        message: text
    });
}
function defendDiagnosis() {
    const ptName = (lastPoint && currentScenario.points[lastPoint])
        ? currentScenario.points[lastPoint].name
        : "المسارات التي قستها";
    const powerStatus = powerOn ? "مفعل" : "متوقف";
    const promptText =
        "أدافع عن تشخيصي بناءً على قياسي على (" +
        ptName +
        ") وحالة الباور (" +
        powerStatus +
        ") والحرارة (" +
        temp +
        "°C): ما رأيك في استنتاجي؟";
    sendMessage(promptText);
}

function changeScenario() {
    const select = document.getElementById("scenarioSelect");
    if (!select || !window.ALL_SCENARIOS) return;
    const chosen = window.ALL_SCENARIOS[select.value];
    if (!chosen) return;

    currentScenario = chosen;
    lastPoint = "";
    if (powerOn) togglePower();

    const symptomEl = document.getElementById("scenarioSymptom");
    const meterEl = document.getElementById("meterDisplay");
    const badge = document.getElementById("activePointBadge");
    if (symptomEl) symptomEl.innerText = chosen.symptom;
    if (meterEl) meterEl.innerText = "0.00 V";
    if (badge) badge.innerText = "لم يتم اختيار نقطة بعد";

    document.querySelectorAll(".probe-node").forEach((el) => el.classList.remove("selected"));
    document.querySelectorAll(".trace-line").forEach((el) => el.classList.remove("active-trace"));

addMessage("تم تحميل سيناريو جديد: " + chosen.title + ". ابدئي بالقياس وحددي نقطة البداية.", "bot-msg");
}
