from datetime import datetime, timedelta, timezone

from tests.helpers import register_tenant


def test_member_portal_self_service_and_rbac_isolation(client):
    gym_data, staff_hdr = register_tenant(client, "Pulse Club", "owner@pulse.com")
    slug = gym_data["gym"]["slug"]

    # Staff creates a class (capacity 1) and another member
    starts = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    cls = client.post(
        "/api/v1/classes",
        json={"title": "Power Yoga", "instructor_name": "Coach Maya", "starts_at": starts, "capacity": 1},
        headers=staff_hdr,
    ).json()
    other = client.post(
        "/api/v1/members",
        json={"full_name": "Other Member", "email": "other@pulse.com", "monthly_fee": 2000},
        headers=staff_hdr,
    ).json()

    # Attendee self-registers via gym_slug
    reg = client.post(
        "/api/v1/auth/register-member",
        json={
            "gym_slug": slug,
            "full_name": "Maya Attendee",
            "email": "maya@member.com",
            "goal": "fat_loss",
            "password": "MemberPass123!",
        },
    )
    assert reg.status_code == 201, reg.text
    member_token = reg.json()["access_token"]
    assert reg.json()["user"]["role"] == "member"
    assert reg.json()["user"]["member_id"] is not None
    mem_hdr = {"Authorization": f"Bearer {member_token}"}

    # Member can access /portal/me (no internal churn risk leaked)
    me = client.get("/api/v1/portal/me", headers=mem_hdr)
    assert me.status_code == 200
    assert "churn_probability" not in me.json()["member"]

    # Self check-in increments total_visits
    ci = client.post("/api/v1/portal/check-in", headers=mem_hdr)
    assert ci.status_code == 200
    assert ci.json()["total_visits"] == 1

    # Self book class -> confirmed, other member books -> waitlisted -> member cancels -> other promoted
    b = client.post(f"/api/v1/portal/classes/{cls['id']}/book", headers=mem_hdr)
    assert b.status_code == 201 and b.json()["status"] == "confirmed"
    cls_view = client.get("/api/v1/portal/classes", headers=mem_hdr).json()
    assert cls_view[0]["my_status"] == "confirmed"
    assert "bookings" not in cls_view[0]  # no other members' PII leaked

    client.post(f"/api/v1/classes/{cls['id']}/book", json={"member_id": other["id"]}, headers=staff_hdr)
    cancel = client.delete(f"/api/v1/portal/classes/{cls['id']}/bookings/{b.json()['booking_id']}", headers=mem_hdr)
    assert cancel.status_code == 200 and cancel.json()["waitlist_promoted"] is True

    # Self workout generation saved & scoped
    wp = client.post(
        "/api/v1/portal/workouts",
        json={"goal": "fat_loss", "experience_level": "beginner", "days_per_week": 3, "equipment": "dumbbells_only"},
        headers=mem_hdr,
    )
    assert wp.status_code == 201
    assert len(client.get("/api/v1/portal/workouts", headers=mem_hdr).json()) == 1

    # STRICT RBAC: member MUST be blocked (403) from ALL staff/owner endpoints!
    assert client.get("/api/v1/members", headers=mem_hdr).status_code == 403
    assert client.get("/api/v1/analytics/dashboard", headers=mem_hdr).status_code == 403
    assert client.get("/api/v1/payments", headers=mem_hdr).status_code == 403
    assert client.get("/api/v1/classes", headers=mem_hdr).status_code == 403
    assert client.get("/api/v1/automations/runs", headers=mem_hdr).status_code == 403
    assert client.post("/api/v1/automations/jobs/churn-risk-scan", headers=mem_hdr).status_code == 403
    assert client.get("/api/v1/ai/model-metrics", headers=mem_hdr).status_code == 403
    assert client.post("/api/v1/plans", json={"name": "Hack", "price": 1, "duration_days": 30}, headers=mem_hdr).status_code == 403

    # Staff cannot use /portal/me unless linked as a member
    assert client.get("/api/v1/portal/me", headers=staff_hdr).status_code == 403