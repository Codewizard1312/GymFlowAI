from datetime import datetime, timedelta, timezone

from tests.helpers import register_tenant


def test_members_checkin_and_class_waitlist_promotion(client):
    _, hdr = register_tenant(client, "Flow Club", "flow@test.com")
    plans = client.get("/api/v1/plans", headers=hdr).json()
    assert len(plans) == 1
    plan_id = plans[0]["id"]

    m1 = client.post("/api/v1/members", json={"full_name": "M One", "email": "m1@test.com", "plan_id": plan_id}, headers=hdr).json()
    m2 = client.post("/api/v1/members", json={"full_name": "M Two", "email": "m2@test.com", "plan_id": plan_id}, headers=hdr).json()

    # Duplicate email in same gym
    dup = client.post("/api/v1/members", json={"full_name": "M Dup", "email": "m1@test.com"}, headers=hdr)
    assert dup.status_code == 409

    # Check-in increments visits
    ci = client.post(f"/api/v1/members/{m1['id']}/check-in", json={"source": "qr_mobile"}, headers=hdr)
    assert ci.status_code == 200
    assert ci.json()["total_visits"] == 1

    # Class with capacity 1 -> first confirmed, second waitlisted -> cancel first -> second auto-promoted
    starts = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    cls = client.post(
        "/api/v1/classes",
        json={"title": "Spin Sprint", "instructor_name": "Coach Z", "starts_at": starts, "capacity": 1},
        headers=hdr,
    ).json()

    b1 = client.post(f"/api/v1/classes/{cls['id']}/book", json={"member_id": m1["id"]}, headers=hdr).json()
    assert b1["status"] == "confirmed"
    b2 = client.post(f"/api/v1/classes/{cls['id']}/book", json={"member_id": m2["id"]}, headers=hdr).json()
    assert b2["status"] == "waitlisted"

    cancel = client.delete(f"/api/v1/classes/{cls['id']}/bookings/{b1['booking_id']}", headers=hdr).json()
    assert cancel["promoted_member_id"] == m2["id"]

    notifs = client.get("/api/v1/automations/notifications", headers=hdr).json()
    assert any(n["category"] == "waitlist_promoted" and n["member_id"] == m2["id"] for n in notifs)