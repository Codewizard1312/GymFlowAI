"""Computer vision biomechanical angle analysis & frame quality telemetry."""

import io
import math
from typing import Any

import numpy as np
from PIL import Image

EXERCISE_RULES = {
    "squat": {"down_threshold": 95.0, "up_threshold": 160.0, "joint": "hip-knee-ankle"},
    "pushup": {"down_threshold": 95.0, "up_threshold": 158.0, "joint": "shoulder-elbow-wrist"},
    "bicep_curl": {"down_threshold": 45.0, "up_threshold": 150.0, "joint": "shoulder-elbow-wrist"},
    "shoulder_press": {"down_threshold": 85.0, "up_threshold": 162.0, "joint": "hip-shoulder-elbow"},
}


def compute_angle_deg(
    a: tuple[float, float], b: tuple[float, float], c: tuple[float, float]
) -> float:
    ba = (a[0] - b[0], a[1] - b[1])
    bc = (c[0] - b[0], c[1] - b[1])
    mag_ba = math.hypot(*ba)
    mag_bc = math.hypot(*bc)
    if mag_ba < 1e-6 or mag_bc < 1e-6:
        raise ValueError("Degenerate landmarks: joint segment length cannot be zero.")
    cosine = max(-1.0, min(1.0, (ba[0] * bc[0] + ba[1] * bc[1]) / (mag_ba * mag_bc)))
    return round(math.degrees(math.acos(cosine)), 2)


def analyze_joint_angles(
    exercise: str,
    point_a: tuple[float, float],
    point_b: tuple[float, float],
    point_c: tuple[float, float],
    previous_stage: str = "up",
) -> dict[str, Any]:
    angle = compute_angle_deg(point_a, point_b, point_c)
    rule = EXERCISE_RULES[exercise]
    down_t, up_t = rule["down_threshold"], rule["up_threshold"]
    rep_completed = False

    if exercise == "bicep_curl":
        if angle <= down_t:
            stage = "up"
            rep_completed = previous_stage == "down"
            score = 95 if angle >= 28 else 82
            cues = ["Full peak flexion achieved; control the eccentric lowering."]
        elif angle >= up_t:
            stage = "down"
            score = 90
            cues = ["Good full extension at bottom. Keep elbows pinned to ribs."]
        else:
            stage = "neutral"
            score = 72
            cues = ["Mid-range curl; drive up past 45 deg for full range of motion."]
    else:
        if angle <= down_t:
            stage = "down"
            score = 94 if angle >= (down_t - 35) else 76
            cues = [f"Good depth reached ({angle} deg <= {down_t} deg). Drive smoothly to lockout."]
        elif angle >= up_t:
            stage = "up"
            rep_completed = previous_stage == "down"
            score = 92
            cues = ["Strong lockout posture. Maintain neutral spine before next rep."]
        else:
            stage = "neutral"
            score = 74
            cues = [f"Partial range ({angle} deg). Target <= {down_t} deg at bottom and >= {up_t} deg at top."]

    return {
        "exercise": exercise,
        "joint_label": rule["joint"],
        "joint_angle_deg": angle,
        "stage": stage,
        "rep_completed": rep_completed,
        "form_score": score,
        "cues": cues,
        "thresholds": {"down_deg": down_t, "up_deg": up_t},
        "engine": "exact_vector_geometry",
    }


def analyze_uploaded_image(exercise: str, image_bytes: bytes, content_type: str) -> dict[str, Any]:
    if len(image_bytes) == 0:
        raise ValueError("Uploaded image file is empty.")
    if len(image_bytes) > 6 * 1024 * 1024:
        raise ValueError("Image exceeds 6 MB upload limit.")

    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    width, height = img.size
    arr = np.asarray(img, dtype=np.float32)
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    mean_brightness = float(gray.mean())
    contrast_std = float(gray.std())
    gx = np.diff(gray, axis=1)
    gy = np.diff(gray, axis=0)
    sharpness = float((np.var(gx) + np.var(gy)) / 2.0)

    cues: list[str] = []
    score = 90
    if mean_brightness < 55:
        score -= 20
        cues.append("Frame is underexposed; face a light source for reliable pose tracking.")
    elif mean_brightness > 215:
        score -= 15
        cues.append("Frame is overexposed; reduce backlight behind the lifter.")
    else:
        cues.append("Lighting exposure is well balanced.")

    if sharpness < 180:
        score -= 18
        cues.append("Low sharpness / motion blur detected; stabilize camera on a tripod.")
    else:
        cues.append("Frame sharpness is suitable for silhouette & angle inspection.")

    if width < 480 or height < 360:
        score -= 12
        cues.append("Resolution is low (<480x360). Use at least 720p for accurate joint tracking.")

    score = max(20, min(100, score))
    return {
        "exercise": exercise,
        "mode": "image_quality",
        "width": width,
        "height": height,
        "content_type": content_type,
        "mean_brightness": round(mean_brightness, 1),
        "contrast_std": round(contrast_std, 1),
        "sharpness_index": round(sharpness, 1),
        "form_score": score,
        "cues": cues,
        "note": (
            "Real Pillow/NumPy frame quality telemetry. Use Joint Angle mode for exact "
            "biomechanical rep scoring (skeleton tracking requires optional MediaPipe runtime)."
        ),
    }