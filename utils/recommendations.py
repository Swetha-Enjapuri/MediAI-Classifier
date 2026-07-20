"""
Smart health recommendations based on patient inputs + risk level.
"""


def get_recommendations(patient_inputs: dict, risk_level: str, top_factors: list) -> dict:
    """Return structured recommendations: diet, exercise, doctor, lifestyle."""
    glucose = patient_inputs.get("Glucose", 0)
    bmi     = patient_inputs.get("BMI", 0)
    bp      = patient_inputs.get("BloodPressure", 0)
    age     = patient_inputs.get("Age", 0)

    diet = []
    exercise = []
    doctor = []
    lifestyle = []

    # ── Diet ──────────────────────────────────────────────────────────────────
    if glucose > 140:
        diet += [
            "Strictly avoid sugary drinks, white bread, and processed foods.",
            "Eat low-GI foods: oats, lentils, beans, leafy greens.",
            "Drink at least 8-10 glasses of water daily.",
        ]
    elif glucose > 100:
        diet += [
            "Reduce refined carbohydrates - choose whole grains.",
            "Include antioxidant-rich fruits: berries, citrus.",
            "Add more fiber: vegetables, legumes, nuts.",
        ]
    else:
        diet += [
            "Maintain a balanced diet with fruits, vegetables, and lean proteins.",
            "Include whole grains and healthy fats (avocado, olive oil).",
        ]

    if bmi > 30:
        diet += [
            "Follow a calorie-deficit diet - aim for 500 kcal reduction/day.",
            "Avoid processed snacks, fried foods, and sugary beverages.",
        ]
    elif bmi > 25:
        diet += ["Choose portion-controlled meals and avoid late-night eating."]

    # ── Exercise ──────────────────────────────────────────────────────────────
    if risk_level == "High":
        exercise += [
            "Start with 30 minutes of brisk walking every day.",
            "Add yoga or light stretching 3x/week for stress reduction.",
            "Gradually include cycling or swimming (low-impact cardio).",
            "Avoid high-intensity workouts without medical clearance.",
        ]
    elif risk_level == "Medium":
        exercise += [
            "Aim for 150 minutes of moderate exercise per week.",
            "Daily 20-minute walks post meals improve glucose metabolism.",
            "Yoga and mindfulness reduce cortisol (raises blood sugar).",
        ]
    else:
        exercise += [
            "Maintain your activity - 30 min cardio 5x/week is ideal.",
            "Include strength training 2x/week to improve insulin sensitivity.",
        ]

    # ── Doctor Consultation ───────────────────────────────────────────────────
    if risk_level == "High":
        doctor += [
            "IMMEDIATE - Schedule a doctor's appointment within 48 hours.",
            "Get HbA1c, fasting glucose, and insulin resistance tests.",
            "Discuss medication options with your endocrinologist.",
            "Register with a diabetes care program for ongoing monitoring.",
        ]
    elif risk_level == "Medium":
        doctor += [
            "Book a routine check-up within the next 2 weeks.",
            "Request a full metabolic panel and glucose tolerance test.",
            "Monitor blood pressure and cholesterol levels regularly.",
        ]
    else:
        doctor += [
            "Annual health screening is recommended.",
            "Keep up routine blood work to detect changes early.",
        ]

    if bp > 90:
        doctor.append("Elevated blood pressure detected - consult a cardiologist.")

    # ── Lifestyle ─────────────────────────────────────────────────────────────
    lifestyle += [
        "Aim for 7-8 hours of quality sleep per night.",
        "Practice stress management: meditation, deep breathing.",
        "Avoid smoking and limit alcohol consumption.",
        "Use a glucose monitoring app to track trends.",
    ]
    if age > 45:
        lifestyle.append("Regular health monitoring becomes more important with age - don't skip check-ups.")

    return {
        "diet":      diet,
        "exercise":  exercise,
        "doctor":    doctor,
        "lifestyle": lifestyle,
    }
