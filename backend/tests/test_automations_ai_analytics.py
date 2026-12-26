import io

from PIL import Image

from tests.helpers import register_tenant


def test_automations_prevent_duplicate_notifications(client):
    _, hdr = register_tenant(client, "Auto Gym", "auto@test.com")
    client.post("/api/v1/members", json={"full_name": "Risky", "email": "risky@test.com", "monthly_fee": 3000}, headers=hdr)
    # Trigger renewal reminders twice on the same day -> second run skips duplicates!
    r1 = client.post("/api/v1/automations/jobs/renewal-reminders?days_ahead=40", headers=hdr).json()
    r2 = client.post("/api/v1/automations/jobs/renewal-reminders?days_ahead=40", headers=hdr).json()
    assert r1["notifications_created"] == 1
    assert r2["notifications_created"] == 0
    assert r2["duplicates_skipped"] == 1

    notifs = client.get("/api/v1/automations/notifications", headers=hdr).json()
    assert len(notifs) == 1
    read = client.patch(f"/api/v1/automations/notifications/{notifs[0]['id']}/read", headers=hdr).json()
    assert read["is_read"] is True


def test_ml_ai_cv_and_analytics(client):
    _, hdr = register_tenant(client, "AI Gym", "ai@test.com")
    m = client.post("/api/v1/members", json={"full_name": "Athlete", "email": "ath@test.com", "monthly_fee": 2500}, headers=hdr).json()

    # ML churn metrics & prediction
    metrics = client.get("/api/v1/ai/model-metrics", headers=hdr).json()
    assert metrics["dataset"]["n_samples"] == 2500
    assert metrics["models_compared"][metrics["selected_model"]]["test_roc_auc"] > 0.75

    high = client.post(
        "/api/v1/ai/churn-predict",
        json={"member_id": m["id"], "tenure_months": 1, "monthly_fee": 4500, "visits_last_30d": 1, "days_since_last_visit": 40, "pt_sessions_used": 0, "complaints_count": 3, "auto_renew": False},
        headers=hdr,
    ).json()
    low = client.post(
        "/api/v1/ai/churn-predict",
        json={"tenure_months": 24, "monthly_fee": 1499, "visits_last_30d": 20, "days_since_last_visit": 1, "pt_sessions_used": 5, "complaints_count": 0, "auto_renew": True},
        headers=hdr,
    ).json()
    assert high["churn_probability"] > low["churn_probability"]

    # AI workout & nutrition
    wp = client.post(
        "/api/v1/ai/workout-plan",
        json={"member_id": m["id"], "goal": "strength", "experience_level": "intermediate", "days_per_week": 4, "equipment": "full_gym"},
        headers=hdr,
    ).json()
    assert len(wp["sessions"]) == 4
    assert wp["generator_source"] == "deterministic_engine"

    nut = client.post(
        "/api/v1/ai/nutrition-plan",
        json={"weight_kg": 75, "height_cm": 178, "age": 24, "sex": "male", "activity_level": "moderate", "goal": "fat_loss"},
        headers=hdr,
    ).json()
    assert nut["target_calories_kcal"] > 1500
    assert nut["macros"]["protein_g"] == 150

    # CV angle analysis (90 deg right angle)
    cv_res = client.post(
        "/api/v1/cv/analyze-angles",
        json={"exercise": "squat", "point_a": {"x": 0, "y": 1}, "point_b": {"x": 0, "y": 0}, "point_c": {"x": 1, "y": 0}, "previous_stage": "up"},
        headers=hdr,
    ).json()
    assert cv_res["joint_angle_deg"] == 90.0
    assert cv_res["stage"] == "down"

    # CV degenerate zero-length vector rejected
    bad_cv = client.post(
        "/api/v1/cv/analyze-angles",
        json={"exercise": "squat", "point_a": {"x": 1, "y": 1}, "point_b": {"x": 1, "y": 1}, "point_c": {"x": 2, "y": 2}},
        headers=hdr,
    )
    assert bad_cv.status_code == 400

    # CV image quality telemetry with real PNG bytes
    img = Image.new("RGB", (640, 480), color=(130, 130, 130))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    img_res = client.post(
        "/api/v1/cv/analyze-image",
        data={"exercise": "squat"},
        files={"file": ("frame.png", buf.read(), "image/png")},
        headers=hdr,
    )
    assert img_res.status_code == 200
    assert img_res.json()["width"] == 640

    # Analytics derived exactly from DB
    order = client.post("/api/v1/payments/orders", json={"member_id": m["id"], "amount": 2500, "provider": "manual", "idempotency_key": "an-pay-1"}, headers=hdr).json()
    client.post("/api/v1/payments/verify", json={"payment_id": order["id"], "provider_payment_id": "an_rcpt_1"}, headers=hdr)
    dash = client.get("/api/v1/analytics/dashboard", headers=hdr).json()
    assert dash["kpis"]["total_members"] == 1
    assert dash["kpis"]["mrr"] == 2500.0
    assert dash["kpis"]["total_revenue"] == 2500.0