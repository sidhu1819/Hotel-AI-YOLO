import os
import tempfile
from pathlib import Path

# Settings and the SQLAlchemy engine are created at import time, so choose the
# database before importing anything from `app`.
#   default            -> throwaway SQLite file (no services needed)
#   TEST_DATABASE_URL  -> e.g. a PostgreSQL service container in CI
_TEST_DATABASE_URL = os.environ.get("TEST_DATABASE_URL")
if _TEST_DATABASE_URL:
    os.environ["DATABASE_URL"] = _TEST_DATABASE_URL
else:
    _TMP_DIR = Path(tempfile.mkdtemp(prefix="hotel-ai-tests-"))
    os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{(_TMP_DIR / 'test.db').as_posix()}"
os.environ["SECRET_KEY"] = "test-secret"
os.environ["DETECTOR_API_KEY"] = "test-detector-key"
os.environ["SEED_TABLES"] = "8"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402

API = "/api/v1"
ADMIN_EMAIL = "admin@hotel.ai"
ADMIN_PASSWORD = "admin123"
STAFF_EMAIL = "staff@hotel.ai"
STAFF_PASSWORD = "staff123"
DETECTOR_KEY = "test-detector-key"


@pytest.fixture(scope="session")
def client():
    # Entering the context manager runs the lifespan: create_all + seed.
    with TestClient(app) as test_client:
        yield test_client


def _login(client: TestClient, email: str, password: str) -> str:
    response = client.post(
        f"{API}/auth/login", data={"username": email, "password": password}
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


@pytest.fixture(scope="session")
def admin_token(client: TestClient) -> str:
    return _login(client, ADMIN_EMAIL, ADMIN_PASSWORD)


@pytest.fixture(scope="session")
def staff_token(client: TestClient) -> str:
    return _login(client, STAFF_EMAIL, STAFF_PASSWORD)


@pytest.fixture(scope="session")
def admin_headers(admin_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {admin_token}"}


@pytest.fixture(scope="session")
def staff_headers(staff_token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {staff_token}"}


@pytest.fixture(scope="session")
def detector_headers() -> dict[str, str]:
    return {"X-API-Key": DETECTOR_KEY}
