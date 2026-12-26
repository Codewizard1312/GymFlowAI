"""Payment gateway order handling & strict HMAC-SHA256 signature verification."""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone

from app.config import get_settings


def verify_razorpay_payment_signature(
    order_id: str, payment_id: str, signature: str, secret: str
) -> bool:
    if not secret or not order_id or not payment_id or not signature:
        return False
    payload = f"{order_id}|{payment_id}".encode("utf-8")
    expected = hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


def verify_razorpay_webhook_signature(raw_body: bytes, header_signature: str, secret: str) -> bool:
    if not secret or not header_signature:
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, header_signature)


def generate_order_id(provider: str) -> str:
    prefix = "order_rzp" if provider == "razorpay" else "order_man"
    return f"{prefix}_{secrets.token_hex(8)}"


def gateway_status() -> dict:
    settings = get_settings()
    razorpay_configured = bool(
        settings.razorpay_key_id and settings.razorpay_key_secret and settings.razorpay_webhook_secret
    )
    return {
        "razorpay_live_configured": razorpay_configured,
        "mode": "live_or_test_gateway" if razorpay_configured else "manual_and_signature_demo",
        "webhook_secret_configured": bool(settings.razorpay_webhook_secret),
    }


def extend_expiry(current_expiry: datetime | None, duration_days: int) -> datetime:
    now = datetime.now(timezone.utc)
    if current_expiry is not None:
        if current_expiry.tzinfo is None:
            current_expiry = current_expiry.replace(tzinfo=timezone.utc)
        base = max(current_expiry, now)
    else:
        base = now
    return base + timedelta(days=duration_days)