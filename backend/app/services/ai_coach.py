"""AI Workout, Nutrition & Retention Message generator.

Uses OpenAI API when OPENAI_API_KEY is configured. Otherwise falls back to a
transparent deterministic sports-science engine and marks `generator_source`.
"""

import json
from typing import Any

import httpx

from app.config import get_settings

EXERCISE_LIBRARY = {
    "full_gym": {
        "push": [
            ("Barbell Bench Press", "4x6-8", "90s"),
            ("Overhead Dumbbell Press", "3x8-10", "75s"),
            ("Incline Cable Fly", "3x12-15", "60s"),
            ("Tricep Rope Pushdown", "3x12-15", "60s"),
        ],
        "pull": [
            ("Lat Pulldown / Weighted Pull-Up", "4x8-10", "90s"),
            ("Seated Cable Row", "3x10-12", "75s"),
            ("Face Pull", "3x15", "60s"),
            ("Incline Dumbbell Curl", "3x10-12", "60s"),
        ],
        "legs": [
            ("Barbell Back Squat", "4x6-8", "120s"),
            ("Romanian Deadlift", "3x8-10", "90s"),
            ("Walking Lunges", "3x12/leg", "75s"),
            ("Standing Calf Raise", "4x15", "45s"),
        ],
        "conditioning": [
            ("Zone 2 Treadmill Incline Walk", "20 min", "-"),
            ("Rowing Ergometer Intervals", "8x30s hard / 60s easy", "-"),
            ("Plank + Deadbug Circuit", "3 rounds", "45s"),
        ],
    },
    "dumbbells_only": {
        "push": [
            ("Dumbbell Floor/Bench Press", "4x8-12", "75s"),
            ("Arnold Press", "3x10-12", "60s"),
            ("Lateral Raise", "3x15", "45s"),
            ("Overhead Dumbbell Extension", "3x12", "60s"),
        ],
        "pull": [
            ("One-Arm Dumbbell Row", "4x10/side", "75s"),
            ("Chest-Supported Rear Delt Fly", "3x15", "45s"),
            ("Hammer Curl", "3x12", "60s"),
            ("Dumbbell Shrugs", "3x12-15", "45s"),
        ],
        "legs": [
            ("Goblet Squat", "4x10-12", "75s"),
            ("Dumbbell RDL", "3x10-12", "75s"),
            ("Bulgarian Split Squat", "3x10/leg", "75s"),
            ("Single-Leg Calf Raise", "3x15/leg", "45s"),
        ],
        "conditioning": [
            ("Dumbbell Thruster Intervals", "5x45s on / 45s rest", "-"),
            ("Farmer's Carry", "4x40m", "60s"),
            ("Hollow Body Hold", "3x30-45s", "45s"),
        ],
    },
    "bodyweight": {
        "push": [
            ("Push-Ups (tempo 3-1-1)", "4x10-15", "60s"),
            ("Pike Push-Ups", "3x8-12", "60s"),
            ("Diamond Push-Ups", "3x8-12", "60s"),
            ("Shoulder Taps", "3x20 total", "45s"),
        ],
        "pull": [
            ("Inverted Table/Bar Row", "4x8-12", "75s"),
            ("Superman Pulls", "3x15", "45s"),
            ("Prone Y-T-W Raises", "3x10 each", "45s"),
            ("Dead Hang / Scapular Shrugs", "3x30s", "60s"),
        ],
        "legs": [
            ("Tempo Bodyweight Squat", "4x15", "60s"),
            ("Reverse Lunges", "3x12/leg", "60s"),
            ("Glute Bridge March", "3x12/leg", "45s"),
            ("Calf Raises on Step", "4x20", "45s"),
        ],
        "conditioning": [
            ("Brisk Stair/Shadow Intervals", "6x1 min / 1 min walk", "-"),
            ("Mountain Climbers", "3x40s", "40s"),
            ("Side Plank", "3x30s/side", "30s"),
        ],
    },
}


