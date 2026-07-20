"""
MediAI Flask Server
Run: python server.py
"""
import json, io, base64, re, threading, os
from dotenv import load_dotenv
load_dotenv()
from flask import Flask, request, jsonify, render_template, session
from flask_cors import CORS
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from utils.preprocessing import load_data, preprocess, get_split
from utils.predictor import train_all, predict_patient, FEATURE_NAMES
from utils.recommendations import get_recommendations
from utils.email_alert import send_alert_email
from utils.database import (
    init_db, register_user, login_user,
    save_prediction, get_user_predictions,
    get_user_by_email, create_reset_token,
    verify_and_delete_reset_token, update_password
)
from utils.email_reset import send_reset_email

app = Flask(__name__)
app.secret_key = "mediai-secret-2024"
CORS(app)
init_db()

# ── In-memory model store ─────────────────────────────────────────────────────
_store = {
    "models": None, "scaler": None,
    "metrics": None, "results": None,
    "ready": False
}

# ── Auto-train on startup (background) ────────────────────────────────────────
def _auto_train():
    try:
        print("[MediAI] Auto-training models in background...")
        df = load_data()
        df_clean = preprocess(df)
        X_tr, X_te, y_tr, y_te, scaler, _ = get_split(df_clean)
        models, metrics, results = train_all(X_tr, X_te, y_tr, y_te)
        _store["models"]  = models
        _store["scaler"]  = scaler
        _store["metrics"] = metrics
        _store["results"] = results
        _store["ready"]   = True
        print("[MediAI] All 3 models ready (Decision Tree, Random Forest, SVM).")
    except Exception as e:
        print(f"[MediAI] Training failed: {e}")

_t = threading.Thread(target=_auto_train, daemon=True)
_t.start()


# ── SPA ───────────────────────────────────────────────────────────────────────
@app.route("/")
def index():
    return render_template("index.html")


# ══════════════════════════════════════════════════════════════════════════════
# AUTH
# ══════════════════════════════════════════════════════════════════════════════
@app.route("/api/register", methods=["POST"])
def api_register():
    d = request.json
    ok, msg = register_user(
        d["name"], d["email"], d["password"],
        int(d.get("age", 25)), d.get("gender", "Other"),
        d.get("ec_name", ""), d.get("ec_email", ""),
        d.get("gmail", ""), d.get("apppass", "")
    )
    return jsonify({"ok": ok, "msg": msg})


@app.route("/api/login", methods=["POST"])
def api_login():
    d = request.json
    ok, user = login_user(d["email"], d["password"])
    if ok:
        session["user_id"] = user["id"]
        return jsonify({"ok": True, "user": {
            "id": user["id"], "name": user["name"],
            "email": user["email"],
            "emergency_contact_name":  user.get("emergency_contact_name", ""),
            "emergency_contact_email": user.get("emergency_contact_email", ""),
            "gmail":   user.get("gmail", ""),
            "apppass": user.get("apppass", ""),
        }})
    return jsonify({"ok": False, "msg": "Invalid credentials."})


@app.route("/api/logout", methods=["POST"])
def api_logout():
    session.clear()
    return jsonify({"ok": True})


@app.route("/api/forgot-password", methods=["POST"])
def api_forgot_password():
    email = request.json.get("email")
    if not email:
        return jsonify({"ok": False, "msg": "Email is required."})
    
    user = get_user_by_email(email)
    if not user:
        # Don't reveal if user exists or not for security, just pretend it worked
        return jsonify({"ok": True, "msg": "If an account with that email exists, a reset link has been sent."})
        
    token = create_reset_token(email)
    ok, msg = send_reset_email(email, token)
    
    if ok:
        return jsonify({"ok": True, "msg": "If an account with that email exists, a reset link has been sent."})
    else:
        return jsonify({"ok": False, "msg": "Failed to send reset email. Please try again later."})

@app.route("/api/reset-password", methods=["POST"])
def api_reset_password():
    token = request.json.get("token")
    new_password = request.json.get("password")
    
    if not token or not new_password:
        return jsonify({"ok": False, "msg": "Token and new password are required."})
        
    email = verify_and_delete_reset_token(token)
    if not email:
        return jsonify({"ok": False, "msg": "Invalid or expired reset token."})
        
    update_password(email, new_password)
    return jsonify({"ok": True, "msg": "Password updated successfully. You can now log in."})


