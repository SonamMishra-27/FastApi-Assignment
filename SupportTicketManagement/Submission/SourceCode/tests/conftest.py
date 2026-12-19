"""Shared fixtures. Tests run against an isolated IN-MEMORY SQLite database and a
separate log file, so the real application database/log are never touched."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# Must be set BEFORE the application modules are imported.
os.environ["SESSION_SECRET_KEY"] = "test-only-session-secret"
os.environ["DATABASE_URL"] = "sqlite://"                       # in-memory test database
os.environ["LOG_FILE"] = str(ROOT / "logs" / "pytest_application.log")
os.environ["CACHE_TTL_SECONDS"] = "60"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

import auth  # noqa: E402
import crud  # noqa: E402
from cache import ticket_cache  # noqa: E402
from database import Base, SessionLocal, engine  # noqa: E402
from main import app  # noqa: E402

PASSWORD = "Support@123"
ADMIN_EMAIL = "admin@example.com"
ADMIN_PASSWORD = "Admin@12345"

TICKET = {
    "title": "Unable to access email",
    "description": "The email application displays an access error.",
    "category": "Technical",
    "priority": "Medium",
}


@pytest.fixture(autouse=True)
def fresh_state():
    """Every test starts with empty tables, an empty cache and no dependency overrides."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    ticket_cache.clear()
    app.dependency_overrides.clear()
    yield
    app.dependency_overrides.clear()


def make_client() -> TestClient:
    # raise_server_exceptions=False: unexpected errors become real HTTP 500 responses,
    # exactly as a client would see them.
    return TestClient(app, raise_server_exceptions=False)


def register(client, name="Asha Rao", email="asha@example.com", password=PASSWORD):
    return client.post("/register", json={"name": name, "email": email, "password": password})


def login(client, email="asha@example.com", password=PASSWORD):
    return client.post("/login", json={"email": email, "password": password})


def create_ticket(client, **overrides):
    return client.post("/tickets", json={**TICKET, **overrides})


def seed_admin():
    with SessionLocal() as db:
        crud.create_user(db, "Support Admin", ADMIN_EMAIL, auth.hash_password(ADMIN_PASSWORD), role="admin")


@pytest.fixture
def client():
    """Anonymous client (no session)."""
    return make_client()


@pytest.fixture
def user_client():
    """Client logged in as the normal user Asha Rao (user id 1)."""
    c = make_client()
    assert register(c).status_code == 201
    assert login(c).status_code == 200
    return c


@pytest.fixture
def other_client(user_client):
    """Client logged in as a second normal user (Ben Iyer). Depends on user_client so Asha is id 1."""
    c = make_client()
    assert register(c, "Ben Iyer", "ben@example.com").status_code == 201
    assert login(c, "ben@example.com").status_code == 200
    return c


@pytest.fixture
def admin_client():
    seed_admin()
    c = make_client()
    assert login(c, ADMIN_EMAIL, ADMIN_PASSWORD).status_code == 200
    return c
