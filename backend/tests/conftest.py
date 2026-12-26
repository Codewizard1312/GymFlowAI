"""Shared pytest fixtures with an isolated temporary SQLite database."""

import os
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ["ENVIRONMENT"] = "test"
os.environ["AUTO_SEED_DEMO"] = "false"
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-gymflow-ai-pytest-suite-12345"

from app.config import get_settings
from app.database import Base, get_db
from app.main import create_app


@pytest.fixture()
def client(tmp_path: Path):
    get_settings.cache_clear()
    db_file = tmp_path / "test_gymflow.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(engine, "connect")
    def _fk(dbapi_connection, _record):
        cur = dbapi_connection.cursor()
        cur.execute("PRAGMA foreign_keys=ON")
        cur.close()

    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    app = create_app()

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as tc:
        yield tc
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


def register_tenant(client: TestClient, gym_name: str, email: str, password: str = "StrongPass123!"):
    resp = client.post(
        "/api/v1/auth/register",
        json={
            "gym_name": gym_name,
            "city": "Bengaluru",
            "currency": "INR",
            "full_name": f"Owner of {gym_name}",
            "email": email,
            "password": password,
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    headers = {"Authorization": f"Bearer {data['access_token']}"}
    return data, headers