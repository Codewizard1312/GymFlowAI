"""Member / Attendee self-service portal endpoints.

Strictly scoped to the authenticated member's own `gym_id` AND `member_id`.
Never exposes other members' PII, bookings, payments, workouts, or internal churn scores.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import (
    AttendanceLog,
    ClassBooking,
    ClassSession,
    Gym,
    Member,
    MembershipPlan,
    Notification,
    Payment,
    User,
    WorkoutPlan,
)
from app.schemas import WorkoutGenerateRequest
from app.security import get_current_user, record_audit
from app.services.ai_coach import generate_workout_plan
from app.services.automations import create_notification_idempotent

router = APIRouter(prefix="/api/v1/portal", tags=["Member Portal"])


def _require_linked_member(user: User, db: Session) -> Member:
    if user.role != "member" or not user.member_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This endpoint is for linked gym member accounts only.",
        )
    member = (
        db.query(Member)
        .filter(Member.id == user.member_id, Member.gym_id == user.gym_id)
        .first()
    )
    if member is None:
        raise HTTPException(status_code=404, detail="Linked member profile not found.")
    return member


@router.get("/me")
def portal_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    member = _require_linked_member(user, db)
    gym = db.query(Gym).filter(Gym.id == user.gym_id).first()
    plan = (
        db.query(MembershipPlan)
        .filter(MembershipPlan.id == member.plan_id, MembershipPlan.gym_id == user.gym_id)
        .first()
        if member.plan_id
        else None
    )
    recent_checkins = (
        db.query(AttendanceLog)
        .filter(AttendanceLog.gym_id == user.gym_id, AttendanceLog.member_id == member.id)
        .order_by(AttendanceLog.checked_in_at.desc())
        .limit(10)
        .all()
    )
    now = datetime.now(timezone.utc)
    days_left = None
    if member.membership_expires_at is not None:
        exp = (
            member.membership_expires_at.replace(tzinfo=timezone.utc)
            if member.membership_expires_at.tzinfo is None
            else member.membership_expires_at
        )
        days_left = max(0, (exp - now).days)

    return {
        "gym": {"id": gym.id, "name": gym.name, "slug": gym.slug, "city": gym.city, "currency": gym.currency} if gym else None,
        "member": {
            "id": member.id,
            "full_name": member.full_name,
            "email": member.email,
            "phone": member.phone,
            "goal": member.goal,
            "status": member.status,
            "plan_name": plan.name if plan else "No Active Plan",
            "membership_expires_at": member.membership_expires_at.isoformat() if member.membership_expires_at else None,
            "days_remaining": days_left,
            "total_visits": member.total_visits,
            "last_visit_at": member.last_visit_at.isoformat() if member.last_visit_at else None,
        },
        "recent_checkins": [
            {"id": c.id, "checked_in_at": c.checked_in_at.isoformat(), "source": c.source}
            for c in recent_checkins
        ],
    }


@router.post("/check-in")
def portal_self_checkin(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    member = _require_linked_member(user, db)
    if member.status != "active":
        raise HTTPException(status_code=400, detail=f"Membership is '{member.status}'. Please contact front desk.")
    now = datetime.now(timezone.utc)
    db.add(AttendanceLog(gym_id=user.gym_id, member_id=member.id, checked_in_at=now, source="qr_mobile"))
    member.total_visits += 1
    member.last_visit_at = now
    record_audit(db, user, "member.self_checked_in", "member", member.id, {"source": "qr_mobile"})
    db.commit()
    return {"checked_in_at": now.isoformat(), "total_visits": member.total_visits, "source": "qr_mobile"}


@router.get("/classes")
def portal_list_classes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    member = _require_linked_member(user, db)
    sessions = (
        db.query(ClassSession)
        .filter(ClassSession.gym_id == user.gym_id)
        .order_by(ClassSession.starts_at.asc())
        .all()
    )
    all_bookings = db.query(ClassBooking).filter(ClassBooking.gym_id == user.gym_id).all()
    out = []
    for s in sessions:
        sb = [b for b in all_bookings if b.class_id == s.id]
        confirmed_count = sum(1 for b in sb if b.status == "confirmed")
        waitlisted_count = sum(1 for b in sb if b.status == "waitlisted")
        mine = next((b for b in sb if b.member_id == member.id and b.status != "cancelled"), None)
        out.append(
            {
                "id": s.id,
                "title": s.title,
                "category": s.category,
                "instructor_name": s.instructor_name,
                "room": s.room,
                "starts_at": s.starts_at.isoformat(),
                "duration_minutes": s.duration_minutes,
                "capacity": s.capacity,
                "confirmed_count": confirmed_count,
                "waitlisted_count": waitlisted_count,
                "my_booking_id": mine.id if mine else None,
                "my_status": mine.status if mine else None,
            }
        )
    return out


@router.post("/classes/{class_id}/book", status_code=status.HTTP_201_CREATED)
def portal_book_class(class_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    member = _require_linked_member(user, db)
    session = db.query(ClassSession).filter(ClassSession.id == class_id, ClassSession.gym_id == user.gym_id).first()
    if session is None:
        raise HTTPException(status_code=404, detail="Class session not found.")

    existing = db.query(ClassBooking).filter(ClassBooking.class_id == class_id, ClassBooking.member_id == member.id).first()
    if existing and existing.status in ("confirmed", "waitlisted"):
        raise HTTPException(status_code=409, detail=f"You are already {existing.status} for this class.")

    confirmed_count = db.query(ClassBooking).filter(ClassBooking.class_id == class_id, ClassBooking.status == "confirmed").count()
    new_status = "confirmed" if confirmed_count < session.capacity else "waitlisted"
    if existing:
        existing.status = new_status
        booking = existing
    else:
        booking = ClassBooking(gym_id=user.gym_id, class_id=class_id, member_id=member.id, status=new_status)
        db.add(booking)
    db.commit()
    db.refresh(booking)
    return {"booking_id": booking.id, "class_id": class_id, "status": booking.status}


@router.delete("/classes/{class_id}/bookings/{booking_id}")
def portal_cancel_booking(
    class_id: str,
    booking_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    member = _require_linked_member(user, db)
    booking = (
        db.query(ClassBooking)
        .filter(
            ClassBooking.id == booking_id,
            ClassBooking.class_id == class_id,
            ClassBooking.gym_id == user.gym_id,
            ClassBooking.member_id == member.id,
        )
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found.")
    was_confirmed = booking.status == "confirmed"
    booking.status = "cancelled"
    promoted = False

    if was_confirmed:
        next_waitlisted = (
            db.query(ClassBooking)
            .filter(
                ClassBooking.class_id == class_id,
                ClassBooking.gym_id == user.gym_id,
                ClassBooking.status == "waitlisted",
            )
            .order_by(ClassBooking.created_at.asc())
            .first()
        )
        if next_waitlisted:
            next_waitlisted.status = "confirmed"
            promoted = True
            session = db.query(ClassSession).filter(ClassSession.id == class_id).first()
            if session:
                create_notification_idempotent(
                    db=db,
                    gym_id=user.gym_id,
                    member_id=next_waitlisted.member_id,
                    category="waitlist_promoted",
                    title=f"Spot confirmed for {session.title}",
                    message="A seat opened up and you have been moved off the waitlist!",
                    dedupe_key=f"waitlist:{class_id}:{next_waitlisted.member_id}:{datetime.now(timezone.utc).strftime('%Y-%m-%d-%H')}",
                    channel="in_app",
                )
    db.commit()
    return {"cancelled_booking_id": booking_id, "waitlist_promoted": promoted}


@router.get("/payments")
def portal_my_payments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    member = _require_linked_member(user, db)
    rows = (
        db.query(Payment)
        .filter(Payment.gym_id == user.gym_id, Payment.member_id == member.id)
        .order_by(Payment.created_at.desc())
        .all()
    )
    return [
        {
            "id": p.id,
            "amount": float(p.amount),
            "currency": p.currency,
            "provider": p.provider,
            "status": p.status,
            "signature_verified": p.signature_verified,
            "provider_payment_id": p.provider_payment_id,
            "paid_at": p.paid_at.isoformat() if p.paid_at else None,
            "created_at": p.created_at.isoformat(),
        }
        for p in rows
    ]


@router.get("/workouts")
def portal_my_workouts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    member = _require_linked_member(user, db)
    rows = (
        db.query(WorkoutPlan)
        .filter(WorkoutPlan.gym_id == user.gym_id, WorkoutPlan.member_id == member.id)
        .order_by(WorkoutPlan.created_at.desc())
        .limit(15)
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


@router.post("/workouts", status_code=status.HTTP_201_CREATED)
def portal_generate_workout(
    payload: WorkoutGenerateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    member = _require_linked_member(user, db)
    result = generate_workout_plan(
        goal=payload.goal,
        experience_level=payload.experience_level,
        days_per_week=payload.days_per_week,
        equipment=payload.equipment,
    )
    wp = WorkoutPlan(
        gym_id=user.gym_id,
        member_id=member.id,
        title=result["title"],
        goal=payload.goal,
        experience_level=payload.experience_level,
        days_per_week=payload.days_per_week,
        generator_source=result["generator_source"],
        plan_json=result,
    )
    db.add(wp)
    db.commit()
    return {"id": wp.id, **result}


@router.get("/notifications")
def portal_my_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    member = _require_linked_member(user, db)
    rows = (
        db.query(Notification)
        .filter(Notification.gym_id == user.gym_id, Notification.member_id == member.id)
        .order_by(Notification.created_at.desc())
        .limit(20)
        .all()
    )
    return [
        {
            "id": n.id,
            "category": n.category,
            "title": n.title,
            "message": n.message,
            "is_read": n.is_read,
            "created_at": n.created_at.isoformat(),
        }
        for n in rows
    ]