def generate_workout_plan(
    goal: str, experience_level: str, days_per_week: int, equipment: str
) -> dict[str, Any]:
    settings = get_settings()
    if settings.openai_api_key:
        live = _try_openai_workout(
            settings.openai_api_key, settings.openai_model, goal, experience_level, days_per_week, equipment
        )
        if live is not None:
            return live

    lib = EXERCISE_LIBRARY.get(equipment, EXERCISE_LIBRARY["full_gym"])
    split_map = {
        2: [("Day 1 - Full Body A", ["push", "legs"]), ("Day 2 - Full Body B", ["pull", "conditioning"])],
        3: [("Day 1 - Push", ["push"]), ("Day 2 - Pull", ["pull"]), ("Day 3 - Legs & Core", ["legs", "conditioning"])],
        4: [
            ("Day 1 - Upper Push", ["push"]),
            ("Day 2 - Lower Strength", ["legs"]),
            ("Day 3 - Upper Pull", ["pull"]),
            ("Day 4 - Conditioning & Core", ["conditioning"]),
        ],
        5: [
            ("Day 1 - Push", ["push"]),
            ("Day 2 - Pull", ["pull"]),
            ("Day 3 - Legs", ["legs"]),
            ("Day 4 - Conditioning", ["conditioning"]),
            ("Day 5 - Upper Hypertrophy", ["push", "pull"]),
        ],
        6: [
            ("Day 1 - Push A", ["push"]),
            ("Day 2 - Pull A", ["pull"]),
            ("Day 3 - Legs A", ["legs"]),
            ("Day 4 - Push B", ["push"]),
            ("Day 5 - Pull B", ["pull"]),
            ("Day 6 - Legs & Conditioning", ["legs", "conditioning"]),
        ],
    }

    progression_note = {
        "beginner": "Add 1-2 reps per set weekly before increasing load. Stop with 2-3 reps in reserve (RIR).",
        "intermediate": "Use double progression inside target rep ranges. Deload volume by 35% every 5th week.",
        "advanced": "Wave intensity across 4-week mesocycles (RIR 2 to RIR 0-1 on top sets), followed by a 1-week deload.",
    }[experience_level]

    goal_note = {
        "fat_loss": "Pair resistance training with 8,000-10,000 daily steps and a moderate 300-450 kcal deficit.",
        "muscle_gain": "Aim for 200-350 kcal surplus, 1.6-2.2 g protein/kg body weight, and 7.5-9 hrs sleep.",
        "strength": "Prioritize compound lift quality with 2-3 min rests on primary movements.",
        "endurance": "Keep rests brisk and accumulate 120-150 min/week of Zone 2 aerobic base.",
        "general_fitness": "Maintain balanced strength, mobility, and cardiovascular consistency every week.",
    }[goal]

    sessions = []
    for day_title, blocks in split_map[days_per_week]:
        exercises = []
        for blk in blocks:
            limit = 2 if len(blocks) > 1 else 4
            for name, sets_reps, rest in lib[blk][:limit]:
                exercises.append({"name": name, "sets_reps": sets_reps, "rest": rest, "focus": blk})
        sessions.append({"day": day_title, "exercises": exercises})

    return {
        "title": f"{days_per_week}-Day {goal.replace('_', ' ').title()} Plan ({experience_level.title()})",
        "generator_source": "deterministic_engine",
        "note": "Generated by built-in sports-science rule engine (set OPENAI_API_KEY for live LLM generation).",
        "progression_strategy": progression_note,
        "goal_guidance": goal_note,
        "sessions": sessions,
    }


def _try_openai_workout(
    api_key: str, model: str, goal: str, experience_level: str, days_per_week: int, equipment: str
) -> dict[str, Any] | None:
    prompt = (
        f"Create a concise {days_per_week}-day gym workout plan JSON for goal={goal}, "
        f"experience={experience_level}, equipment={equipment}. Keys: title, progression_strategy, "
        f"goal_guidance, sessions (array of {{day, exercises:[{{name, sets_reps, rest, focus}}]}})."
    )
    try:
        resp = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": "You are an NSCA-certified strength coach."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0.4,
            },
            timeout=15.0,
        )
        resp.raise_for_status()
        data = json.loads(resp.json()["choices"][0]["message"]["content"])
        data["generator_source"] = "openai_live"
        data["note"] = f"Generated live via OpenAI ({model})."
        return data
    except Exception:
        return None


def calculate_nutrition_macros(
    weight_kg: float, height_cm: float, age: int, sex: str, activity_level: str, goal: str
) -> dict[str, Any]:
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    bmr = base + (5 if sex == "male" else -161)
    multiplier = {"sedentary": 1.2, "light": 1.375, "moderate": 1.55, "high": 1.725}[activity_level]
    tdee = bmr * multiplier
    delta = {"fat_loss": -400, "maintenance": 0, "muscle_gain": 300}[goal]
    target_calories = max(1200, round(tdee + delta))
    protein_g = round(weight_kg * (2.0 if goal == "fat_loss" else 1.8))
    fat_g = round((target_calories * 0.25) / 9)
    carbs_g = max(50, round((target_calories - protein_g * 4 - fat_g * 9) / 4))
    return {
        "bmr_kcal": round(bmr),
        "tdee_kcal": round(tdee),
        "target_calories_kcal": int(target_calories),
        "macros": {"protein_g": int(protein_g), "carbs_g": int(carbs_g), "fat_g": int(fat_g)},
        "hydration_liters": round(weight_kg * 0.035, 1),
        "formula": "Mifflin-St Jeor",
        "disclaimer": "Educational fitness estimate; consult a registered dietitian for medical advice.",
    }


def generate_retention_message(member_name: str, churn_tier: str, days_inactive: int) -> dict[str, Any]:
    first_name = member_name.split()[0]
    if churn_tier == "high":
        msg = (
            f"Hi {first_name}, we have missed you at the gym over the past {days_inactive} days! "
            f"We would love to book a complimentary 20-minute form check and reset session this week. "
            f"Reply YES and we will hold a slot."
        )
    elif churn_tier == "medium":
        msg = (
            f"Hey {first_name}! Try one of our upcoming group classes this week to keep your momentum strong. "
            f"Need a refreshed workout split? Ask at the front desk."
        )
    else:
        msg = (
            f"Awesome consistency, {first_name}! Invite a friend for a free trial pass this month "
            f"and earn a bonus PT check-in."
        )
    return {
        "channel_suggestion": "whatsapp" if churn_tier == "high" else "email",
        "message": msg,
        "generator_source": "deterministic_engine",
    }