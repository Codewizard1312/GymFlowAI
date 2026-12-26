"""Idempotent automation jobs with deduplication keys (prevents duplicate notifications)."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models import AutomationJobRun, Member, Notification
from app.services.ml_churn import predict_churn


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def create_notification_idempotent(
    db: Session,
    gym_id: str,
    member_id: str | None,
    category: str,
    title: str,
    message: str,
    dedupe_key: str,
    channel: str = "in_app",
) -> bool:
    exists = (
        db.query(Notification.id)
        .filter(Notification.gym_id == gym_id, Notification.dedupe_key == dedupe_key)
        .first()
    )
    if exists is not None:
        return False

    settings = get_settings()
    if channel == "in_app":
        delivery = "sent"
    elif (channel == "email" and settings.resend_api_key) or (
        channel == "whatsapp" and settings.twilio_account_sid and settings.twilio_auth_token
    ):
        delivery = "queued"
    else:
        delivery = "skipped_no_provider"

    db.add(
        Notification(
            gym_id=gym_id,
            member_id=member_id,
            channel=channel,
            category=category,
            title=title,
            message=message,
            dedupe_key=dedupe_key,
            delivery_status=delivery,
        )
    )
    db.flush()
    return True


def run_renewal_reminders(db: Session, gym_id: str, days_ahead: int = 7) -> AutomationJobRun:
    now = _utcnow()
    today_tag = now.strftime("%Y-%m-%d")
    cutoff = now + timedelta(days=days_ahead)

    run = AutomationJobRun(gym_id=gym_id, job_name="renewal_reminders", status="running", started_at=now)
    db.add(run)
    db.flush()

    try:
        members = (
            db.query(Member)
            .filter(
                Member.gym_id == gym_id,
                Member.status == "active",
                Member.membership_expires_at.is_not(None),
                Member.membership_expires_at <= cutoff,
            )
            .all()
        )
        created = skipped = 0
        for m in members:
            exp = m.membership_expires_at
            if exp is not None and exp.tzinfo is None:
                exp = exp.replace(tzinfo=timezone.utc)
            days_left = max(0, (exp - now).days) if exp else 0
            ok = create_notification_idempotent(
                db=db,
                gym_id=gym_id,
                member_id=m.id,
                category="renewal_reminder",
                title=f"Renewal due in {days_left} day(s): {m.full_name}",
                message=f"{m.full_name}'s membership expires on {exp.strftime('%Y-%m-%d') if exp else 'soon'}.",
                dedupe_key=f"renewal:{m.id}:{today_tag}",
                channel="in_app",
            )
            if ok:
                created += 1
            else:
                skipped += 1

        run.status = "completed"
        run.items_scanned = len(members)
        run.notifications_created = created
        run.duplicates_skipped = skipped
        run.summary = f"Scanned {len(members)} expiring member(s); created {created}, skipped {skipped} duplicate(s)."
        run.finished_at = _utcnow()
        db.commit()
        db.refresh(run)
        return run
    except Exception as exc:
        run.status = "failed"
        run.error_message = str(exc)
        run.finished_at = _utcnow()
        db.commit()
        raise


def run_churn_risk_scan(db: Session, gym_id: str) -> AutomationJobRun:
    now = _utcnow()
    today_tag = now.strftime("%Y-%m-%d")

    run = AutomationJobRun(gym_id=gym_id, job_name="churn_risk_scan", status="running", started_at=now)
    db.add(run)
    db.flush()

    try:
        members = db.query(Member).filter(Member.gym_id == gym_id, Member.status == "active").all()
        created = skipped = high_count = 0

        for m in members:
            joined = m.joined_at.replace(tzinfo=timezone.utc) if m.joined_at.tzinfo is None else m.joined_at
            tenure_months = max(0.2, (now - joined).days / 30.0)
            if m.last_visit_at is not None:
                lv = m.last_visit_at.replace(tzinfo=timezone.utc) if m.last_visit_at.tzinfo is None else m.last_visit_at
                days_since = max(0, (now - lv).days)
            else:
                days_since = 30
            visits_30d = min(30, max(0, int(round(m.total_visits / max(tenure_months, 1.0)))))

            pred = predict_churn(
                tenure_months=tenure_months,
                monthly_fee=float(m.monthly_fee or 0),
                visits_last_30d=visits_30d,
                days_since_last_visit=days_since,
                pt_sessions_used=m.pt_sessions_used,
                complaints_count=m.complaints_count,
                auto_renew=True,
            )
            m.churn_probability = pred["churn_probability"]
            m.churn_risk_tier = pred["churn_risk_tier"]

            if pred["churn_risk_tier"] == "high":
                high_count += 1
                ok = create_notification_idempotent(
                    db=db,
                    gym_id=gym_id,
                    member_id=m.id,
                    category="churn_alert",
                    title=f"High churn risk ({int(pred['churn_probability'] * 100)}%): {m.full_name}",
                    message=pred["recommended_action"],
                    dedupe_key=f"churn:{m.id}:{today_tag}",
                    channel="in_app",
                )
                if ok:
                    created += 1
                else:
                    skipped += 1

        run.status = "completed"
        run.items_scanned = len(members)
        run.notifications_created = created
        run.duplicates_skipped = skipped
        run.summary = (
            f"Scored {len(members)} active member(s); {high_count} high-risk, "
            f"{created} alert(s) created, {skipped} duplicate(s) skipped."
        )
        run.finished_at = _utcnow()
        db.commit()
        db.refresh(run)
        return run
    except Exception as exc:
        run.status = "failed"
        run.error_message = str(exc)
        run.finished_at = _utcnow()
        db.commit()
        raise