"""Tenant-scoped analytics endpoints derived strictly from persisted DB rows."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AuditLog, User
from app.security import STAFF_ROLES, require_roles
from app.services.analytics import compute_dashboard_summary

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


@router.get("/dashboard")
def dashboard_summary(user: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    return compute_dashboard_summary(db, user.gym_id)


@router.get("/audit-logs")
def list_audit_logs(user: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    rows = (
        db.query(AuditLog)
        .filter(AuditLog.gym_id == user.gym_id)
        .order_by(AuditLog.created_at.desc())
        .limit(50)
        .all()
    )
    return [
        {
            "id": r.id,
            "action": r.action,
            "entity_type": r.entity_type,
            "entity_id": r.entity_id,
            "metadata": r.metadata_json,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]