"""Payment orders, idempotency, HMAC-SHA256 verification, and webhook handler."""

import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Gym, Member, MembershipPlan, Payment, User
from app.schemas import PaymentOrderCreate, PaymentOut, PaymentVerifyRequest
from app.security import STAFF_ROLES, record_audit, require_roles
from app.services.automations import create_notification_idempotent
from app.services.payments import (
    extend_expiry,
    gateway_status,
    generate_order_id,
    verify_razorpay_payment_signature,
    verify_razorpay_webhook_signature,
)

router = APIRouter(prefix="/api/v1/payments", tags=["Payments"])


def _to_out(p: Payment, member_map: dict[str, str]) -> PaymentOut:
    return PaymentOut(
        id=p.id,
        gym_id=p.gym_id,
        member_id=p.member_id,
        member_name=member_map.get(p.member_id),
        plan_id=p.plan_id,
        amount=float(p.amount),
        currency=p.currency,
        provider=p.provider,
        provider_order_id=p.provider_order_id,
        provider_payment_id=p.provider_payment_id,
        idempotency_key=p.idempotency_key,
        status=p.status,
        signature_verified=p.signature_verified,
        paid_at=p.paid_at,
        created_at=p.created_at,
    )


@router.get("/gateway-status")
def get_gateway_status(user: User = Depends(require_roles(*STAFF_ROLES))):
    return gateway_status()


@router.get("", response_model=list[PaymentOut])
def list_payments(user: User = Depends(require_roles(*STAFF_ROLES)), db: Session = Depends(get_db)):
    rows = (
        db.query(Payment)
        .filter(Payment.gym_id == user.gym_id)
        .order_by(Payment.created_at.desc())
        .all()
    )
    member_map = {
        m.id: m.full_name for m in db.query(Member).filter(Member.gym_id == user.gym_id).all()
    }
    return [_to_out(p, member_map) for p in rows]


@router.post("/orders", response_model=PaymentOut, status_code=status.HTTP_201_CREATED)
def create_payment_order(
    payload: PaymentOrderCreate,
    user: User = Depends(require_roles("owner", "admin", "staff")),
    db: Session = Depends(get_db),
):
    # Idempotency check: return existing order if same key already submitted
    existing = (
        db.query(Payment)
        .filter(Payment.gym_id == user.gym_id, Payment.idempotency_key == payload.idempotency_key)
        .first()
    )
    if existing:
        m = db.query(Member).filter(Member.id == existing.member_id).first()
        return _to_out(existing, {existing.member_id: m.full_name} if m else {})

    member = (
        db.query(Member)
        .filter(Member.id == payload.member_id, Member.gym_id == user.gym_id)
        .first()
    )
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found in your gym.")

    if payload.plan_id:
        plan = (
            db.query(MembershipPlan)
            .filter(MembershipPlan.id == payload.plan_id, MembershipPlan.gym_id == user.gym_id)
            .first()
        )
        if plan is None:
            raise HTTPException(status_code=404, detail="Membership plan not found in your gym.")

    gym = db.query(Gym).filter(Gym.id == user.gym_id).first()
    payment = Payment(
        gym_id=user.gym_id,
        member_id=member.id,
        plan_id=payload.plan_id,
        amount=payload.amount,
        currency=gym.currency if gym else "INR",
        provider=payload.provider,
        provider_order_id=generate_order_id(payload.provider),
        idempotency_key=payload.idempotency_key,
        status="pending",
        signature_verified=False,
    )
    db.add(payment)
    db.flush()
    record_audit(db, user, "payment.order_created", "payment", payment.id, {"amount": payload.amount, "provider": payload.provider})
    db.commit()
    db.refresh(payment)
    return _to_out(payment, {member.id: member.full_name})


