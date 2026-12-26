"""Automation job runners & deduplicated notification center."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AutomationJobRun, Notification, User
from app.schemas import AutomationRunOut, NotificationOut
from app.security import STAFF_ROLES, require_roles
from app.services.automations import run_churn_risk_scan, run_renewal_reminders

router = APIRouter(prefix="/api/v1/automations", tags=["Automations & Notifications"])


@router.post("/jobs/renewal-reminders", response_model=AutomationRunOut)
def trigger_renewal_reminders(
    days_ahead: int = 7,
    user: User = Depends(require_roles("owner", "admin", "staff")),
    db: Session = Depends(get_db),
):
    if days_ahead < 1 or days_ahead > 60:
        raise HTTPException(status_code=400, detail="days_ahead must be between 1 and 60.")
    run = run_renewal_reminders(db, user.gym_id, days_ahead=days_ahead)
    return AutomationRunOut.model_validate(run)


@router.post("/jobs/churn-risk-scan", response_model=AutomationRunOut)
def trigger_churn_scan(
    user: User = Depends(require_roles("owner", "admin", "staff")),
    db: Session = Depends(get_db),
):
    run = run_churn_risk_scan(db, user.gym_id)
    return AutomationRunOut.model_validate(run)


@router.get("/runs", response_model=list[AutomationRunOut])
def list_runs(user: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    rows = (
        db.query(AutomationJobRun)
        .filter(AutomationJobRun.gym_id == user.gym_id)
        .order_by(AutomationJobRun.started_at.desc())
        .limit(30)
        .all()
    )
    return [AutomationRunOut.model_validate(r) for r in rows]


@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(user: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter(Notification.gym_id == user.gym_id)
        .order_by(Notification.created_at.desc())
        .limit(50)
        .all()
    )
    return [NotificationOut.model_validate(r) for r in rows]


@router.patch("/notifications/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: str,
    user: User = Depends(require_roles(*STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    n = (
        db.query(Notification)
        .filter(Notification.id == notification_id, Notification.gym_id == user.gym_id)
        .first()
    )
    if n is None:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    db.refresh(n)
    return NotificationOut.model_validate(n)


@router.post("/notifications/read-all")
def mark_all_read(user: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    updated = (
        db.query(Notification)
        .filter(Notification.gym_id == user.gym_id, Notification.is_read.is_(False))
        .update({"is_read": True})
    )
    db.commit()
    return {"marked_read": updated}