"""Application configuration via environment variables."""

import os
from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DB_PATH = Path('/tmp/gymflow.db') if os.environ.get('VERCEL') else BACKEND_DIR / 'gymflow.db'
ML_ARTIFACTS_DIR = BACKEND_DIR / "ml" / "artifacts"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "GymFlow AI API"
    app_version: str = "1.0.0"
    environment: str = "development"
    database_url: str = f"sqlite:///{DEFAULT_DB_PATH.as_posix()}"

    jwt_secret_key: str = "dev-only-insecure-secret-change-in-production-gymflow"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 720

    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # Optional external integrations (gracefully marked credential-blocked if unset)
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    razorpay_key_id: str = ""
    razorpay_key_secret: str = ""
    razorpay_webhook_secret: str = ""

    resend_api_key: str = ""
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_from_number: str = ""

    auto_seed_demo: bool = True

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment.lower() == "production"

    @field_validator("database_url")
    @classmethod
    def normalize_postgres_scheme(cls, value: str) -> str:
        # Render / Railway / Heroku sometimes provide postgres://
        if value.startswith("postgres://"):
            return "postgresql+psycopg2://" + value[len("postgres://") :]
        return value

    def validate_production_safety(self) -> None:
        if self.is_production:
            if (
                not self.jwt_secret_key
                or "dev-only-insecure" in self.jwt_secret_key
                or len(self.jwt_secret_key) < 32
            ):
                raise RuntimeError(
                    "JWT_SECRET_KEY must be set to a random value (>= 32 chars) in production."
                )
            if self.database_url.startswith("sqlite"):
                raise RuntimeError(
                    "SQLite is not permitted in production; configure PostgreSQL DATABASE_URL."
                )
            if "*" in self.cors_origin_list:
                raise RuntimeError("Wildcard CORS origins are forbidden in production.")


@lru_cache
def get_settings() -> Settings:
    return Settings()