@router.post("/verify", response_model=PaymentOut)
def verify_payment(
    payload: PaymentVerifyRequest,
    user: User = Depends(require_roles("owner", "admin", "staff")),
    db: Session = Depends(get_db),
):
    payment = (
        db.query(Payment)
        .filter(Payment.id == payload.payment_id, Payment.gym_id == user.gym_id)
        .first()
    )
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment order not found.")
    if payment.status == "paid":
        m = db.query(Member).filter(Member.id == payment.member_id).first()
        return _to_out(payment, {payment.member_id: m.full_name} if m else {})

    duplicate_pid = (
        db.query(Payment)
        .filter(Payment.provider_payment_id == payload.provider_payment_id, Payment.id != payment.id)
        .first()
    )
    if duplicate_pid:
        raise HTTPException(status_code=409, detail="provider_payment_id has already been used.")

    settings = get_settings()
    if payment.provider == "razorpay":
        if not settings.razorpay_key_secret:
            raise HTTPException(
                status_code=503,
                detail="RAZORPAY_KEY_SECRET is not configured. Live signature verification is credential-blocked.",
            )
        order_id = payload.provider_order_id or payment.provider_order_id or ""
        if not verify_razorpay_payment_signature(
            order_id, payload.provider_payment_id, payload.signature or "", settings.razorpay_key_secret
        ):
            raise HTTPException(status_code=400, detail="Invalid Razorpay payment signature.")
        payment.signature_verified = True
    else:
        # Manual desk receipt explicitly recorded as unverified gateway signature
        payment.signature_verified = False

    payment.provider_payment_id = payload.provider_payment_id
    payment.status = "paid"
    payment.paid_at = datetime.now(timezone.utc)

    member = db.query(Member).filter(Member.id == payment.member_id).first()
    if member:
        duration_days = 30
        if payment.plan_id:
            plan = db.query(MembershipPlan).filter(MembershipPlan.id == payment.plan_id).first()
            if plan:
                duration_days = plan.duration_days
                member.plan_id = plan.id
                member.monthly_fee = float(plan.price)
        member.membership_expires_at = extend_expiry(member.membership_expires_at, duration_days)
        member.status = "active"
        create_notification_idempotent(
            db=db,
            gym_id=user.gym_id,
            member_id=member.id,
            category="payment_receipt",
            title=f"Payment received: {payment.currency} {float(payment.amount):.2f}",
            message=f"{member.full_name} renewed ({payment.provider}). Ref: {payment.provider_payment_id}",
            dedupe_key=f"receipt:{payment.id}",
            channel="in_app",
        )

    record_audit(db, user, "payment.verified", "payment", payment.id, {"signature_verified": payment.signature_verified})
    db.commit()
    db.refresh(payment)
    return _to_out(payment, {member.id: member.full_name} if member else {})


@router.post("/webhook/razorpay")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: str = Header(default=""),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    if not settings.razorpay_webhook_secret:
        raise HTTPException(
            status_code=503,
            detail="RAZORPAY_WEBHOOK_SECRET is not configured on this server.",
        )
    raw_body = await request.body()
    if not verify_razorpay_webhook_signature(raw_body, x_razorpay_signature, settings.razorpay_webhook_secret):
        raise HTTPException(status_code=400, detail="Invalid webhook HMAC-SHA256 signature.")

    try:
        event = json.loads(raw_body.decode("utf-8"))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Malformed webhook JSON.") from exc

    if event.get("event") == "payment.captured":
        entity = event.get("payload", {}).get("payment", {}).get("entity", {})
        order_id = entity.get("order_id")
        rzp_payment_id = entity.get("id")
        if order_id and rzp_payment_id:
            payment = db.query(Payment).filter(Payment.provider_order_id == order_id).first()
            if payment and payment.status != "paid":
                payment.status = "paid"
                payment.provider_payment_id = rzp_payment_id
                payment.signature_verified = True
                payment.paid_at = datetime.now(timezone.utc)
                db.commit()
                return {"status": "processed", "payment_id": payment.id}
            return {"status": "already_processed_or_unknown_order"}

    return {"status": "ignored", "event": event.get("event")}