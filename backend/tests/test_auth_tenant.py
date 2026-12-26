from tests.helpers import register_tenant


def test_health_and_ready(client):
    assert client.get("/health").status_code == 200
    r = client.get("/ready")
    assert r.status_code == 200
    body = r.json()
    assert body["database_connected"] is True
    assert body["ml_model_loaded"] is True


def test_auth_login_and_rejection(client):
    register_tenant(client, "Alpha Gym", "alpha@test.com", "AlphaPass123!")

    # Unauthenticated protected route
    assert client.get("/api/v1/members").status_code == 401

    # Wrong password
    bad = client.post("/api/v1/auth/login", json={"email": "alpha@test.com", "password": "wrong"})
    assert bad.status_code == 401

    # Valid login
    ok = client.post("/api/v1/auth/login", json={"email": "alpha@test.com", "password": "AlphaPass123!"})
    assert ok.status_code == 200
    token = ok.json()["access_token"]
    me = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me.status_code == 200
    assert me.json()["gym"]["name"] == "Alpha Gym"

    # Duplicate email registration rejected
    dup = client.post(
        "/api/v1/auth/register",
        json={
            "gym_name": "Alpha Clone",
            "full_name": "Clone",
            "email": "alpha@test.com",
            "password": "Password123!",
        },
    )
    assert dup.status_code == 409


def test_strict_cross_tenant_isolation(client):
    _, hdr_a = register_tenant(client, "Gym A", "a@test.com")
    _, hdr_b = register_tenant(client, "Gym B", "b@test.com")

    # Tenant A creates a plan, member, and class
    plan_a = client.post(
        "/api/v1/plans",
        json={"name": "Secret A Plan", "price": 5000, "duration_days": 30},
        headers=hdr_a,
    ).json()
    member_a = client.post(
        "/api/v1/members",
        json={"full_name": "Alice A", "email": "alice@gyma.com", "plan_id": plan_a["id"]},
        headers=hdr_a,
    ).json()
    order_a = client.post(
        "/api/v1/payments/orders",
        json={"member_id": member_a["id"], "amount": 5000, "provider": "manual", "idempotency_key": "idem-a-1"},
        headers=hdr_a,
    ).json()

    # Tenant B MUST NOT see or modify Tenant A resources
    assert client.get("/api/v1/members", headers=hdr_b).json() == []
    assert client.get(f"/api/v1/members/{member_a['id']}", headers=hdr_b).status_code == 404
    assert client.patch(f"/api/v1/members/{member_a['id']}", json={"full_name": "Hacked"}, headers=hdr_b).status_code == 404
    assert client.delete(f"/api/v1/members/{member_a['id']}", headers=hdr_b).status_code == 404
    assert client.post(f"/api/v1/members/{member_a['id']}/check-in", json={"source": "front_desk"}, headers=hdr_b).status_code == 404
    assert client.patch(f"/api/v1/plans/{plan_a['id']}", json={"price": 1}, headers=hdr_b).status_code == 404
    assert client.delete(f"/api/v1/plans/{plan_a['id']}", headers=hdr_b).status_code == 404
    assert client.post(
        "/api/v1/members",
        json={"full_name": "CrossPlan", "email": "cp@gymb.com", "plan_id": plan_a["id"]},
        headers=hdr_b,
    ).status_code == 404
    assert client.post(
        "/api/v1/payments/verify",
        json={"payment_id": order_a["id"], "provider_payment_id": "steal_123"},
        headers=hdr_b,
    ).status_code == 404