from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from main import app, get_ticket_service


def register(client: TestClient, name="Asha Rao", email="asha@example.com", password="Support@123"):
    return client.post("/register", json={"name": name, "email": email, "password": password})


def login(client: TestClient, email="asha@example.com", password="Support@123"):
    return client.post("/login", json={"email": email, "password": password})


def test_p01_p10_normal_workflow(client):
    r = register(client)
    assert r.status_code == 201
    r = login(client)
    assert r.status_code == 200

    r = client.get("/dashboard")
    assert r.status_code == 200
    assert r.json()["user_name"] == "Asha Rao"

    r = client.post("/tickets", json={"title": "Unable to access email", "description": "The email app fails.",
                                      "category": "Technical", "priority": "Medium"})
    assert r.status_code == 201
    ticket_id = r.json()["id"]

    r = client.get("/tickets")
    assert r.status_code == 200 and len(r.json()) == 1
    r = client.get(f"/tickets/{ticket_id}")
    assert r.status_code == 200
    r = client.put(f"/tickets/{ticket_id}", json={"title": "Updated title", "description": "Updated description",
                                                  "category": "Billing", "priority": "High"})
    assert r.status_code == 200 and r.json()["title"] == "Updated title"
    r = client.patch(f"/tickets/{ticket_id}", json={"priority": "Low"})
    assert r.status_code == 200 and r.json()["priority"] == "Low"
    r = client.delete(f"/tickets/{ticket_id}")
    assert r.status_code == 200
    r = client.post("/logout")
    assert r.status_code == 200
    r = client.get("/tickets")
    assert r.status_code == 401


def test_negative_registration_and_login(client):
    assert register(client, email="not-an-email").status_code == 422
    assert register(client).status_code == 201
    assert register(client).status_code == 409
    assert register(client, name="").status_code == 422
    assert login(client, password="WrongPassword").status_code == 401
    assert login(client, email="unknown@example.com").status_code == 401


def test_ticket_validation_and_not_found(client):
    r = client.get("/dashboard")
    assert r.status_code == 401
    assert register(client).status_code == 201
    assert login(client).status_code == 200
    assert client.post("/tickets", json={"description": "x", "category": "Technical", "priority": "Low"}).status_code == 422
    assert client.post("/tickets", json={"title": "x", "description": "", "category": "Technical", "priority": "Low"}).status_code == 422
    assert client.post("/tickets", json={"title": "x", "description": "x", "category": "Technical", "priority": "Urgent"}).status_code == 422
    assert client.post("/tickets", json={"title": "x", "description": "x", "category": "Accounts", "priority": "Low"}).status_code == 422
    assert client.get("/tickets/999").status_code == 404
    assert client.put("/tickets/999", json={"title": "x", "description": "x", "category": "Technical", "priority": "Low"}).status_code == 404
    assert client.delete("/tickets/999").status_code == 404


def test_cross_user_and_admin_authorization(client):
    assert register(client).status_code == 201
    assert login(client).status_code == 200
    ticket = client.post("/tickets", json={"title": "Private", "description": "Secret", "category": "General", "priority": "Low"})
    ticket_id = ticket.json()["id"]
    client.post("/logout")
    assert register(client, name="Other", email="other@example.com").status_code == 201
    assert login(client, email="other@example.com").status_code == 200
    assert client.get(f"/tickets/{ticket_id}").status_code == 403
    assert client.get("/admin/dashboard").status_code == 403
    assert client.patch(f"/admin/tickets/{ticket_id}", json={"status": "In Progress"}).status_code == 403


def test_admin_workflow(client):
    assert client.post("/login", json={"email": "admin@example.com", "password": "Admin@123"}).status_code == 200
    assert client.get("/admin/dashboard").status_code == 200
    assert client.get("/admin/users").status_code == 200
    admin_tickets = client.get("/admin/tickets")
    assert admin_tickets.status_code == 200

    register(client)
    login(client)
    ticket = client.post("/tickets", json={"title": "Admin target", "description": "Test", "category": "General", "priority": "Low"})
    ticket_id = ticket.json()["id"]
    client.post("/logout")
    client.post("/login", json={"email": "admin@example.com", "password": "Admin@123"})
    admin_tickets = client.get("/admin/tickets")
    assert admin_tickets.status_code == 200
    assert admin_tickets.json()[0]["associated_user"]["email"] == "asha@example.com"
    r = client.patch(f"/admin/tickets/{ticket_id}", json={"status": "In Progress", "priority": "High"})
    assert r.status_code == 200
    assert r.json()["status"] == "In Progress" and r.json()["priority"] == "High"
    assert client.delete(f"/tickets/{ticket_id}").status_code == 200
