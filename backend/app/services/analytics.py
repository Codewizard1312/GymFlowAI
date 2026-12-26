"""Database-derived analytics computations (zero hardcoded KPIs)."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models import (
    AttendanceLog,
    ClassBooking,
    ClassSession,
    Member,
    MembershipPlan,
    Notification,
    Payment,
)


def compute_dashboard_summary(db: Session, gym_id: str) -> dict:
    now = datetime.now(timezone.utc)
    thirty_days_ago = now - timedelta(days=30)
    seven_days_ago = now - timedelta(days=7)

    members = db.query(Member).filter(Member.gym_id == gym_id).all()
    total_members = len(members)
    active_members = [m for m in members if m.status == "active"]
    expired_members = [m for m in members if m.status == "expired"]
    cancelled_members = [m for m in members if m.status == "cancelled"]
    high_risk = [m for m in active_members if m.churn_risk_tier == "high"]

    mrr = round(sum(float(m.monthly_fee or 0) for m in active_members), 2)
    churn_rate = round((len(cancelled_members) / total_members) * 100.0, 2) if total_members > 0 else 0.0

    payments = db.query(Payment).filter(Payment.gym_id == gym_id, Payment.status == "paid").all()
    total_revenue = round(sum(float(p.amount) for p in payments), 2)
    revenue_30d = 0.0
    for p in payments:
        ts = p.paid_at or p.created_at
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if ts >= thirty_days_ago:
            revenue_30d += float(p.amount)
    revenue_30d = round(revenue_30d, 2)

    checkins = db.query(AttendanceLog).filter(AttendanceLog.gym_id == gym_id).all()
    checkins_7d = 0
    daily_buckets: dict[str, int] = {
        (now - timedelta(days=i)).strftime("%Y-%m-%d"): 0 for i in range(6, -1, -1)
    }
    for c in checkins:
        ts = c.checked_in_at
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        if ts >= seven_days_ago:
            checkins_7d += 1
        key = ts.strftime("%Y-%m-%d")
        if key in daily_buckets:
            daily_buckets[key] += 1

    plans = {p.id: p.name for p in db.query(MembershipPlan).filter(MembershipPlan.gym_id == gym_id).all()}
    plan_rev: dict[str, float] = {}
    for p in payments:
        label = plans.get(p.plan_id, "Custom / Other")
        plan_rev[label] = round(plan_rev.get(label, 0.0) + float(p.amount), 2)

    month_buckets: dict[str, float] = {}
    for offset in range(5, -1, -1):
        year, month = now.year, now.month - offset
        while month <= 0:
            month += 12
            year -= 1
        month_buckets[f"{year:04d}-{month:02d}"] = 0.0
    for p in payments:
        ts = p.paid_at or p.created_at
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        key = ts.strftime("%Y-%m")
        if key in month_buckets:
            month_buckets[key] = round(month_buckets[key] + float(p.amount), 2)

    classes = db.query(ClassSession).filter(ClassSession.gym_id == gym_id).all()
    total_capacity = sum(c.capacity for c in classes)
    confirmed_bookings = (
        db.query(ClassBooking)
        .filter(ClassBooking.gym_id == gym_id, ClassBooking.status == "confirmed")
        .count()
    )
    class_occupancy_pct = round((confirmed_bookings / total_capacity) * 100.0, 1) if total_capacity > 0 else 0.0

    unread_notifications = (
        db.query(Notification)
        .filter(Notification.gym_id == gym_id, Notification.is_read.is_(False))
        .count()
    )

    return {
        "kpis": {
            "total_members": total_members,
            "active_members": len(active_members),
            "expired_members": len(expired_members),
            "high_risk_members": len(high_risk),
            "mrr": mrr,
            "total_revenue": total_revenue,
            "revenue_30d": revenue_30d,
            "churn_rate_pct": churn_rate,
            "checkins_7d": checkins_7d,
            "class_occupancy_pct": class_occupancy_pct,
            "unread_notifications": unread_notifications,
        },
        "attendance_trend_7d": [{"date": k, "checkins": v} for k, v in daily_buckets.items()],
        "revenue_trend_6m": [{"month": k, "revenue": v} for k, v in month_buckets.items()],
        "revenue_by_plan": [{"plan": k, "revenue": v} for k, v in plan_rev.items()],
        "high_risk_preview": [
            {
                "id": m.id,
                "full_name": m.full_name,
                "email": m.email,
                "churn_probability": m.churn_probability,
                "churn_risk_tier": m.churn_risk_tier,
                "monthly_fee": float(m.monthly_fee or 0),
            }
            for m in sorted(high_risk, key=lambda x: x.churn_probability or 0.0, reverse=True)[:5]
        ],
    }