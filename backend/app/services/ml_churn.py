"""ML churn inference service backed by the trained scikit-learn artifact."""

import json
from functools import lru_cache
from typing import Any

import joblib
import pandas as pd

from app.config import ML_ARTIFACTS_DIR

MODEL_PATH = ML_ARTIFACTS_DIR / "churn_model.joblib"
METRICS_PATH = ML_ARTIFACTS_DIR / "model_metrics.json"


@lru_cache(maxsize=1)
def load_model_bundle() -> dict[str, Any]:
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Churn model artifact not found at {MODEL_PATH}. Run backend/ml/train_churn_model.py first."
        )
    return joblib.load(MODEL_PATH)


def load_model_metrics() -> dict[str, Any]:
    if not METRICS_PATH.exists():
        return {"status": "missing", "message": "Model metrics file not generated yet."}
    return json.loads(METRICS_PATH.read_text(encoding="utf-8"))


def classify_risk_tier(probability: float) -> str:
    if probability >= 0.65:
        return "high"
    if probability >= 0.35:
        return "medium"
    return "low"


def predict_churn(
    tenure_months: float,
    monthly_fee: float,
    visits_last_30d: int,
    days_since_last_visit: int,
    pt_sessions_used: int,
    complaints_count: int,
    auto_renew: bool,
) -> dict[str, Any]:
    bundle = load_model_bundle()
    feature_columns = bundle["feature_columns"]
    model = bundle["model"]

    row = pd.DataFrame(
        [
            {
                "tenure_months": float(tenure_months),
                "monthly_fee": float(monthly_fee),
                "visits_last_30d": int(visits_last_30d),
                "days_since_last_visit": int(days_since_last_visit),
                "pt_sessions_used": int(pt_sessions_used),
                "complaints_count": int(complaints_count),
                "auto_renew": 1 if auto_renew else 0,
            }
        ]
    )[feature_columns]

    prob = float(model.predict_proba(row)[0][1])
    tier = classify_risk_tier(prob)

    drivers: list[str] = []
    if days_since_last_visit >= 14:
        drivers.append(f"Inactive for {days_since_last_visit} days")
    if visits_last_30d <= 4:
        drivers.append(f"Low recent attendance ({visits_last_30d} visits/30d)")
    if complaints_count > 0:
        drivers.append(f"{complaints_count} open/past complaint(s)")
    if not auto_renew:
        drivers.append("Auto-renew is disabled")
    if pt_sessions_used == 0 and tenure_months >= 2:
        drivers.append("No personal training engagement")
    if not drivers:
        drivers.append("Strong engagement signals across tenure and visit cadence")

    return {
        "churn_probability": round(prob, 4),
        "churn_risk_tier": tier,
        "model_name": bundle["model_name"],
        "risk_drivers": drivers,
        "recommended_action": _recommend_action(tier, days_since_last_visit, complaints_count),
    }


def _recommend_action(tier: str, days_since_last_visit: int, complaints_count: int) -> str:
    if tier == "high":
        if complaints_count > 0:
            return "Immediate manager follow-up call to resolve complaint and offer complimentary PT session."
        if days_since_last_visit >= 14:
            return "Trigger win-back outreach with personalized 2-week comeback workout plan."
        return "Schedule quick check-in call and offer flexible class schedule or renewal perk."
    if tier == "medium":
        return "Send automated class recommendation and invite to upcoming community challenge."
    return "Maintain engagement with milestone badge and referral incentive."