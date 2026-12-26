"""Health and readiness probes."""

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.services.ml_churn import MODEL_PATH
from app.services.payments import gateway_status

router = APIRouter(tags=["Health"])


@router.get("/health")
def health():
    s = get_settings()
    return {"status": "ok", "service": s.app_name, "version": s.app_version, "environment": s.environment}


@router.get("/ready")
def ready(response: Response, db: Session = Depends(get_db)):
    s = get_settings()
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False
    ml_ok = MODEL_PATH.exists()
    if not (db_ok and ml_ok):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return {
        "status": "ready" if (db_ok and ml_ok) else "degraded",
        "database_connected": db_ok,
        "ml_model_loaded": ml_ok,
        "integrations": {
            "openai_configured": bool(s.openai_api_key),
            "email_resend_configured": bool(s.resend_api_key),
            "whatsapp_twilio_configured": bool(s.twilio_account_sid and s.twilio_auth_token),
            "payments": gateway_status(),
        },
    }

@router.get("/")
def root():
    s = get_settings()
    return {
        "service": s.app_name,
        "version": s.app_version,
        "status": "ok",
        "docs_url": "/docs",
        "health_url": "/health",
        "ready_url": "/ready",
    }