# ══════════════════════════════════════════════════════════════════════════════
# STATUS
# ══════════════════════════════════════════════════════════════════════════════
@app.route("/api/status", methods=["GET"])
def api_status():
    return jsonify({"ready": _store["ready"]})


# ══════════════════════════════════════════════════════════════════════════════
# PREDICT
# ══════════════════════════════════════════════════════════════════════════════
@app.route("/api/predict", methods=["POST"])
def api_predict():
    if not _store["ready"]:
        return jsonify({"ok": False, "msg": "Models still loading, please wait a moment."})
    d = request.json
    patient = {f: float(d.get(f, 0)) for f in FEATURE_NAMES}
    result = predict_patient(_store["models"], _store["scaler"], patient)
    recs   = get_recommendations(patient, result["risk_level"], result["top_factors"])
    result["recommendations"] = recs

    user_id = d.get("user_id")
    if user_id:
        save_prediction(
            user_id=int(user_id),
            inputs=patient,
            rf_prob=result["probas"]["Random Forest"],
            dt_prob=result["probas"]["Decision Tree"],
            svm_prob=result["probas"]["SVM"],
            consensus=result["consensus"],
            risk_level=result["risk_level"],
            confidence=result["confidence"],
            top_factors=result["top_factors"],
            recommendations=recs.get("doctor", []),
        )

    result["probas"]   = {k: round(v * 100, 1) for k, v in result["probas"].items()}
    result["avg_prob"] = round(result["avg_prob"] * 100, 1)
    return jsonify({"ok": True, "result": result})


# ══════════════════════════════════════════════════════════════════════════════
# UPLOAD HOSPITAL REPORT
# ══════════════════════════════════════════════════════════════════════════════
def _extract_values_from_text(text: str) -> dict:
    """Regex-based extraction of clinical values from report text."""
    text_lower = text.lower()
    extracted = {}

    patterns = {
        "Glucose":    r"(?:glucose|blood\s*sugar|fasting\s*glucose)[^\d]*(\d{2,3}(?:\.\d+)?)",
        "BMI":        r"(?:bmi|body\s*mass\s*index)[^\d]*(\d{1,2}(?:\.\d+)?)",
        "BloodPressure": r"(?:blood\s*pressure|bp|systolic)[^\d]*(\d{2,3})",
        "Insulin":    r"(?:insulin)[^\d]*(\d{1,3}(?:\.\d+)?)",
        "Age":        r"(?:age)[^\d]*(\d{2,3})",
        "Pregnancies":r"(?:pregnanc(?:y|ies)|gravida)[^\d]*(\d{1,2})",
        "SkinThickness": r"(?:skin\s*thickness|skinfold)[^\d]*(\d{1,2}(?:\.\d+)?)",
        "DiabetesPedigreeFunction": r"(?:pedigree|dpf|diabetes\s*pedigree)[^\d]*(\d+\.\d+)",
    }

    for field, pattern in patterns.items():
        m = re.search(pattern, text_lower)
        if m:
            extracted[field] = float(m.group(1))

    return extracted


@app.route("/api/upload-report", methods=["POST"])
def api_upload_report():
    if "file" not in request.files:
        return jsonify({"ok": False, "msg": "No file uploaded."})

    f = request.files["file"]
    filename = f.filename.lower()
    raw_text = ""

    try:
        if filename.endswith(".pdf"):
            from pypdf import PdfReader
            reader = PdfReader(io.BytesIO(f.read()))
            raw_text = " ".join(page.extract_text() or "" for page in reader.pages)
        elif filename.endswith((".png", ".jpg", ".jpeg")):
            data = f.read()
            b64  = "data:image/png;base64," + base64.b64encode(data).decode()
            return jsonify({
                "ok": True,
                "raw_text": "",
                "extracted": {},
                "preview_image": b64,
                "msg": "Image uploaded. Please enter values manually from the report."
            })
        elif filename.endswith(".txt"):
            raw_text = f.read().decode("utf-8", errors="ignore")
        else:
            return jsonify({"ok": False, "msg": "Supported formats: PDF, PNG, JPG, TXT."})

        extracted = _extract_values_from_text(raw_text)
        snippet   = raw_text[:800].strip() if raw_text else ""

        return jsonify({
            "ok": True,
            "raw_text": snippet,
            "extracted": extracted,
            "preview_image": None,
            "msg": f"Extracted {len(extracted)} value(s) from your report."
        })
    except Exception as e:
        return jsonify({"ok": False, "msg": f"Could not process file: {str(e)}"})


