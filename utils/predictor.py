"""
Unified predictor: trains 3 models, returns risk level, confidence,
Explainable-AI top factors, and structured recommendations.
"""
import numpy as np
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score,
    f1_score, roc_auc_score, confusion_matrix, roc_curve,
)
import joblib
import os

FEATURE_NAMES = [
    "Pregnancies", "Glucose", "BloodPressure", "SkinThickness",
    "Insulin", "BMI", "DiabetesPedigreeFunction", "Age"
]

MODEL_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")


# ── Training ──────────────────────────────────────────────────────────────────
def train_all(X_train, X_test, y_train, y_test):
    """Train DT, RF, SVM. Return models dict and metrics dict."""
    classifiers = {
        "Decision Tree": DecisionTreeClassifier(max_depth=5, random_state=42),
        "Random Forest": RandomForestClassifier(n_estimators=150, max_depth=7, random_state=42),
        "SVM":           SVC(probability=True, kernel="rbf", C=1.0, random_state=42),
    }
    models  = {}
    metrics = {}
    results = {}

    for name, clf in classifiers.items():
        clf.fit(X_train, y_train)
        y_pred  = clf.predict(X_test)
        y_proba = clf.predict_proba(X_test)[:, 1]
        fpr, tpr, _ = roc_curve(y_test, y_proba)

        models[name] = clf
        metrics[name] = {
            "accuracy":  accuracy_score(y_test, y_pred),
            "precision": precision_score(y_test, y_pred, zero_division=0),
            "recall":    recall_score(y_test, y_pred, zero_division=0),
            "f1":        f1_score(y_test, y_pred, zero_division=0),
            "roc_auc":   roc_auc_score(y_test, y_proba),
        }
        results[name] = {
            "cm":      confusion_matrix(y_test, y_pred),
            "fpr":     fpr,
            "tpr":     tpr,
            "roc_auc": metrics[name]["roc_auc"],
        }

    # Persist models
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(models, os.path.join(MODEL_DIR, "models.pkl"))
    return models, metrics, results


def load_models():
    path = os.path.join(MODEL_DIR, "models.pkl")
    if os.path.exists(path):
        return joblib.load(path)
    return None


# ── Risk classification ───────────────────────────────────────────────────────
def _classify_risk(prob: float):
    if prob < 0.35:
        return "Low", "low"
    elif prob < 0.65:
        return "Medium", "medium"
    else:
        return "High", "high"


# ── Explainability (feature contribution analysis) ────────────────────────────
def explain_prediction(rf_model, input_scaled: np.ndarray, feature_names=FEATURE_NAMES):
    """
    Use Random Forest feature importances x absolute scaled value
    to rank which features drove the prediction most.
    """
    importances = rf_model.feature_importances_
    values      = np.abs(input_scaled[0])
    contributions = importances * values
    total = contributions.sum() or 1.0
    pairs = sorted(
        zip(feature_names, contributions / total, input_scaled[0], importances),
        key=lambda x: x[1], reverse=True
    )
    top = []
    for feat, impact, raw_val, importance in pairs[:5]:
        direction = "High" if raw_val > 0 else "Low"
        top.append({
            "feature":   feat,
            "direction": direction,
            "impact":    round(float(impact) * 100, 1),
            "importance": round(float(importance), 4),
        })
    return top


# ── Main predict function ─────────────────────────────────────────────────────
def predict_patient(models: dict, scaler, patient_inputs: dict):
    """
    patient_inputs: dict with keys matching FEATURE_NAMES
    Returns: full result dict
    """
    arr = np.array([[patient_inputs[f] for f in FEATURE_NAMES]])
    arr_scaled = scaler.transform(arr)

    probas = {}
    for name, clf in models.items():
        probas[name] = float(clf.predict_proba(arr_scaled)[0][1])

    # Ensemble via average probability
    avg_prob = float(np.mean(list(probas.values())))
    consensus = "Diabetic" if avg_prob >= 0.5 else "Non-Diabetic"
    risk_level, risk_cls = _classify_risk(avg_prob)
    confidence = round(avg_prob * 100 if consensus == "Diabetic" else (1 - avg_prob) * 100, 1)

    top_factors = explain_prediction(models["Random Forest"], arr_scaled)

    return {
        "probas":      probas,
        "avg_prob":    avg_prob,
        "consensus":   consensus,
        "risk_level":  risk_level,
        "risk_cls":    risk_cls,
        "confidence":  confidence,
        "top_factors": top_factors,
    }
