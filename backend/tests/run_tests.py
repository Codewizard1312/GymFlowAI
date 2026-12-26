"""Zero-dependency test runner executing the exact pytest test functions via stdlib."""

import os
import sys
import tempfile
import traceback
from pathlib import Path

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


class SimpleMonkeyPatch:
    def __init__(self):
        self._saved = {}

    def setenv(self, key: str, value: str):
        if key not in self._saved:
            self._saved[key] = os.environ.get(key)
        os.environ[key] = value

    def undo(self):
        for k, v in self._saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v


def make_client(tmp_dir: Path):
    get_settings.cache_clear()
    db_file = tmp_dir / "test_gymflow.db"
    engine = create_engine(f"sqlite:///{db_file.as_posix()}", connect_args={"check_same_thread": False}, future=True)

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
    return TestClient(app), engine


def main():
    from tests import (
        test_auth_tenant,
        test_automations_ai_analytics,
        test_core_crud,
        test_member_portal,
        test_payments,
    )

    cases = [
        ("test_health_and_ready", test_auth_tenant.test_health_and_ready, False),
        ("test_auth_login_and_rejection", test_auth_tenant.test_auth_login_and_rejection, False),
        ("test_strict_cross_tenant_isolation", test_auth_tenant.test_strict_cross_tenant_isolation, False),
        ("test_members_checkin_and_class_waitlist_promotion", test_core_crud.test_members_checkin_and_class_waitlist_promotion, False),
        ("test_payment_idempotency_and_manual_verify", test_payments.test_payment_idempotency_and_manual_verify, False),
        ("test_razorpay_hmac_signature_and_webhook_verification", test_payments.test_razorpay_hmac_signature_and_webhook_verification, True),
        ("test_automations_prevent_duplicate_notifications", test_automations_ai_analytics.test_automations_prevent_duplicate_notifications, False),
        ("test_ml_ai_cv_and_analytics", test_automations_ai_analytics.test_ml_ai_cv_and_analytics, False),
        ("test_member_portal_self_service_and_rbac_isolation", test_member_portal.test_member_portal_self_service_and_rbac_isolation, False),
    ]

    passed = 0
    failed = 0
    for name, fn, needs_mp in cases:
        mp = SimpleMonkeyPatch()
        with tempfile.TemporaryDirectory() as td:
            tc, engine = make_client(Path(td))
            try:
                with tc:
                    if needs_mp:
                        fn(tc, mp)
                    else:
                        fn(tc)
                print(f"[PASS] {name}")
                passed += 1
            except Exception:
                print(f"[FAIL] {name}")
                traceback.print_exc()
                failed += 1
            finally:
                mp.undo()
                Base.metadata.drop_all(bind=engine)
                engine.dispose()

    print(f"\nSUMMARY: {passed} passed, {failed} failed (total {len(cases)})")
    sys.exit(0 if failed == 0 else 1)


if __name__ == "__main__":
    main()