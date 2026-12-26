"""Members CRUD, search, attendance check-in & churn scoring (tenant-isolated)."""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import AttendanceLog, Member, MembershipPlan, User
from app.schemas import CheckInRequest, MemberCreate, MemberOut, MemberUpdate
from app.security import STAFF_ROLES, record_audit, require_roles
from app.services.ml_churn import predict_churn

router = APIRouter(prefix="/api/v1/members", tags=["Members"])


def _to_out(m: Member, plan_map: dict[str, str]) -> MemberOut:
    return MemberOut(
        id=m.id,
        gym_id=m.gym_id,
        plan_id=m.plan_id,
        plan_name=plan_map.get(m.plan_id) if m.plan_id else None,
        full_name=m.full_name,
        email=m.email,
        phone=m.phone,
        age=m.age,
        goal=m.goal,
        status=m.status,
        joined_at=m.joined_at,
        membership_expires_at=m.membership_expires_at,
        monthly_fee=float(m.monthly_fee or 0),
        total_visits=m.total_visits,
        last_visit_at=m.last_visit_at,
        pt_sessions_used=m.pt_sessions_used,
        complaints_count=m.complaints_count,
        churn_probability=m.churn_probability,
        churn_risk_tier=m.churn_risk_tier,
    )


@router.get("", response_model=list[MemberOut])
def list_members(
    search: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    risk_tier: str | None = Query(default=None),
    user: User = Depends(require_roles(*STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    q = db.query(Member).filter(Member.gym_id == user.gym_id)
    if search:
        pat = f"%{search.strip()}%"
        q = q.filter(or_(Member.full_name.ilike(pat), Member.email.ilike(pat), Member.phone.ilike(pat)))
    if status_filter:
        q = q.filter(Member.status == status_filter)
    if risk_tier:
        q = q.filter(Member.churn_risk_tier == risk_tier)
    members = q.order_by(Member.created_at.desc()).all()
    plan_map = {
        p.id: p.name
        for p in db.query(MembershipPlan).filter(MembershipPlan.gym_id == user.gym_id).all()
    }
    return [_to_out(m, plan_map) for m in members]


@router.get("/{member_id}", response_model=MemberOut)
def get_member(member_id: str, user: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    m = db.query(Member).filter(Member.id == member_id, Member.gym_id == user.gym_id).first()
    if m is None:
        raise HTTPException(status_code=404, detail="Member not found.")
    plan_map = {
        p.id: p.name
        for p in db.query(MembershipPlan).filter(MembershipPlan.gym_id == user.gym_id).all()
    }
    return _to_out(m, plan_map)


@router.post("", response_model=MemberOut, status_code=status.HTTP_201_CREATED)
def create_member(
    payload: MemberCreate,
    user: User = Depends(require_roles("owner", "admin", "staff", "trainer")),
    db: Session = Depends(get_db),
):
    email = payload.email.lower()
    if db.query(Member).filter(Member.gym_id == user.gym_id, Member.email == email).first():
        raise HTTPException(status_code=409, detail="Member with this email already exists in your gym.")

    monthly_fee = payload.monthly_fee or 0.0
    duration_days = 30
    plan_name_map: dict[str, str] = {}
    if payload.plan_id:
        plan = (
            db.query(MembershipPlan)
            .filter(MembershipPlan.id == payload.plan_id, MembershipPlan.gym_id == user.gym_id)
            .first()
        )
        if plan is None:
            raise HTTPException(status_code=404, detail="Selected membership plan not found in your gym.")
        if payload.monthly_fee is None:
            monthly_fee = float(plan.price)
        duration_days = plan.duration_days
        plan_name_map[plan.id] = plan.name

    now = datetime.now(timezone.utc)
    member = Member(
        gym_id=user.gym_id,
        plan_id=payload.plan_id,
        full_name=payload.full_name.strip(),
        email=email,
        phone=payload.phone.strip(),
        age=payload.age,
        goal=payload.goal,
        status="active",
        joined_at=now,
        membership_expires_at=now + timedelta(days=duration_days),
        monthly_fee=monthly_fee,
        total_visits=0,
    )
    # Initial churn risk baseline from real ML model
    try:
        pred = predict_churn(0.2, monthly_fee, 4, 0, 0, 0, True)
        member.churn_probability = pred["churn_probability"]
        member.churn_risk_tier = pred["churn_risk_tier"]
    except FileNotFoundError:
        pass

    db.add(member)
    db.flush()
    record_audit(db, user, "member.created", "member", member.id, {"email": member.email})
    db.commit()
    db.refresh(member)
    return _to_out(member, plan_name_map)


@router.patch("/{member_id}", response_model=MemberOut)
def update_member(
    member_id: str,
    payload: MemberUpdate,
    user: User = Depends(require_roles("owner", "admin", "staff", "trainer")),
    db: Session = Depends(get_db),
):
    m = db.query(Member).filter(Member.id == member_id, Member.gym_id == user.gym_id).first()
    if m is None:
        raise HTTPException(status_code=404, detail="Member not found.")
    data = payload.model_dump(exclude_unset=True)
    if "plan_id" in data and data["plan_id"] is not None:
        plan = (
            db.query(MembershipPlan)
            .filter(MembershipPlan.id == data["plan_id"], MembershipPlan.gym_id == user.gym_id)
            .first()
        )
        if plan is None:
            raise HTTPException(status_code=404, detail="Membership plan not found in your gym.")
    for k, v in data.items():
        setattr(m, k, v)
    record_audit(db, user, "member.updated", "member", m.id, {"fields": list(data.keys())})
    db.commit()
    db.refresh(m)
    plan_map = {
        p.id: p.name
        for p in db.query(MembershipPlan).filter(MembershipPlan.gym_id == user.gym_id).all()
    }
    return _to_out(m, plan_map)


@router.delete("/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_member(
    member_id: str,
    user: User = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
):
    m = db.query(Member).filter(Member.id == member_id, Member.gym_id == user.gym_id).first()
    if m is None:
        raise HTTPException(status_code=404, detail="Member not found.")
    record_audit(db, user, "member.deleted", "member", m.id, {"email": m.email})
    db.delete(m)
    db.commit()


@router.post("/{member_id}/check-in")
def check_in_member(
    member_id: str,
    payload: CheckInRequest,
    user: User = Depends(require_roles(*STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    m = db.query(Member).filter(Member.id == member_id, Member.gym_id == user.gym_id).first()
    if m is None:
        raise HTTPException(status_code=404, detail="Member not found.")
    if m.status != "active":
        raise HTTPException(status_code=400, detail=f"Cannot check in member with status '{m.status}'.")

    now = datetime.now(timezone.utc)
    log = AttendanceLog(gym_id=user.gym_id, member_id=m.id, checked_in_at=now, source=payload.source)
    db.add(log)
    m.total_visits += 1
    m.last_visit_at = now
    record_audit(db, user, "member.checked_in", "member", m.id, {"source": payload.source})
    db.commit()
    return {
        "member_id": m.id,
        "full_name": m.full_name,
        "checked_in_at": now.isoformat(),
        "total_visits": m.total_visits,
        "source": payload.source,
    }