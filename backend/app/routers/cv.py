"""Computer Vision biomechanical angle & frame quality endpoints."""

from typing import Literal

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import FormAnalysisLog, Member, User
from app.schemas import PoseAngleRequest
from app.security import get_current_user
from app.services.cv_pose import analyze_joint_angles, analyze_uploaded_image

router = APIRouter(prefix="/api/v1/cv", tags=["Computer Vision"])


@router.post("/analyze-angles")
def analyze_angles(
    payload: PoseAngleRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.member_id:
        m = db.query(Member).filter(Member.id == payload.member_id, Member.gym_id == user.gym_id).first()
        if m is None:
            raise HTTPException(status_code=404, detail="Member not found in your gym.")
    try:
        result = analyze_joint_angles(
            exercise=payload.exercise,
            point_a=(payload.point_a.x, payload.point_a.y),
            point_b=(payload.point_b.x, payload.point_b.y),
            point_c=(payload.point_c.x, payload.point_c.y),
            previous_stage=payload.previous_stage,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    log = FormAnalysisLog(
        gym_id=user.gym_id,
        member_id=payload.member_id,
        exercise=payload.exercise,
        mode="angle_metrics",
        joint_angle_deg=result["joint_angle_deg"],
        form_score=result["form_score"],
        feedback_json=result,
    )
    db.add(log)
    db.commit()
    return {"id": log.id, **result}


@router.post("/analyze-image")
async def analyze_image(
    exercise: Literal["squat", "pushup", "bicep_curl", "shoulder_press"] = Form("squat"),
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Only image uploads (PNG/JPEG/WebP) are supported.")
    data = await file.read()
    try:
        result = analyze_uploaded_image(exercise=exercise, image_bytes=data, content_type=file.content_type)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not inspect image: {exc}") from exc

    log = FormAnalysisLog(
        gym_id=user.gym_id,
        member_id=None,
        exercise=exercise,
        mode="image_quality",
        joint_angle_deg=None,
        form_score=result["form_score"],
        feedback_json=result,
    )
    db.add(log)
    db.commit()
    return {"id": log.id, **result}


@router.get("/history")
def cv_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(FormAnalysisLog)
        .filter(FormAnalysisLog.gym_id == user.gym_id)
        .order_by(FormAnalysisLog.created_at.desc())
        .limit(25)
        .all()
    )
    return [
        {
            "id": r.id,
            "exercise": r.exercise,
            "mode": r.mode,
            "joint_angle_deg": r.joint_angle_deg,
            "form_score": r.form_score,
            "feedback": r.feedback_json,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]