"""Authentication & multi-tenant gym onboarding endpoints."""

import re
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models import Gym, Member, MembershipPlan, User
from app.schemas import (
    AuthResponse,
    GymOut,
    GymUpdateRequest,
    LoginRequest,
    RegisterGymRequest,
    RegisterMemberRequest,
    UserOut,
)
from app.security import (
    create_access_token,
    get_current_user,
    hash_password,
    record_audit,
    require_roles,
    verify_password,
)
from app.services.payments import gateway_status

router = APIRouter(prefix="/api/v1/auth", tags=["Auth & Tenant"])


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "gym"
    return f"{base}-{secrets.token_hex(3)}"


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_gym(payload: RegisterGymRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    gym = Gym(name=payload.gym_name.strip(), slug=_slugify(payload.gym_name), city=payload.city.strip(), currency=payload.currency)
    db.add(gym)
    db.flush()

    user = User(
        gym_id=gym.id,
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="owner",
        is_active=True,
    )
    db.add(user)
    db.flush()

    # Starter default plan so new tenants can onboard members immediately
    db.add(
        MembershipPlan(
            gym_id=gym.id,
            name="Monthly Standard",
            price=1999.0,
            duration_days=30,
            description="Full gym floor access and group cardio classes.",
            features_json=["Gym Floor Access", "Locker Room", "2 Group Classes/Week"],
        )
    )
    record_audit(db, user, "gym.registered", "gym", gym.id, {"gym_name": gym.name})
    db.commit()
    db.refresh(gym)
    db.refresh(user)

    token = create_access_token(user)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user), gym=GymOut.model_validate(gym))


@router.post("/login", response_model=AuthResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.lower()
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
    gym = db.query(Gym).filter(Gym.id == user.gym_id).first()
    if gym is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Tenant gym not found.")
    token = create_access_token(user)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user), gym=GymOut.model_validate(gym))


@router.get("/me")
def me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    gym = db.query(Gym).filter(Gym.id == user.gym_id).first()
    s = get_settings()
    return {
        "user": UserOut.model_validate(user),
        "gym": GymOut.model_validate(gym) if gym else None,
        "integrations": {
            "openai_live": bool(s.openai_api_key),
            "razorpay_live": gateway_status()["razorpay_live_configured"],
            "email_resend_live": bool(s.resend_api_key),
            "whatsapp_twilio_live": bool(s.twilio_account_sid and s.twilio_auth_token),
        },
    }


@router.patch("/gym", response_model=GymOut)
def update_gym(
    payload: GymUpdateRequest,
    user: User = Depends(require_roles("owner", "admin")),
    db: Session = Depends(get_db),
):
    gym = db.query(Gym).filter(Gym.id == user.gym_id).first()
    if gym is None:
        raise HTTPException(status_code=404, detail="Gym not found.")
    if payload.name is not None:
        gym.name = payload.name.strip()
    if payload.city is not None:
        gym.city = payload.city.strip()
    if payload.currency is not None:
        gym.currency = payload.currency
    record_audit(db, user, "gym.updated", "gym", gym.id)
    db.commit()
    db.refresh(gym)
    return GymOut.model_validate(gym)

@router.get("/gyms/{gym_slug}", response_model=GymOut)
def get_public_gym_by_slug(gym_slug: str, db: Session = Depends(get_db)):
    gym = db.query(Gym).filter(Gym.slug == gym_slug.strip().lower()).first()
    if gym is None:
        raise HTTPException(status_code=404, detail="Gym not found. Verify the gym invite code/slug.")
    return GymOut.model_validate(gym)


@router.post("/register-member", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register_member(payload: RegisterMemberRequest, db: Session = Depends(get_db)):
    gym = db.query(Gym).filter(Gym.slug == payload.gym_slug.strip().lower()).first()
    if gym is None:
        raise HTTPException(status_code=404, detail="Gym not found. Verify the gym invite code/slug.")

    email = payload.email.lower()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    now = datetime.now(timezone.utc)
    member = db.query(Member).filter(Member.gym_id == gym.id, Member.email == email).first()
    if member is None:
        member = Member(
            gym_id=gym.id,
            full_name=payload.full_name.strip(),
            email=email,
            phone=payload.phone.strip(),
            goal=payload.goal,
            status="active",
            joined_at=now,
            membership_expires_at=now + timedelta(days=30),
            monthly_fee=0.0,
            total_visits=0,
        )
        db.add(member)
        db.flush()

    user = User(
        gym_id=gym.id,
        member_id=member.id,
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="member",
        is_active=True,
    )
    db.add(user)
    db.flush()
    record_audit(db, user, "member_user.registered", "member", member.id, {"email": email})
    db.commit()
    db.refresh(user)
    token = create_access_token(user)
    return AuthResponse(access_token=token, user=UserOut.model_validate(user), gym=GymOut.model_validate(gym))
