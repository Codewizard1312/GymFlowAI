"""Train and evaluate the GymFlow AI Member Churn Prediction model.

Uses a reproducible synthetic dataset (2,500 members) with realistic behavioral
churn dynamics. Clearly labeled as synthetic in model_metrics.json and
ML_MODEL_REPORT.md until retrained on historical gym CSV data.
"""

import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURE_COLUMNS = [
    "tenure_months",
    "monthly_fee",
    "visits_last_30d",
    "days_since_last_visit",
    "pt_sessions_used",
    "complaints_count",
    "auto_renew",
]

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"


def generate_synthetic_dataset(n_samples: int = 2500, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    tenure_months = np.clip(rng.gamma(shape=2.4, scale=5.5, size=n_samples), 0.2, 60.0)
    monthly_fee = rng.choice(
        [999, 1499, 1999, 2999, 4499, 5999],
        size=n_samples,
        p=[0.12, 0.25, 0.28, 0.2, 0.1, 0.05],
    ).astype(float)
    visits_last_30d = np.clip(rng.poisson(lam=9.5, size=n_samples), 0, 30)
    days_since_last_visit = np.where(
        visits_last_30d == 0,
        rng.integers(25, 95, size=n_samples),
        np.clip(rng.exponential(scale=7.5, size=n_samples).astype(int), 0, 45),
    )
    pt_sessions_used = np.clip(rng.poisson(lam=1.8, size=n_samples), 0, 16)
    complaints_count = np.clip(rng.poisson(lam=0.35, size=n_samples), 0, 6)
    auto_renew = rng.binomial(1, 0.62, size=n_samples)

    logit = (
        0.95
        - 0.065 * tenure_months
        + 0.00028 * (monthly_fee - 2000)
        - 0.20 * visits_last_30d
        + 0.085 * days_since_last_visit
        - 0.22 * pt_sessions_used
        + 0.85 * complaints_count
        - 1.15 * auto_renew
        + rng.normal(0.0, 0.65, size=n_samples)
    )
    prob = 1.0 / (1.0 + np.exp(-logit))
    churned = rng.binomial(1, prob)

    return pd.DataFrame(
        {
            "tenure_months": np.round(tenure_months, 2),
            "monthly_fee": monthly_fee,
            "visits_last_30d": visits_last_30d,
            "days_since_last_visit": days_since_last_visit,
            "pt_sessions_used": pt_sessions_used,
            "complaints_count": complaints_count,
            "auto_renew": auto_renew,
            "churned": churned,
        }
    )


def train_and_evaluate() -> dict:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    df = generate_synthetic_dataset()
    X = df[FEATURE_COLUMNS]
    y = df["churned"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    candidates = {
        "logistic_regression": Pipeline(
            [
                ("scaler", StandardScaler()),
                ("clf", LogisticRegression(max_iter=1000, class_weight='balanced', random_state=42)),
            ]
        ),
        "random_forest": RandomForestClassifier(
            n_estimators=200, max_depth=8, min_samples_leaf=8, class_weight='balanced', random_state=42
        ),
        "gradient_boosting": GradientBoostingClassifier(
            n_estimators=150, learning_rate=0.05, max_depth=3, random_state=42
        ),
    }

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    comparison = {}
    best_name = ""
    best_auc = -1.0
    best_model = None

    for name, model in candidates.items():
        cv_auc = cross_val_score(model, X_train, y_train, cv=cv, scoring="roc_auc")
        model.fit(X_train, y_train)
        y_prob = model.predict_proba(X_test)[:, 1]
        y_pred = (y_prob >= 0.5).astype(int)

        metrics = {
            "cv_roc_auc_mean": round(float(cv_auc.mean()), 4),
            "cv_roc_auc_std": round(float(cv_auc.std()), 4),
            "test_roc_auc": round(float(roc_auc_score(y_test, y_prob)), 4),
            "test_accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "test_precision": round(float(precision_score(y_test, y_pred, zero_division=0)), 4),
            "test_recall": round(float(recall_score(y_test, y_pred, zero_division=0)), 4),
            "test_f1": round(float(f1_score(y_test, y_pred, zero_division=0)), 4),
            "test_brier_score": round(float(brier_score_loss(y_test, y_prob)), 4),
            "confusion_matrix": confusion_matrix(y_test, y_pred).tolist(),
        }
        comparison[name] = metrics
        if metrics["cv_roc_auc_mean"] > best_auc:
            best_auc = metrics["cv_roc_auc_mean"]
            best_name = name
            best_model = model

    assert best_model is not None

    feature_means = {col: round(float(X_train[col].mean()), 3) for col in FEATURE_COLUMNS}
    feature_importances = {}
    if hasattr(best_model, "feature_importances_"):
        feature_importances = {
            col: round(float(val), 4)
            for col, val in zip(FEATURE_COLUMNS, best_model.feature_importances_)
        }
    elif hasattr(best_model, "named_steps") and hasattr(best_model.named_steps["clf"], "coef_"):
        coefs = np.abs(best_model.named_steps["clf"].coef_[0])
        total = coefs.sum() or 1.0
        feature_importances = {
            col: round(float(val / total), 4) for col, val in zip(FEATURE_COLUMNS, coefs)
        }

    artifact = {
        "model_name": best_name,
        "feature_columns": FEATURE_COLUMNS,
        "model": best_model,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    joblib.dump(artifact, ARTIFACTS_DIR / "churn_model.joblib")

    report = {
        "model_version": "1.0.0",
        "selected_model": best_name,
        "trained_at": artifact["trained_at"],
        "dataset": {
            "source": "synthetic_behavioral_simulation",
            "warning": "Trained on synthetic data. Retrain on real historical gym records before commercial SLA reliance.",
            "n_samples": int(len(df)),
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "churn_rate": round(float(y.mean()), 4),
            "feature_columns": FEATURE_COLUMNS,
            "feature_means": feature_means,
        },
        "models_compared": comparison,
        "selected_feature_importance": feature_importances,
    }
    (ARTIFACTS_DIR / "model_metrics.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    result = train_and_evaluate()
    print(f"Selected model: {result['selected_model']}")
    print(json.dumps(result["models_compared"][result["selected_model"]], indent=2))