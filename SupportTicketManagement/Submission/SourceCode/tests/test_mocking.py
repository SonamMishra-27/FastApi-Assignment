"""MagicMock tests. The real TicketRepository (database layer) and the session-based
authentication dependency are REPLACED via app.dependency_overrides, so the endpoint
code is tested in isolation from the database. The whole app is NOT mocked."""
import logging
from datetime import datetime
from unittest.mock import MagicMock

import pytest
from sqlalchemy.exc import OperationalError

import auth
from conftest import TICKET, login, make_client, register
from crud import TicketRepository, get_ticket_repository
from database import get_db
from main import app

CREATED = datetime(2026, 12, 16, 10, 30, 0)


def make_ticket_mock(ticket_id=1, user_id=1, **overrides):
    """A MagicMock standing in for a SupportTicket ORM row (sample ticket data)."""
    ticket = MagicMock(name="SupportTicket")
    values = dict(id=ticket_id, title=TICKET["title"], description=TICKET["description"],
                  category="Technical", priority="Medium", status="Open", user_id=user_id,
                  created_at=CREATED, updated_at=CREATED)
    values.update(overrides)
    for key, value in values.items():
        setattr(ticket, key, value)
    return ticket


@pytest.fixture
def mock_user():
    """Replaces the session-authentication dependency with a mocked logged-in user (id=1)."""
    user = MagicMock(name="User")
    user.id, user.name, user.role, user.is_active = 1, "Asha Rao", "user", True
    app.dependency_overrides[auth.get_current_user] = lambda: user
    return user


@pytest.fixture
def mock_repo(mock_user):
    """Replaces the real TicketRepository dependency with a MagicMock."""
    repo = MagicMock(spec=TicketRepository, name="MockTicketRepository")
    app.dependency_overrides[get_ticket_repository] = lambda: repo
    return repo


@pytest.fixture
def api():
    return make_client()


# ---------------------------------------------------------------- Test 1 - mock GET success
def test_mock_1_get_ticket_success(api, mock_repo):
    """Scenario: Mock Test 1 - GET /tickets/1 success
    Mock: MagicMock(spec=TicketRepository); get_ticket.return_value = sample ticket; installed with dependency_overrides[get_ticket_repository]
    Behaviour: endpoint reads the ticket from the mocked repository instead of the database
    Assert: HTTP 200, returned JSON equals the sample ticket, get_ticket called once with 1"""
    mock_repo.get_ticket.return_value = make_ticket_mock()
    response = api.get("/tickets/1")
    assert response.status_code == 200
    assert response.json() == {
        "id": 1, "title": TICKET["title"], "description": TICKET["description"],
        "category": "Technical", "priority": "Medium", "status": "Open", "user_id": 1,
        "created_at": "2026-12-16T10:30:00", "updated_at": "2026-12-16T10:30:00"}
    mock_repo.get_ticket.assert_called_once_with(1)


# ---------------------------------------------------------- Test 2 - mock GET not found
def test_mock_2_get_ticket_not_found(api, mock_repo, caplog):
    """Scenario: Mock Test 2 - GET /tickets/42 not found
    Mock: get_ticket.return_value = None (simulates a missing ticket)
    Behaviour: endpoint raises HTTP 404 and logs a WARNING
    Assert: HTTP 404 {"detail": "Ticket not found"}, repository called with 42, WARNING logged"""
    mock_repo.get_ticket.return_value = None
    with caplog.at_level(logging.INFO, logger="support_ticket_app"):
        response = api.get("/tickets/42")
    assert response.status_code == 404
    assert response.json() == {"detail": "Ticket not found"}
    mock_repo.get_ticket.assert_called_once_with(42)
    assert any(r.levelname == "WARNING" and "Ticket not found: ticket_id=42" in r.getMessage()
               for r in caplog.records)


