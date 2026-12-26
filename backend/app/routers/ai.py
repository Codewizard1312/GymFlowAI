"""AI Coach (workouts, nutrition, retention copy) & ML Churn prediction endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Member, User, WorkoutPlan
from app.schemas import (
    ChurnPredictRequest,
    NutritionRequest,
    RetentionMessageRequest,
    WorkoutGenerateRequest,
)
from app.security import STAFF_ROLES, get_current_user, record_audit, require_roles
from app.services.ai_coach import (
    calculate_nutrition_macros,
    generate_retention_message,
    generate_workout_plan,
)
from app.services.ml_churn import load_model_metrics, predict_churn

router = APIRouter(prefix="/api/v1/ai", tags=["AI & ML"])


@router.post("/workout-plan")
def create_workout_plan(
    payload: WorkoutGenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.member_id:
        member = db.query(Member).filter(Member.id == payload.member_id, Member.gym_id == user.gym_id).first()
        if member is None:
            raise HTTPException(status_code=404, detail="Member not found in your gym.")

    result = generate_workout_plan(
        goal=payload.goal,
        experience_level=payload.experience_level,
        days_per_week=payload.days_per_week,
        equipment=payload.equipment,
    )
    wp = WorkoutPlan(
        gym_id=user.gym_id,
        member_id=payload.member_id,
        title=result["title"],
        goal=payload.goal,
        experience_level=payload.experience_level,
        days_per_week=payload.days_per_week,
        generator_source=result["generator_source"],
        plan_json=result,
    )
    db.add(wp)
    db.flush()
    record_audit(db, user, "ai.workout_generated", "workout_plan", wp.id, {"source": wp.generator_source})
    db.commit()
    return {"id": wp.id, **result}


@router.get("/workout-plans")
def list_workout_plans(user: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    rows = (
        db.query(WorkoutPlan)
        .filter(WorkoutPlan.gym_id == user.gym_id)
        .order_by(WorkoutPlan.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": r.id,
            "title": r.title,
            "goal": r.goal,
            "experience_level": r.experience_level,
            "days_per_week": r.days_per_week,
            "generator_source": r.generator_source,
            "plan": r.plan_json,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.post("/nutrition-plan")
def nutrition_plan(payload: NutritionRequest, _user: User = Depends(get_current_user)):
    return calculate_nutrition_macros(**payload.model_dump())


@router.post("/retention-message")
def retention_message(
    payload: RetentionMessageRequest,
    user: User = Depends(require_roles(*STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    from datetime import datetime, timezone

    m = db.query(Member).filter(Member.id == payload.member_id, Member.gym_id == user.gym_id).first()
    if m is None:
        raise HTTPException(status_code=404, detail="Member not found in your gym.")
    now = datetime.now(timezone.utc)
    if m.last_visit_at:
        lv = m.last_visit_at.replace(tzinfo=timezone.utc) if m.last_visit_at.tzinfo is None else m.last_visit_at
        days_inactive = max(0, (now - lv).days)
    else:
        days_inactive = 30
    tier = m.churn_risk_tier or "medium"
    return {
        "member_id": m.id,
        "member_name": m.full_name,
        "churn_risk_tier": tier,
        **generate_retention_message(m.full_name, tier, days_inactive),
    }


@router.post("/churn-predict")
def churn_predict(
    payload: ChurnPredictRequest,
    user: User = Depends(require_roles(*STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    try:
        pred = predict_churn(
            tenure_months=payload.tenure_months,
            monthly_fee=payload.monthly_fee,
            visits_last_30d=payload.visits_last_30d,
            days_since_last_visit=payload.days_since_last_visit,
            pt_sessions_used=payload.pt_sessions_used,
            complaints_count=payload.complaints_count,
            auto_renew=payload.auto_renew,
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    if payload.member_id:
        m = db.query(Member).filter(Member.id == payload.member_id, Member.gym_id == user.gym_id).first()
        if m is None:
            raise HTTPException(status_code=404, detail="Member not found in your gym.")
        m.churn_probability = pred["churn_probability"]
        m.churn_risk_tier = pred["churn_risk_tier"]
        db.commit()
    return pred


@router.get("/model-metrics")
def model_metrics(_user: User = Depends(require_roles(*STAFF_ROLES))):
    return load_model_metrics()