"""GymFlow AI — FastAPI application entrypoint."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.database import Base, SessionLocal, engine
from app.routers import (
    ai,
    analytics,
    auth,
    automations,
    classes,
    cv,
    health,
    members,
    payments,
    plans,
    portal,
)
from app.seed import seed_demo_data


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings = get_settings()
    settings.validate_production_safety()
    Base.metadata.create_all(bind=engine)
    if settings.auto_seed_demo and not settings.is_production:
        db = SessionLocal()
        try:
            seed_demo_data(db)
        finally:
            db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "Multi-tenant AI Gym Management SaaS API with RBAC/JWT auth, ML churn prediction, "
            "AI workout & nutrition coaching, computer vision form analysis, HMAC-verified payments, "
            "and idempotent retention automations."
        ),
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-Razorpay-Signature", "Idempotency-Key"],
    )

    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_request: Request, exc: Exception):
        detail = str(exc) if not settings.is_production else "Internal server error."
        return JSONResponse(status_code=500, content={"detail": detail})

    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(plans.router)
    app.include_router(portal.router)
    app.include_router(members.router)
    app.include_router(classes.router)
    app.include_router(payments.router)
    app.include_router(analytics.router)
    app.include_router(ai.router)
    app.include_router(cv.router)
    app.include_router(automations.router)
    return app


app = create_app()