# ------------------------------------------------------------- Test 3 - mock POST success
def test_mock_3_create_ticket_success(api, mock_repo):
    """Scenario: Mock Test 3 - POST /tickets success
    Mock: create_ticket.return_value = sample ticket (simulated successful creation)
    Behaviour: endpoint passes the session user's id and validated data to the repository
    Assert: HTTP 201, response equals sample ticket, create_ticket called once with user_id=1 and the payload"""
    mock_repo.create_ticket.return_value = make_ticket_mock()
    response = api.post("/tickets", json=TICKET)
    assert response.status_code == 201
    body = response.json()
    assert (body["id"], body["title"], body["status"], body["user_id"]) == (1, TICKET["title"], "Open", 1)
    mock_repo.create_ticket.assert_called_once_with(1, TICKET)


# ------------------------------------------------------ Test 4 / E05 - mocked exception
def test_mock_4_E05_mocked_dependency_raises_exception(api, mock_repo, caplog):
    """Scenario: Mock Test 4 / E05 - mocked dependency raises an exception
    Mock: get_tickets_by_user.side_effect = RuntimeError('controlled failure ...')
    Behaviour: the unexpected exception is caught by the global handler, logged at ERROR, safe 500 returned
    Assert: HTTP 500 with generic message, no internal text leaked, ERROR 'Unexpected application exception' logged"""
    mock_repo.get_tickets_by_user.side_effect = RuntimeError("controlled failure from MagicMock")
    with caplog.at_level(logging.INFO, logger="support_ticket_app"):
        response = api.get("/tickets")
    assert response.status_code == 500
    assert response.json() == {"detail": "An unexpected error occurred"}
    assert "controlled failure" not in response.text and "Traceback" not in response.text
    mock_repo.get_tickets_by_user.assert_called_once_with(1)
    errors = [r for r in caplog.records if r.levelname == "ERROR"]
    assert errors and "Unexpected application exception during GET /tickets" in errors[0].getMessage()


# --------------------------------------------------------------- E01 - DB fails on create
def db_error():
    return OperationalError("INSERT INTO support_tickets ...", {}, Exception("disk I/O error"))


def test_E01_database_failure_during_ticket_creation(api, mock_repo, caplog):
    """Scenario: E01 database operation fails during ticket creation
    Mock: create_ticket.side_effect = sqlalchemy OperationalError
    Behaviour: db_guard logs ERROR and returns a safe HTTP 500
    Assert: 500 'Database operation failed', no SQL/driver text in response, ERROR logged, cache untouched"""
    mock_repo.create_ticket.side_effect = db_error()
    with caplog.at_level(logging.INFO, logger="support_ticket_app"):
        response = api.post("/tickets", json=TICKET)
    assert response.status_code == 500
    assert response.json() == {"detail": "Database operation failed"}
    assert "INSERT" not in response.text and "disk I/O" not in response.text
    assert any(r.levelname == "ERROR" and "Database operation failed while creating ticket" in r.getMessage()
               for r in caplog.records)


def test_E02_database_failure_during_ticket_retrieval(api, mock_repo, caplog):
    """Scenario: E02 database operation fails during ticket retrieval
    Mock: get_tickets_by_user.side_effect = OperationalError
    Behaviour: exception handled, logged, safe 500
    Assert: 500 'Database operation failed'; ERROR log; failure result is NOT cached (next call hits the repo again)"""
    mock_repo.get_tickets_by_user.side_effect = db_error()
    with caplog.at_level(logging.INFO, logger="support_ticket_app"):
        first = api.get("/tickets")
        second = api.get("/tickets")
    assert first.status_code == second.status_code == 500
    assert first.json() == {"detail": "Database operation failed"}
    assert mock_repo.get_tickets_by_user.call_count == 2
    assert any(r.levelname == "ERROR" and "Database operation failed while retrieving tickets" in r.getMessage()
               for r in caplog.records)


def test_E03_unexpected_exception_during_ticket_update(api, mock_repo, caplog):
    """Scenario: E03 unexpected exception during ticket update
    Mock: get_ticket returns a ticket; update_ticket.side_effect = RuntimeError
    Behaviour: global handler logs ERROR and returns a generic 500
    Assert: 500 for PUT and PATCH, no leak of the exception text, ERROR logged with method and path"""
    mock_repo.get_ticket.return_value = make_ticket_mock()
    mock_repo.update_ticket.side_effect = RuntimeError("update exploded")
    with caplog.at_level(logging.INFO, logger="support_ticket_app"):
        put = api.put("/tickets/1", json=TICKET)
        patch = api.patch("/tickets/1", json={"priority": "High"})
    assert put.status_code == patch.status_code == 500
    assert put.json() == {"detail": "An unexpected error occurred"}
    assert "update exploded" not in put.text
    messages = [r.getMessage() for r in caplog.records if r.levelname == "ERROR"]
    assert any("Unexpected application exception during PUT /tickets/1" in m for m in messages)
    assert any("Unexpected application exception during PATCH /tickets/1" in m for m in messages)


