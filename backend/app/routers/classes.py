"""Group class scheduling, bookings, and automatic waitlist promotion."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ClassBooking, ClassSession, Member, User
from app.schemas import BookClassRequest, ClassCreate, ClassOut
from app.security import STAFF_ROLES, record_audit, require_roles
from app.services.automations import create_notification_idempotent

router = APIRouter(prefix="/api/v1/classes", tags=["Classes"])


def _serialize(session: ClassSession, bookings: list[ClassBooking], member_names: dict[str, str]) -> ClassOut:
    confirmed = [b for b in bookings if b.status == "confirmed"]
    waitlisted = [b for b in bookings if b.status == "waitlisted"]
    return ClassOut(
        id=session.id,
        gym_id=session.gym_id,
        title=session.title,
        category=session.category,
        instructor_name=session.instructor_name,
        room=session.room,
        starts_at=session.starts_at,
        duration_minutes=session.duration_minutes,
        capacity=session.capacity,
        confirmed_count=len(confirmed),
        waitlisted_count=len(waitlisted),
        bookings=[
            {
                "id": b.id,
                "member_id": b.member_id,
                "member_name": member_names.get(b.member_id, "Unknown"),
                "status": b.status,
                "created_at": b.created_at.isoformat(),
            }
            for b in sorted(bookings, key=lambda x: x.created_at)
            if b.status != "cancelled"
        ],
    )


@router.get("", response_model=list[ClassOut])
def list_classes(user: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    sessions = (
        db.query(ClassSession)
        .filter(ClassSession.gym_id == user.gym_id)
        .order_by(ClassSession.starts_at.asc())
        .all()
    )
    all_bookings = db.query(ClassBooking).filter(ClassBooking.gym_id == user.gym_id).all()
    by_class: dict[str, list[ClassBooking]] = {}
    for b in all_bookings:
        by_class.setdefault(b.class_id, []).append(b)
    member_names = {
        m.id: m.full_name for m in db.query(Member).filter(Member.gym_id == user.gym_id).all()
    }
    return [_serialize(s, by_class.get(s.id, []), member_names) for s in sessions]


@router.post("", response_model=ClassOut, status_code=status.HTTP_201_CREATED)
def create_class(
    payload: ClassCreate,
    user: User = Depends(require_roles("owner", "admin", "trainer")),
    db: Session = Depends(get_db),
):
    session = ClassSession(
        gym_id=user.gym_id,
        title=payload.title.strip(),
        category=payload.category.strip(),
        instructor_name=payload.instructor_name.strip(),
        room=payload.room.strip(),
        starts_at=payload.starts_at,
        duration_minutes=payload.duration_minutes,
        capacity=payload.capacity,
    )
    db.add(session)
    db.flush()
    record_audit(db, user, "class.created", "class_session", session.id, {"title": session.title})
    db.commit()
    db.refresh(session)
    return _serialize(session, [], {})


@router.post("/{class_id}/book", status_code=status.HTTP_201_CREATED)
def book_class(
    class_id: str,
    payload: BookClassRequest,
    user: User = Depends(require_roles(*STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    session = (
        db.query(ClassSession)
        .filter(ClassSession.id == class_id, ClassSession.gym_id == user.gym_id)
        .first()
    )
    if session is None:
        raise HTTPException(status_code=404, detail="Class session not found.")
    member = (
        db.query(Member)
        .filter(Member.id == payload.member_id, Member.gym_id == user.gym_id)
        .first()
    )
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found in your gym.")

    existing = (
        db.query(ClassBooking)
        .filter(ClassBooking.class_id == class_id, ClassBooking.member_id == member.id)
        .first()
    )
    if existing and existing.status in ("confirmed", "waitlisted"):
        raise HTTPException(status_code=409, detail=f"Member is already {existing.status} for this class.")

    confirmed_count = (
        db.query(ClassBooking)
        .filter(ClassBooking.class_id == class_id, ClassBooking.status == "confirmed")
        .count()
    )
    new_status = "confirmed" if confirmed_count < session.capacity else "waitlisted"
    if existing:
        existing.status = new_status
        booking = existing
    else:
        booking = ClassBooking(
            gym_id=user.gym_id, class_id=class_id, member_id=member.id, status=new_status
        )
        db.add(booking)
    db.commit()
    db.refresh(booking)
    return {"booking_id": booking.id, "class_id": class_id, "member_id": member.id, "status": booking.status}


@router.delete("/{class_id}/bookings/{booking_id}")
def cancel_booking(
    class_id: str,
    booking_id: str,
    user: User = Depends(require_roles(*STAFF_ROLES)),
    db: Session = Depends(get_db),
):
    booking = (
        db.query(ClassBooking)
        .filter(
            ClassBooking.id == booking_id,
            ClassBooking.class_id == class_id,
            ClassBooking.gym_id == user.gym_id,
        )
        .first()
    )
    if booking is None:
        raise HTTPException(status_code=404, detail="Booking not found.")
    was_confirmed = booking.status == "confirmed"
    booking.status = "cancelled"
    promoted_member_id: str | None = None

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
            promoted_member_id = next_waitlisted.member_id
            session = db.query(ClassSession).filter(ClassSession.id == class_id).first()
            member = db.query(Member).filter(Member.id == promoted_member_id).first()
            if session and member:
                create_notification_idempotent(
                    db=db,
                    gym_id=user.gym_id,
                    member_id=member.id,
                    category="waitlist_promoted",
                    title=f"Waitlist spot confirmed: {member.full_name}",
                    message=f"Promoted from waitlist into '{session.title}'.",
                    dedupe_key=f"waitlist:{class_id}:{member.id}:{datetime.now(timezone.utc).strftime('%Y-%m-%d-%H')}",
                    channel="in_app",
                )

    db.commit()
    return {"cancelled_booking_id": booking_id, "promoted_member_id": promoted_member_id}