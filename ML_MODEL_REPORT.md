# GymFlow AI — ML & Computer Vision Model Report

## 1. Member Churn Prediction Model

- **Training script:** `backend/ml/train_churn_model.py`
- **Artifacts:** `backend/ml/artifacts/churn_model.joblib`, `backend/ml/artifacts/model_metrics.json`
- **Trained at:** `2026-12-26T09:09:22.350906+00:00`
- **Selected model:** `logistic_regression` (`StandardScaler` + `LogisticRegression(class_weight="balanced")`)

### Dataset Transparency
- **Source:** `synthetic_behavioral_simulation` (`n = 2,500`, `train = 2,000`, `test = 500`, stratified 80/20 split, `seed = 42`).
- **Observed churn rate:** `0.198` (19.8%).
- **Warning:** This model is trained on synthetic data simulating real retention drivers (attendance decay, recency, tenure, PT sessions, complaints, fee, auto-renew). **Retrain on real historical gym records before commercial SLA reliance.**

### 5-Fold Cross-Validation & Held-Out Test Comparison

| Model | CV ROC-AUC (mean ± std) | Test ROC-AUC | Accuracy | Precision | Recall | F1 | Brier Score |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **logistic_regression (selected)** | **0.7827 ± 0.0290** | **0.7744** | **0.7120** | 0.3743 | **0.6768** | **0.4820** | 0.1875 |
| random_forest (`class_weight="balanced"`) | 0.7549 ± 0.0245 | 0.7541 | 0.7400 | 0.3885 | 0.5455 | 0.4538 | 0.1716 |
| gradient_boosting | 0.7538 ± 0.0236 | 0.7481 | 0.8100 | 0.5667 | 0.1717 | 0.2636 | 0.1394 |

**Selected Model Confusion Matrix (500 test rows):** `[[289, 112], [32, 67]]`  
**Rationale:** Despite lower raw accuracy than `gradient_boosting`, `logistic_regression` achieved the highest 5-fold CV ROC-AUC (`0.7827`), highest F1 (`0.4820`), and caught **67.7%** of true churners (vs 17.2% for GB) — far better for proactive retention outreach where missed churners are costlier than low-friction check-in messages.

### Normalized Feature Importance (Selected Model)
| Feature | Normalized Weight |
| --- | --- |
| `days_since_last_visit` | 0.1930 |
| `visits_last_30d` | 0.1838 |
| `auto_renew` | 0.1693 |
| `tenure_months` | 0.1570 |
| `pt_sessions_used` | 0.1094 |
| `monthly_fee` | 0.1035 |
| `complaints_count` | 0.0840 |

## 2. Computer Vision Module (`backend/app/services/cv_pose.py`)
- **Mode A — `analyze_joint_angles` (Fully Implemented):** Exact dot-product / law-of-cosines angle calculation for `squat`, `pushup`, `bicep_curl`, and `shoulder_press`. Detects stage (`up`/`down`/`neutral`), rep completion, form score (`0–100`), and coaching cues. Rejects degenerate zero-length vectors with HTTP `400`.
- **Mode B — `analyze_uploaded_image` (Fully Implemented Telemetry):** Real Pillow + NumPy inspection of uploaded gym frames (resolution, mean luminance, contrast std, gradient-variance sharpness proxy; max 6 MB).
- **Not Included / Unverified:** End-to-end skeletal keypoint detection (e.g., MediaPipe BlazePose / YOLOv8-Pose) is **not bundled** in this build and is never faked.