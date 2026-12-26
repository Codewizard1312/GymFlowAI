"""Membership plans CRUD (strictly tenant-scoped)."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import MembershipPlan, User
from app.schemas import PlanCreate, PlanOut, PlanUpdate
from app.security import get_current_user, record_audit, require_roles

router = APIRouter(prefix="/api/v1/plans", tags=["Membership Plans"])


def _to_out(plan: MembershipPlan) -> PlanOut:
    return PlanOut(
        id=plan.id,
        gym_id=plan.gym_id,
        name=plan.name,
        price=float(plan.price),
        duration_days=plan.duration_days,
        description=plan.description,
        features=list(plan.features_json or []),
        is_active=plan.is_active,
    )


@router.get("", response_model=list[PlanOut])
def list_plans(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(MembershipPlan)
        .filter(MembershipPlan.gym_id == user.gym_id)
        .order_by(MembershipPlan.price.asc())
        .all()
    )
    return [_to_out(r) for r in rows]


@router.post("", response_model=PlanOut, status_code=status.HTTP_201_CREATED)
def create_plan(
    payload: PlanCreate,
    user: User = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
):
    plan = MembershipPlan(
        gym_id=user.gym_id,
        name=payload.name.strip(),
        price=payload.price,
        duration_days=payload.duration_days,
        description=payload.description.strip(),
        features_json=payload.features,
    )
    db.add(plan)
    db.flush()
    record_audit(db, user, "plan.created", "membership_plan", plan.id, {"name": plan.name})
    db.commit()
    db.refresh(plan)
    return _to_out(plan)


@router.patch("/{plan_id}", response_model=PlanOut)
def update_plan(
    plan_id: str,
    payload: PlanUpdate,
    user: User = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
):
    plan = (
        db.query(MembershipPlan)
        .filter(MembershipPlan.id == plan_id, MembershipPlan.gym_id == user.gym_id)
        .first()
    )
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found.")
    for field, val in payload.model_dump(exclude_unset=True).items():
        if field == "features":
            plan.features_json = val
        else:
            setattr(plan, field, val)
    record_audit(db, user, "plan.updated", "membership_plan", plan.id)
    db.commit()
    db.refresh(plan)
    return _to_out(plan)


@router.delete("/{plan_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_plan(
    plan_id: str,
    user: User = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
):
    plan = (
        db.query(MembershipPlan)
        .filter(MembershipPlan.id == plan_id, MembershipPlan.gym_id == user.gym_id)
        .first()
    )
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found.")
    record_audit(db, user, "plan.deleted", "membership_plan", plan.id)
    db.delete(plan)
    db.commit()