def test_E04_unexpected_exception_during_ticket_deletion(api, mock_repo, caplog):
    """Scenario: E04 unexpected exception during ticket deletion
    Mock: get_ticket returns a ticket; delete_ticket.side_effect = RuntimeError
    Behaviour: global handler logs ERROR and returns a generic 500
    Assert: 500, safe body, ERROR log, delete_ticket was attempted once"""
    ticket = make_ticket_mock()
    mock_repo.get_ticket.return_value = ticket
    mock_repo.delete_ticket.side_effect = RuntimeError("delete exploded")
    with caplog.at_level(logging.INFO, logger="support_ticket_app"):
        response = api.delete("/tickets/1")
    assert response.status_code == 500
    assert response.json() == {"detail": "An unexpected error occurred"}
    mock_repo.delete_ticket.assert_called_once_with(ticket)
    assert any(r.levelname == "ERROR" and "Unexpected application exception during DELETE /tickets/1"
               in r.getMessage() for r in caplog.records)


def test_E06_database_session_dependency_fails(caplog):
    """Scenario: E06 database session / dependency fails
    Mock: get_db dependency overridden with a generator that raises OperationalError
    Behaviour: handled by the database exception handler - ERROR logged, no internal details exposed
    Assert: 500 'Database operation failed' for login and for an authenticated call; no sqlite/path text leaked"""
    client = make_client()
    register(client)
    assert login(client).status_code == 200      # real session while the DB still works

    def broken_get_db():
        raise OperationalError("SELECT 1", {}, Exception("unable to open database file /var/db/secret.db"))
        yield  # pragma: no cover  (makes this a generator like the real dependency)

    app.dependency_overrides[get_db] = broken_get_db
    with caplog.at_level(logging.INFO, logger="support_ticket_app"):
        authed = client.get("/tickets")
        anonymous = make_client().post("/login", json={"email": "asha@example.com", "password": "x"})
    for response in (authed, anonymous):
        assert response.status_code == 500
        assert response.json() == {"detail": "Database operation failed"}
        assert "sqlite" not in response.text.lower() and "secret.db" not in response.text
    assert any(r.levelname == "ERROR" and "Database operation failed" in r.getMessage() for r in caplog.records)


# ------------------------------------------------------------- extra mock-based checks
def test_mock_caching_avoids_database_retrieval(api, mock_repo):
    """Scenario: spec 11 caching (MagicMock call counting)
    Mock: get_tickets_by_user.return_value = [sample ticket]
    Behaviour: second GET /tickets is served from the in-memory cache
    Assert: both responses equal; repository called exactly once"""
    from cache import ticket_cache
    ticket_cache.clear()
    mock_repo.get_tickets_by_user.return_value = [make_ticket_mock()]
    first, second = api.get("/tickets"), api.get("/tickets")
    assert first.status_code == second.status_code == 200 and first.json() == second.json()
    mock_repo.get_tickets_by_user.assert_called_once_with(1)


def test_mock_user_id_comes_from_session_not_body(api, mock_repo):
    """Scenario: spec 8 ownership (MagicMock call inspection)
    Mock: create_ticket.return_value = sample ticket
    Behaviour: body containing user_id is rejected; valid body uses session user id
    Assert: 422 for body with user_id (repository never called), then create_ticket called with user_id=1"""
    mock_repo.create_ticket.return_value = make_ticket_mock()
    assert api.post("/tickets", json={**TICKET, "user_id": 99}).status_code == 422
    mock_repo.create_ticket.assert_not_called()
    api.post("/tickets", json=TICKET)
    assert mock_repo.create_ticket.call_args.args[0] == 1
