"""Explicit demo seeder creating two isolated tenant gyms for verification.

Demo credentials are ONLY for local development and clearly flagged as demo-only.
Never call auto-seed in production (blocked by `not settings.is_production`).
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models import (
    AttendanceLog,
    ClassBooking,
    ClassSession,
    Gym,
    Member,
    MembershipPlan,
    Payment,
    User,
)
from app.security import hash_password
from app.services.automations import run_churn_risk_scan, run_renewal_reminders


def seed_demo_data(db: Session) -> bool:
    if db.query(Gym).count() > 0:
        return False

    now = datetime.now(timezone.utc)

    # Tenant A: Apex Strength Club (demo owner login)
    gym_a = Gym(name="Apex Strength Club", slug="apex-strength-club", city="Bengaluru", currency="INR")
    db.add(gym_a)
    db.flush()

    owner_a = User(
        gym_id=gym_a.id,
        email="owner@gymflow.demo",
        full_name="Aarav Mehta",
        password_hash=hash_password("DemoPass123!"),
        role="owner",
    )
    db.add(owner_a)

    plan_basic = MembershipPlan(
        gym_id=gym_a.id,
        name="Essential Monthly",
        price=1499.0,
        duration_days=30,
        description="Full gym floor + cardio zone access.",
        features_json=["Gym Floor", "Cardio Zone", "Locker"],
    )
    plan_pro = MembershipPlan(
        gym_id=gym_a.id,
        name="Pro Unlimited",
        price=2999.0,
        duration_days=30,
        description="All classes, AI coaching, and sauna.",
        features_json=["Gym Floor", "Unlimited Classes", "AI Coach", "Sauna"],
    )
    plan_elite = MembershipPlan(
        gym_id=gym_a.id,
        name="Elite Quarterly",
        price=7999.0,
        duration_days=90,
        description="Quarterly commitment with 4 PT check-ins.",
        features_json=["Everything in Pro", "4 PT Sessions", "Form Review"],
    )
    db.add_all([plan_basic, plan_pro, plan_elite])
    db.flush()

    demo_members = [
        ("Riya Sharma", "riya@example.com", "+919811100001", 27, "fat_loss", plan_pro, "active", 180, 3, 52, 2, 0, 2),
        ("Kabir Nair", "kabir@example.com", "+919811100002", 31, "muscle_gain", plan_elite, "active", 320, 45, 24, 0, 2, 22),
        ("Ananya Iyer", "ananya@example.com", "+919811100003", 25, "strength", plan_pro, "active", 120, 1, 38, 3, 0, 1),
        ("Vikram Rao", "vikram@example.com", "+919811100004", 35, "general_fitness", plan_basic, "active", 95, 28, 6, 0, 1, 4),
        ("Sneha Kapoor", "sneha@example.com", "+919811100005", 29, "endurance", plan_pro, "active", 210, 2, 65, 1, 0, 5),
        ("Dev Malhotra", "dev@example.com", "+919811100006", 33, "fat_loss", plan_basic, "expired", 150, 62, 11, 0, 1, -10),
        ("Meera Joshi", "meera@example.com", "+919811100007", 24, "muscle_gain", plan_pro, "active", 90, 5, 26, 2, 0, 19),
        ("Arjun Verma", "arjun@example.com", "+919811100008", 28, "strength", plan_elite, "cancelled", 240, 80, 14, 0, 2, -25),
    ]
    created_members: list[Member] = []
    for name, email, phone, age, goal, plan, st, joined_ago, last_ago, visits, pt, complaints, exp_in in demo_members:
        m = Member(
            gym_id=gym_a.id,
            plan_id=plan.id,
            full_name=name,
            email=email,
            phone=phone,
            age=age,
            goal=goal,
            status=st,
            joined_at=now - timedelta(days=joined_ago),
            last_visit_at=now - timedelta(days=last_ago),
            membership_expires_at=now + timedelta(days=exp_in),
            monthly_fee=float(plan.price if plan.duration_days == 30 else round(float(plan.price) / 3.0, 2)),
            total_visits=visits,
            pt_sessions_used=pt,
            complaints_count=complaints,
        )
        db.add(m)
        created_members.append(m)
    db.flush()

    # Demo attendee login linked to Riya Sharma (Apex Strength Club)
    db.add(
        User(
            gym_id=gym_a.id,
            member_id=created_members[0].id,
            email="riya@example.com",
            full_name="Riya Sharma",
            password_hash=hash_password("MemberPass123!"),
            role="member",
        )
    )

    # Attendance over last 7 days
    for day_offset, count in [(6, 2), (5, 3), (4, 1), (3, 4), (2, 2), (1, 3), (0, 2)]:
        for i in range(count):
            member = created_members[(day_offset + i) % 5]
            db.add(
                AttendanceLog(
                    gym_id=gym_a.id,
                    member_id=member.id,
                    checked_in_at=now - timedelta(days=day_offset, hours=i + 1),
                    source="qr_mobile" if i % 2 == 0 else "front_desk",
                )
            )

    # Paid payment history across last 4 months
    for idx, m in enumerate(created_members[:6]):
        db.add(
            Payment(
                gym_id=gym_a.id,
                member_id=m.id,
                plan_id=m.plan_id,
                amount=float(m.monthly_fee or 1999.0),
                currency="INR",
                provider="manual",
                provider_order_id=f"order_seed_{idx}",
                provider_payment_id=f"pay_seed_{idx}",
                idempotency_key=f"seed-pay-{idx}",
                status="paid",
                signature_verified=False,
                paid_at=now - timedelta(days=idx * 18 + 2),
            )
        )

    # Group classes
    c1 = ClassSession(
        gym_id=gym_a.id,
        title="Morning HIIT Ignition",
        category="HIIT",
        instructor_name="Coach Rohan",
        room="Studio A",
        starts_at=now + timedelta(days=1, hours=2),
        duration_minutes=45,
        capacity=3,
    )
    c2 = ClassSession(
        gym_id=gym_a.id,
        title="Barbell Strength Lab",
        category="Strength",
        instructor_name="Coach Priya",
        room="Power Rack Zone",
        starts_at=now + timedelta(days=2, hours=5),
        duration_minutes=60,
        capacity=8,
    )
    db.add_all([c1, c2])
    db.flush()

    db.add_all(
        [
            ClassBooking(gym_id=gym_a.id, class_id=c1.id, member_id=created_members[0].id, status="confirmed"),
            ClassBooking(gym_id=gym_a.id, class_id=c1.id, member_id=created_members[2].id, status="confirmed"),
            ClassBooking(gym_id=gym_a.id, class_id=c1.id, member_id=created_members[4].id, status="confirmed"),
            ClassBooking(gym_id=gym_a.id, class_id=c1.id, member_id=created_members[6].id, status="waitlisted"),
            ClassBooking(gym_id=gym_a.id, class_id=c2.id, member_id=created_members[0].id, status="confirmed"),
        ]
    )

    # Tenant B: IronForge Studio (used to verify strict cross-tenant isolation)
    gym_b = Gym(name="IronForge Studio", slug="ironforge-studio", city="Mumbai", currency="INR")
    db.add(gym_b)
    db.flush()
    db.add(
        User(
            gym_id=gym_b.id,
            email="owner@ironforge.demo",
            full_name="Zoya Khan",
            password_hash=hash_password("DemoPass123!"),
            role="owner",
        )
    )
    db.add(
        Member(
            gym_id=gym_b.id,
            full_name="Private Tenant B Member",
            email="private@ironforge.demo",
            status="active",
            monthly_fee=3500.0,
            membership_expires_at=now + timedelta(days=20),
        )
    )
    db.commit()

    # Run initial idempotent scans for Tenant A so dashboard churn & notifications are live
    try:
        run_churn_risk_scan(db, gym_a.id)
        run_renewal_reminders(db, gym_a.id, days_ahead=7)
    except FileNotFoundError:
        pass
    return True