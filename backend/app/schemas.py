"""Pydantic v2 schemas for GymFlow AI API."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# --- Auth & Gym ---
class RegisterGymRequest(BaseModel):
    gym_name: str = Field(min_length=2, max_length=120)
    city: str = Field(default="", max_length=80)
    currency: Literal["INR", "USD", "EUR", "GBP"] = "INR"
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class GymOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    name: str
    slug: str
    city: str
    currency: str
    timezone: str


class GymUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    city: str | None = Field(default=None, max_length=80)
    currency: Literal["INR", "USD", "EUR", "GBP"] | None = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    gym_id: str
    member_id: str | None = None
    email: EmailStr
    full_name: str
    role: str
    is_active: bool


class RegisterMemberRequest(BaseModel):
    gym_slug: str = Field(min_length=2, max_length=140)
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(default="", max_length=32)
    goal: Literal["fat_loss", "muscle_gain", "strength", "endurance", "general_fitness"] = "general_fitness"
    password: str = Field(min_length=8, max_length=128)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    gym: GymOut


# --- Membership Plans ---
class PlanCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)
    price: float = Field(ge=0)
    duration_days: int = Field(gt=0, le=730)
    description: str = Field(default="", max_length=500)
    features: list[str] = Field(default_factory=list)


class PlanUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    price: float | None = Field(default=None, ge=0)
    duration_days: int | None = Field(default=None, gt=0, le=730)
    description: str | None = Field(default=None, max_length=500)
    features: list[str] | None = None
    is_active: bool | None = None


class PlanOut(BaseModel):
    id: str
    gym_id: str
    name: str
    price: float
    duration_days: int
    description: str
    features: list[str]
    is_active: bool


# --- Members ---
GoalType = Literal["fat_loss", "muscle_gain", "strength", "endurance", "general_fitness"]
MemberStatus = Literal["active", "expired", "frozen", "cancelled"]


class MemberCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    phone: str = Field(default="", max_length=32)
    age: int | None = Field(default=None, ge=12, le=100)
    goal: GoalType = "general_fitness"
    plan_id: str | None = None
    monthly_fee: float | None = Field(default=None, ge=0)


class MemberUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=32)
    age: int | None = Field(default=None, ge=12, le=100)
    goal: GoalType | None = None
    status: MemberStatus | None = None
    plan_id: str | None = None
    monthly_fee: float | None = Field(default=None, ge=0)
    complaints_count: int | None = Field(default=None, ge=0)
    pt_sessions_used: int | None = Field(default=None, ge=0)


class MemberOut(BaseModel):
    id: str
    gym_id: str
    plan_id: str | None
    plan_name: str | None = None
    full_name: str
    email: EmailStr
    phone: str
    age: int | None
    goal: str
    status: str
    joined_at: datetime
    membership_expires_at: datetime | None
    monthly_fee: float
    total_visits: int
    last_visit_at: datetime | None
    pt_sessions_used: int
    complaints_count: int
    churn_probability: float | None
    churn_risk_tier: str | None


class CheckInRequest(BaseModel):
    source: Literal["front_desk", "qr_mobile", "kiosk"] = "front_desk"


# --- Classes & Bookings ---
class ClassCreate(BaseModel):
    title: str = Field(min_length=2, max_length=120)
    category: str = Field(default="HIIT", max_length=50)
    instructor_name: str = Field(min_length=2, max_length=100)
    room: str = Field(default="Studio A", max_length=60)
    starts_at: datetime
    duration_minutes: int = Field(default=60, ge=15, le=180)
    capacity: int = Field(default=20, ge=1, le=200)


class ClassOut(BaseModel):
    id: str
    gym_id: str
    title: str
    category: str
    instructor_name: str
    room: str
    starts_at: datetime
    duration_minutes: int
    capacity: int
    confirmed_count: int
    waitlisted_count: int
    bookings: list[dict[str, Any]] = Field(default_factory=list)


class BookClassRequest(BaseModel):
    member_id: str


# --- Payments ---
class PaymentOrderCreate(BaseModel):
    member_id: str
    plan_id: str | None = None
    amount: float = Field(gt=0)
    provider: Literal["manual", "razorpay"] = "manual"
    idempotency_key: str = Field(min_length=6, max_length=120)


class PaymentVerifyRequest(BaseModel):
    payment_id: str
    provider_order_id: str | None = None
    provider_payment_id: str = Field(min_length=3, max_length=120)
    signature: str | None = None


class PaymentOut(BaseModel):
    id: str
    gym_id: str
    member_id: str
    member_name: str | None = None
    plan_id: str | None
    amount: float
    currency: str
    provider: str
    provider_order_id: str | None
    provider_payment_id: str | None
    idempotency_key: str
    status: str
    signature_verified: bool
    paid_at: datetime | None
    created_at: datetime


# --- AI / ML / CV ---
class WorkoutGenerateRequest(BaseModel):
    member_id: str | None = None
    goal: GoalType = "fat_loss"
    experience_level: Literal["beginner", "intermediate", "advanced"] = "intermediate"
    days_per_week: int = Field(default=4, ge=2, le=6)
    equipment: Literal["full_gym", "dumbbells_only", "bodyweight"] = "full_gym"


class NutritionRequest(BaseModel):
    weight_kg: float = Field(gt=30, le=250)
    height_cm: float = Field(gt=120, le=230)
    age: int = Field(ge=12, le=100)
    sex: Literal["male", "female"] = "male"
    activity_level: Literal["sedentary", "light", "moderate", "high"] = "moderate"
    goal: Literal["fat_loss", "maintenance", "muscle_gain"] = "fat_loss"


class ChurnPredictRequest(BaseModel):
    member_id: str | None = None
    tenure_months: float = Field(ge=0, le=120)
    monthly_fee: float = Field(ge=0, le=50000)
    visits_last_30d: int = Field(ge=0, le=60)
    days_since_last_visit: int = Field(ge=0, le=365)
    pt_sessions_used: int = Field(ge=0, le=100)
    complaints_count: int = Field(ge=0, le=20)
    auto_renew: bool = True


class RetentionMessageRequest(BaseModel):
    member_id: str


class Point2D(BaseModel):
    x: float
    y: float


class PoseAngleRequest(BaseModel):
    member_id: str | None = None
    exercise: Literal["squat", "pushup", "bicep_curl", "shoulder_press"]
    point_a: Point2D
    point_b: Point2D
    point_c: Point2D
    previous_stage: Literal["up", "down", "neutral"] = "up"


# --- Notifications & Automations ---
class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    gym_id: str
    member_id: str | None
    channel: str
    category: str
    title: str
    message: str
    dedupe_key: str
    is_read: bool
    delivery_status: str
    created_at: datetime


class AutomationRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    gym_id: str
    job_name: str
    status: str
    items_scanned: int
    notifications_created: int
    duplicates_skipped: int
    summary: str
    error_message: str | None
    started_at: datetime
    finished_at: datetime | None