# ══════════════════════════════════════════════════════════════════════════════
# EMERGENCY ANALYZE (voice/text symptoms)
# ══════════════════════════════════════════════════════════════════════════════
@app.route("/api/emergency-analyze", methods=["POST"])
def api_emergency_analyze():
    text = (request.json or {}).get("text", "").lower()

    guidance = []
    severity = "Low"
    color    = "green"

    critical_kw = ["chest pain","heart attack","stroke","unconscious","not breathing",
                   "fainted","seizure","collapsed","severe bleeding"]
    high_kw     = ["very high sugar","glucose 300","glucose 400","high bp","blood pressure 180",
                   "blood pressure 200","severe headache","blurred vision","cannot walk"]
    diabetes_kw = ["sugar","glucose","insulin","diabetic","diabetes","hypoglycemia","hyperglycemia"]

    if any(k in text for k in critical_kw):
        severity = "CRITICAL"
        color    = "red"
        guidance = [
            "Call emergency services (112 / 108) IMMEDIATELY.",
            "Do NOT leave the patient alone.",
            "Lay the patient flat - loosen tight clothing.",
            "If unconscious and not breathing - start CPR.",
            "Note the time symptoms started for doctors.",
        ]
    elif any(k in text for k in high_kw):
        severity = "High"
        color    = "orange"
        guidance = [
            "Go to the nearest hospital emergency right away.",
            "Do NOT drive yourself - call someone or an ambulance.",
            "Take your current medications list with you.",
            "Monitor and note blood pressure / glucose readings.",
        ]
    elif any(k in text for k in diabetes_kw):
        severity = "Medium"
        color    = "yellow"
        guidance = [
            "Check blood sugar level immediately if possible.",
            "If glucose is low (<70): consume sugar/juice/candy right away.",
            "If glucose is high (>250): avoid sweets, hydrate, seek medical help.",
            "Contact your diabetologist or family doctor.",
            "Rest and avoid strenuous activity.",
        ]
    else:
        severity = "Low"
        color    = "green"
        guidance = [
            "Symptoms appear non-critical based on description.",
            "Monitor your condition and rest.",
            "Stay hydrated and avoid self-medication.",
            "Contact your primary care doctor within 24 hours.",
            "If symptoms worsen, go to the nearest emergency room.",
        ]

    return jsonify({
        "ok": True,
        "severity": severity,
        "color": color,
        "guidance": guidance
    })


# ══════════════════════════════════════════════════════════════════════════════
# EMAIL ALERT
# ══════════════════════════════════════════════════════════════════════════════
@app.route("/api/send_alert", methods=["POST"])
def api_send_alert():
    d = request.json
    ok, msg = send_alert_email(
        sender_email=d["sender_email"],
        sender_password=d["sender_password"],
        recipient_email=d["ec_email"],
        recipient_name=d["ec_name"],
        patient_name=d["patient_name"],
        risk_level=d["risk_level"],
        confidence=float(d["confidence"]),
        top_factors=d["top_factors"],
        recommendations=d["recommendations"],
    )
    return jsonify({"ok": ok, "msg": msg})


# ══════════════════════════════════════════════════════════════════════════════
# HISTORY
# ══════════════════════════════════════════════════════════════════════════════
@app.route("/api/history/<int:user_id>", methods=["GET"])
def api_history(user_id):
    records = get_user_predictions(user_id)
    return jsonify({"ok": True, "records": records})


if __name__ == "__main__":
    print("\nMediAI Server starting on http://localhost:5000\n")
    app.run(debug=False, port=5000)
