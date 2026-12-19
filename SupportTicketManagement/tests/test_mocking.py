from unittest.mock import MagicMock
from fastapi.testclient import TestClient

from fastapi.testclient import TestClient
from fastapi import HTTPException

from main import app, get_ticket_service


sample_ticket = {
    "id": 1, "title": "Mock ticket", "description": "Mocked description",
    "category": "Technical", "priority": "Medium", "status": "Open",
    "user_id": 2, "created_at": "2026-12-16T10:30:00", "updated_at": "2026-12-16T10:30:00",
}


def test_mock_get_success(client):
    mock_service = MagicMock()
    mock_ticket = MagicMock()
    mock_ticket.id = 1
    mock_ticket.title = sample_ticket["title"]
    mock_ticket.description = sample_ticket["description"]
    mock_ticket.category = sample_ticket["category"]
    mock_ticket.priority = sample_ticket["priority"]
    mock_ticket.status = sample_ticket["status"]
    mock_ticket.user_id = 2
    mock_ticket.created_at = "2026-12-16T10:30:00"
    mock_ticket.updated_at = "2026-12-16T10:30:00"
    mock_service.get_ticket.return_value = mock_ticket
    app.dependency_overrides[get_ticket_service] = lambda: mock_service

    client.post("/register", json={"name": "Mock User", "email": "mock@example.com", "password": "Support@123"})
    client.post("/login", json={"email": "mock@example.com", "password": "Support@123"})
    r = client.get("/tickets/1")
    assert r.status_code == 200
    assert r.json()["title"] == "Mock ticket"
    mock_service.get_ticket.assert_called_once()


def test_mock_get_not_found(client):
    mock_service = MagicMock()
    mock_service.get_ticket.return_value = None
    app.dependency_overrides[get_ticket_service] = lambda: mock_service
    client.post("/register", json={"name": "Mock User", "email": "mock2@example.com", "password": "Support@123"})
    client.post("/login", json={"email": "mock2@example.com", "password": "Support@123"})
    r = client.get("/tickets/99")
    assert r.status_code == 404


def test_mock_post_success(client):
    mock_service = MagicMock()
    mock_ticket = MagicMock()
    for key, value in sample_ticket.items():
        setattr(mock_ticket, key, value)
    mock_service.create_ticket.return_value = mock_ticket
    app.dependency_overrides[get_ticket_service] = lambda: mock_service
    client.post("/register", json={"name": "Mock User", "email": "mock3@example.com", "password": "Support@123"})
    client.post("/login", json={"email": "mock3@example.com", "password": "Support@123"})
    r = client.post("/tickets", json={"title": "Mock ticket", "description": "Mocked description",
                                      "category": "Technical", "priority": "Medium"})
    assert r.status_code == 201
    assert r.json()["title"] == "Mock ticket"
    mock_service.create_ticket.assert_called_once()


def test_mocked_exception(client):
    mock_service = MagicMock()
    mock_service.get_ticket.side_effect = RuntimeError("controlled failure")
    app.dependency_overrides[get_ticket_service] = lambda: mock_service
    client.post("/register", json={"name": "Mock User", "email": "mock4@example.com", "password": "Support@123"})
    client.post("/login", json={"email": "mock4@example.com", "password": "Support@123"})
    r = client.get("/tickets/1")
    assert r.status_code == 500
    assert r.json() == {"detail": "An unexpected error occurred"}


def test_controlled_database_creation_failure(client):
    mock_service = MagicMock()
    mock_service.create_ticket.side_effect = RuntimeError("controlled database failure")
    app.dependency_overrides[get_ticket_service] = lambda: mock_service
    client.post("/register", json={"name": "Failure User", "email": "failure1@example.com", "password": "Support@123"})
    client.post("/login", json={"email": "failure1@example.com", "password": "Support@123"})
    r = client.post("/tickets", json={"title": "x", "description": "x", "category": "General", "priority": "Low"})
    assert r.status_code == 500


def test_controlled_retrieval_failure(client):
    mock_service = MagicMock()
    mock_service.get_ticket.side_effect = RuntimeError("controlled retrieval failure")
    app.dependency_overrides[get_ticket_service] = lambda: mock_service
    client.post("/register", json={"name": "Failure User", "email": "failure2@example.com", "password": "Support@123"})
    client.post("/login", json={"email": "failure2@example.com", "password": "Support@123"})
    r = client.get("/tickets/1")
    assert r.status_code == 500


def test_controlled_unexpected_exception(client):
    @app.get("/__test__/unexpected")
    def controlled_unexpected_route():
        raise RuntimeError("controlled unexpected exception")

    with TestClient(app, raise_server_exceptions=False) as controlled_client:
        r = controlled_client.get("/__test__/unexpected")
        assert r.status_code == 500
        assert r.json() == {"detail": "An unexpected error occurred"}
