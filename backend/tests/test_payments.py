import hashlib
import hmac
import json

from app.config import get_settings
from tests.helpers import register_tenant


def test_payment_idempotency_and_manual_verify(client):
    _, hdr = register_tenant(client, "Pay Gym", "pay@test.com")
    m = client.post("/api/v1/members", json={"full_name": "Payer", "email": "payer@test.com", "monthly_fee": 2000}, headers=hdr).json()

    payload = {"member_id": m["id"], "amount": 2000, "provider": "manual", "idempotency_key": "idem-unique-001"}
    o1 = client.post("/api/v1/payments/orders", json=payload, headers=hdr)
    o2 = client.post("/api/v1/payments/orders", json=payload, headers=hdr)
    assert o1.status_code == 201 and o2.status_code == 201
    assert o1.json()["id"] == o2.json()["id"]

    v = client.post(
        "/api/v1/payments/verify",
        json={"payment_id": o1.json()["id"], "provider_payment_id": "desk_rcpt_100"},
        headers=hdr,
    )
    assert v.status_code == 200
    assert v.json()["status"] == "paid"
    assert v.json()["signature_verified"] is False


def test_razorpay_hmac_signature_and_webhook_verification(client, monkeypatch):
    monkeypatch.setenv("RAZORPAY_KEY_ID", "rzp_test_123")
    monkeypatch.setenv("RAZORPAY_KEY_SECRET", "top_secret_key")
    monkeypatch.setenv("RAZORPAY_WEBHOOK_SECRET", "wh_secret_456")
    get_settings.cache_clear()

    _, hdr = register_tenant(client, "RZP Gym", "rzp@test.com")
    m = client.post("/api/v1/members", json={"full_name": "RZP Member", "email": "rzpm@test.com"}, headers=hdr).json()
    order = client.post(
        "/api/v1/payments/orders",
        json={"member_id": m["id"], "amount": 2999, "provider": "razorpay", "idempotency_key": "rzp-key-1"},
        headers=hdr,
    ).json()

    # Invalid signature MUST fail
    bad = client.post(
        "/api/v1/payments/verify",
        json={"payment_id": order["id"], "provider_payment_id": "pay_fake", "signature": "deadbeef"},
        headers=hdr,
    )
    assert bad.status_code == 400

    # Valid HMAC-SHA256 signature succeeds
    valid_sig = hmac.new(
        b"top_secret_key",
        f"{order['provider_order_id']}|pay_real_1".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    good = client.post(
        "/api/v1/payments/verify",
        json={"payment_id": order["id"], "provider_payment_id": "pay_real_1", "signature": valid_sig},
        headers=hdr,
    )
    assert good.status_code == 200
    assert good.json()["signature_verified"] is True

    # Webhook signature check (bad rejected, valid accepted)
    body = json.dumps({"event": "payment.captured", "payload": {"payment": {"entity": {"order_id": order["provider_order_id"], "id": "pay_real_1"}}}}).encode("utf-8")
    assert client.post("/api/v1/payments/webhook/razorpay", content=body, headers={"X-Razorpay-Signature": "wrong"}).status_code == 400
    wh_sig = hmac.new(b"wh_secret_456", body, hashlib.sha256).hexdigest()
    wh_ok = client.post("/api/v1/payments/webhook/razorpay", content=body, headers={"X-Razorpay-Signature": wh_sig})
    assert wh_ok.status_code == 200
    get_settings.cache_clear()