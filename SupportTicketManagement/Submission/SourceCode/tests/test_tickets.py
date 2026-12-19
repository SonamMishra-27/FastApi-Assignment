"""Normal API tests (Pytest + FastAPI TestClient) against an isolated test database.
Test names carry the scenario IDs (P01-P17, N01-N18) used in the verification sheet."""
from sqlalchemy import inspect

from conftest import (ADMIN_EMAIL, ADMIN_PASSWORD, PASSWORD, TICKET, create_ticket, login,
                      make_client, register)
from database import SessionLocal, engine
from models import SupportTicket, User


# ======================================================================= positive P01-P17
def test_P01_register_new_user(client):
    """Scenario: P01 register a new normal user
    Test: POST /register with valid data
    Assert: 201, role defaults to 'user', password/hash not in response, hash stored in DB"""
    r = register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["message"] == "User registered successfully"
    assert body["user"] == {"id": 1, "name": "Asha Rao", "email": "asha@example.com",
                            "role": "user", "is_active": True}
    assert "password" not in body["user"] and PASSWORD not in r.text
    with SessionLocal() as db:
        stored = db.query(User).one()
        assert stored.password != PASSWORD and stored.password.startswith("$2")  # bcrypt hash


def test_P02_login_valid_credentials(client):
    """Scenario: P02 login with valid credentials
    Test: register then POST /login
    Assert: 200, success message, session cookie set"""
    register(client)
    r = login(client)
    assert r.status_code == 200
    assert r.json()["message"] == "Login successful"
    assert "session" in r.cookies or "session" in client.cookies


def test_P03_user_dashboard(user_client):
    """Scenario: P03 access user dashboard
    Test: GET /dashboard after login
    Assert: 200, welcome message with name and id, zero counts, empty recent list"""
    r = user_client.get("/dashboard")
    assert r.status_code == 200
    body = r.json()
    assert body["welcome_message"] == "Welcome, Asha Rao (User ID: 1)"
    assert (body["user_id"], body["user_name"]) == (1, "Asha Rao")
    assert body["total_tickets"] == 0 and body["recent_tickets"] == []


def test_P04_create_ticket(user_client):
    """Scenario: P04 create a support ticket
    Test: POST /tickets
    Assert: 201, fields echoed, status Open, user_id taken from the session"""
    r = create_ticket(user_client)
    assert r.status_code == 201
    body = r.json()
    assert body["id"] == 1 and body["status"] == "Open" and body["user_id"] == 1
    assert {k: body[k] for k in TICKET} == TICKET
    assert body["created_at"] and body["updated_at"]


def test_P05_retrieve_own_tickets_only(user_client, other_client):
    """Scenario: P05 retrieve all personal tickets
    Test: two users create tickets; each calls GET /tickets
    Assert: each user receives only their own tickets"""
    create_ticket(user_client, title="Asha ticket 1")
    create_ticket(user_client, title="Asha ticket 2")
    create_ticket(other_client, title="Ben ticket")
    asha = user_client.get("/tickets")
    ben = other_client.get("/tickets")
    assert asha.status_code == ben.status_code == 200
    assert [t["title"] for t in asha.json()] == ["Asha ticket 1", "Asha ticket 2"]
    assert [t["title"] for t in ben.json()] == ["Ben ticket"]
    assert {t["user_id"] for t in asha.json()} == {1}


def test_P06_retrieve_individual_ticket(user_client):
    """Scenario: P06 retrieve individual ticket
    Test: GET /tickets/1
    Assert: 200 and the same ticket details"""
    create_ticket(user_client)
    r = user_client.get("/tickets/1")
    assert r.status_code == 200
    assert r.json()["id"] == 1 and r.json()["title"] == TICKET["title"]


def test_P07_update_ticket_put(user_client):
    """Scenario: P07 update ticket using PUT
    Test: PUT /tickets/1 with all editable fields
    Assert: 200, every field replaced, updated_at present"""
    create_ticket(user_client)
    new = {"title": "Unable to access email", "description": "The issue still occurs after restarting.",
           "category": "Technical", "priority": "High"}
    r = user_client.put("/tickets/1", json=new)
    assert r.status_code == 200
    assert {k: r.json()[k] for k in new} == new
    assert user_client.get("/tickets/1").json()["priority"] == "High"


def test_P08_patch_ticket_preserves_other_fields(user_client):
    """Scenario: P08 partially update ticket using PATCH
    Test: PATCH /tickets/1 with only {"priority": "High"}
    Assert: priority changes; title/description/category/status unchanged"""
    original = create_ticket(user_client).json()
    r = user_client.patch("/tickets/1", json={"priority": "High"})
    assert r.status_code == 200
    body = r.json()
    assert body["priority"] == "High"
    for field in ("title", "description", "category", "status", "user_id", "created_at"):
        assert body[field] == original[field]


def test_P09_delete_own_ticket(user_client):
    """Scenario: P09 delete own ticket
    Test: DELETE /tickets/1 then GET it again
    Assert: 200 'Ticket deleted successfully', then 404"""
    create_ticket(user_client)
    r = user_client.delete("/tickets/1")
    assert r.status_code == 200 and r.json() == {"message": "Ticket deleted successfully", "ticket_id": 1}
    assert user_client.get("/tickets/1").status_code == 404


def test_P10_logout_clears_session(user_client):
    """Scenario: P10 logout
    Test: POST /logout
    Assert: 200 and the session cookie no longer authenticates"""
    r = user_client.post("/logout")
    assert r.status_code == 200 and r.json()["message"] == "Logged out successfully"
    assert user_client.get("/dashboard").status_code == 401


def test_P11_admin_login(client):
    """Scenario: P11 administrator login
    Test: seeded admin logs in
    Assert: 200, role admin"""
    from conftest import seed_admin
    seed_admin()
    r = login(client, ADMIN_EMAIL, ADMIN_PASSWORD)
    assert r.status_code == 200 and r.json()["user"]["role"] == "admin"


def test_P12_admin_dashboard(admin_client, user_client):
    """Scenario: P12 access admin dashboard
    Test: GET /admin/dashboard with one open and one resolved ticket
    Assert: counts of users/tickets/open/in-progress/resolved/closed are correct"""
    create_ticket(user_client)
    create_ticket(user_client, title="Second")
    admin_client.patch("/admin/tickets/2", json={"status": "Resolved"})
    r = admin_client.get("/admin/dashboard")
    assert r.status_code == 200
    assert r.json() == {"total_users": 2, "total_tickets": 2, "open_tickets": 1,
                        "in_progress_tickets": 0, "resolved_tickets": 1, "closed_tickets": 0}


def test_P13_admin_retrieves_all_users(admin_client, user_client):
    """Scenario: P13 retrieve all registered users
    Test: GET /admin/users
    Assert: 200, both users listed, no password or hash exposed"""
    r = admin_client.get("/admin/users")
    assert r.status_code == 200
    assert [u["email"] for u in r.json()] == [ADMIN_EMAIL, "asha@example.com"]
    assert all("password" not in u for u in r.json())
    assert "$2" not in r.text and ADMIN_PASSWORD not in r.text


def test_P14_admin_retrieves_all_tickets(admin_client, user_client, other_client):
    """Scenario: P14 retrieve all tickets
    Test: GET /admin/tickets
    Assert: tickets of every user are returned together with associated user info"""
    create_ticket(user_client, title="A")
    create_ticket(other_client, title="B")
    r = admin_client.get("/admin/tickets")
    assert r.status_code == 200
    assert [t["title"] for t in r.json()] == ["A", "B"]
    assert [t["owner"]["email"] for t in r.json()] == ["asha@example.com", "ben@example.com"]
    assert all("password" not in t["owner"] for t in r.json())


def test_P15_admin_updates_status(admin_client, user_client):
    """Scenario: P15 administrator updates ticket status
    Test: PATCH /admin/tickets/1 {"status": "In Progress"}
    Assert: status changed, priority untouched"""
    create_ticket(user_client)
    r = admin_client.patch("/admin/tickets/1", json={"status": "In Progress"})
    assert r.status_code == 200
    assert r.json()["status"] == "In Progress" and r.json()["priority"] == "Medium"


def test_P16_admin_updates_priority(admin_client, user_client):
    """Scenario: P16 administrator updates priority
    Test: PATCH /admin/tickets/1 {"priority": "High"}
    Assert: priority changed, status untouched"""
    create_ticket(user_client)
    r = admin_client.patch("/admin/tickets/1", json={"priority": "High"})
    assert r.status_code == 200
    assert r.json()["priority"] == "High" and r.json()["status"] == "Open"


def test_P17_admin_deletes_ticket(admin_client, user_client):
    """Scenario: P17 administrator deletes ticket
    Test: DELETE /tickets/1 as admin (ticket owned by a normal user)
    Assert: 200, ticket gone from the owner's list"""
    create_ticket(user_client)
    r = admin_client.delete("/tickets/1")
    assert r.status_code == 200
    assert user_client.get("/tickets").json() == []


# ======================================================================= negative N01-N18
def test_N01_register_invalid_email(client):
    """Scenario: N01 register with invalid email
    Test: email 'asha.example.com'
    Assert: 422 pointing at body.email"""
    r = client.post("/register", json={"name": "Asha Rao", "email": "asha.example.com", "password": PASSWORD})
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "email"]


def test_N02_register_duplicate_email(client):
    """Scenario: N02 register with duplicate email
    Test: register the same email twice
    Assert: second call 409 'Email already registered'"""
    register(client)
    r = register(client)
    assert r.status_code == 409 and r.json() == {"detail": "Email already registered"}


def test_N03_register_missing_mandatory_fields(client):
    """Scenario: N03 register without mandatory fields
    Test: missing name; also empty name and short password
    Assert: 422 each time"""
    r = client.post("/register", json={"email": "asha@example.com", "password": PASSWORD})
    assert r.status_code == 422 and r.json()["detail"][0]["loc"] == ["body", "name"]
    assert client.post("/register", json={"name": "  ", "email": "a@b.com", "password": PASSWORD}).status_code == 422
    assert client.post("/register", json={"name": "A", "email": "a@b.com", "password": "short"}).status_code == 422


def test_N04_login_incorrect_password(client):
    """Scenario: N04 login with incorrect password
    Test: wrong password for a registered email
    Assert: 401 and no session created"""
    register(client)
    r = login(client, password="WrongPassword")
    assert r.status_code == 401 and r.json() == {"detail": "Invalid email or password"}
    assert client.get("/dashboard").status_code == 401


def test_N05_login_unregistered_email(client):
    """Scenario: N05 login with unregistered email
    Test: unknown email
    Assert: 401 with the same generic message (no user enumeration)"""
    r = login(client, "unknown@example.com")
    assert r.status_code == 401 and r.json() == {"detail": "Invalid email or password"}


def test_N06_dashboard_without_login(client):
    """Scenario: N06 access dashboard without login
    Test: GET /dashboard with no session
    Assert: 401 'Authentication required'"""
    r = client.get("/dashboard")
    assert r.status_code == 401 and r.json() == {"detail": "Authentication required"}


def test_N07_admin_dashboard_as_normal_user(user_client):
    """Scenario: N07 access admin dashboard as normal user
    Test: GET /admin/dashboard, /admin/users, /admin/tickets as normal user
    Assert: 403 for all"""
    r = user_client.get("/admin/dashboard")
    assert r.status_code == 403
    assert r.json() == {"detail": "You do not have permission to access this resource"}
    assert user_client.get("/admin/users").status_code == 403
    assert user_client.get("/admin/tickets").status_code == 403


def test_N08_access_another_users_ticket(user_client, other_client):
    """Scenario: N08 access another user's ticket (policy: 403 Forbidden, documented in README)
    Test: Ben GET/PUT/PATCH/DELETE Asha's ticket 1
    Assert: 403 each time and the ticket is unchanged"""
    create_ticket(user_client)
    assert other_client.get("/tickets/1").status_code == 403
    assert other_client.put("/tickets/1", json={**TICKET, "title": "hacked"}).status_code == 403
    assert other_client.patch("/tickets/1", json={"title": "hacked"}).status_code == 403
    assert other_client.delete("/tickets/1").status_code == 403
    assert user_client.get("/tickets/1").json()["title"] == TICKET["title"]


def test_N09_create_ticket_missing_title(user_client):
    """Scenario: N09 create ticket with missing title
    Test: POST /tickets without title
    Assert: 422 pointing at body.title"""
    payload = {"description": "The email application displays an access error.",
               "category": "Technical", "priority": "Medium"}
    r = user_client.post("/tickets", json=payload)
    assert r.status_code == 422 and r.json()["detail"][0]["loc"] == ["body", "title"]


def test_N10_create_ticket_empty_description(user_client):
    """Scenario: N10 create ticket with empty description
    Test: description ''
    Assert: 422"""
    r = create_ticket(user_client, description="")
    assert r.status_code == 422 and r.json()["detail"][0]["loc"] == ["body", "description"]


def test_N11_create_ticket_invalid_priority(user_client):
    """Scenario: N11 create ticket with invalid priority
    Test: priority 'Urgent'
    Assert: 422 with the enum message"""
    r = create_ticket(user_client, priority="Urgent")
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "priority"]
    assert r.json()["detail"][0]["msg"] == "Input should be 'Low', 'Medium' or 'High'"


def test_N12_retrieve_nonexistent_ticket(user_client):
    """Scenario: N12 retrieve a non-existing ticket
    Test: GET /tickets/9999
    Assert: 404 'Ticket not found'"""
    r = user_client.get("/tickets/9999")
    assert r.status_code == 404 and r.json() == {"detail": "Ticket not found"}


def test_N13_update_nonexistent_ticket(user_client):
    """Scenario: N13 update a non-existing ticket
    Test: PUT and PATCH /tickets/9999
    Assert: 404"""
    assert user_client.put("/tickets/9999", json=TICKET).status_code == 404
    assert user_client.patch("/tickets/9999", json={"priority": "High"}).status_code == 404


def test_N14_delete_nonexistent_ticket(user_client):
    """Scenario: N14 delete a non-existing ticket
    Test: DELETE /tickets/9999
    Assert: 404"""
    assert user_client.delete("/tickets/9999").status_code == 404


def test_N15_update_ticket_invalid_category(user_client):
    """Scenario: N15 update ticket with invalid category
    Test: PUT and PATCH with category 'Accounts'
    Assert: 422 and ticket unchanged"""
    create_ticket(user_client)
    r = user_client.put("/tickets/1", json={**TICKET, "category": "Accounts"})
    assert r.status_code == 422 and r.json()["detail"][0]["loc"] == ["body", "category"]
    assert user_client.patch("/tickets/1", json={"category": "Accounts"}).status_code == 422
    assert user_client.get("/tickets/1").json()["category"] == "Technical"


def test_N16_protected_endpoint_after_logout(user_client):
    """Scenario: N16 access protected endpoint after logout
    Test: logout, then GET /tickets, /dashboard and POST /tickets
    Assert: 401 for each"""
    user_client.post("/logout")
    assert user_client.get("/tickets").status_code == 401
    assert user_client.get("/dashboard").status_code == 401
    assert create_ticket(user_client).status_code == 401


def test_N17_normal_user_admin_ticket_update(user_client):
    """Scenario: N17 normal user attempts administrator ticket update
    Test: PATCH /admin/tickets/1 as normal user
    Assert: 403 and ticket status unchanged"""
    create_ticket(user_client)
    r = user_client.patch("/admin/tickets/1", json={"status": "Closed"})
    assert r.status_code == 403
    assert user_client.get("/tickets/1").json()["status"] == "Open"


def test_N18_public_registration_cannot_assign_admin_role(client):
    """Scenario: N18 public registration attempts to assign admin role
    Test: POST /register with "role": "admin"
    Assert: request rejected (422) and no admin account created"""
    r = client.post("/register", json={"name": "Evil", "email": "evil@example.com",
                                       "password": PASSWORD, "role": "admin"})
    assert r.status_code == 422
    assert r.json()["detail"][0]["loc"] == ["body", "role"]
    with SessionLocal() as db:
        assert db.query(User).filter(User.role == "admin").count() == 0
        assert db.query(User).count() == 0


# ============================================================ additional requirement checks
def test_database_has_exactly_two_tables():
    """Scenario: spec 3 - exactly two tables
    Test: inspect the database
    Assert: only users and support_tickets exist"""
    assert sorted(inspect(engine).get_table_names()) == ["support_tickets", "users"]


def test_one_to_many_relationship(user_client):
    """Scenario: spec 3.3 relationship
    Test: create tickets and navigate user.tickets / ticket.owner
    Assert: one user has many tickets, each ticket has exactly one owner"""
    create_ticket(user_client, title="T1")
    create_ticket(user_client, title="T2")
    with SessionLocal() as db:
        user = db.query(User).one()
        assert [t.title for t in user.tickets] == ["T1", "T2"]
        assert all(t.owner.id == user.id for t in user.tickets)


def test_user_id_in_body_is_rejected_and_session_decides_owner(user_client):
    """Scenario: spec 5.3/8 ownership
    Test: POST /tickets with user_id=99 in the body
    Assert: 422; a valid ticket is always owned by the session user"""
    r = create_ticket(user_client, user_id=99)
    assert r.status_code == 422 and r.json()["detail"][0]["loc"] == ["body", "user_id"]
    assert create_ticket(user_client).json()["user_id"] == 1


def test_patch_rejects_empty_body_and_status_for_normal_user(user_client):
    """Scenario: spec 5.5 PATCH validation
    Test: PATCH {} and PATCH {"status": "Closed"} as normal user
    Assert: both 422 (users cannot set status)"""
    create_ticket(user_client)
    assert user_client.patch("/tickets/1", json={}).status_code == 422
    assert user_client.patch("/tickets/1", json={"status": "Closed"}).status_code == 422
    assert user_client.patch("/tickets/1", json={"title": None}).status_code == 422


def test_admin_patch_validation(admin_client, user_client):
    """Scenario: spec 5.8 admin PATCH model
    Test: invalid status, empty body, extra field
    Assert: 422 each; both fields together work"""
    create_ticket(user_client)
    assert admin_client.patch("/admin/tickets/1", json={"status": "Done"}).status_code == 422
    assert admin_client.patch("/admin/tickets/1", json={}).status_code == 422
    assert admin_client.patch("/admin/tickets/1", json={"title": "x"}).status_code == 422
    r = admin_client.patch("/admin/tickets/1", json={"status": "In Progress", "priority": "High"})
    assert r.status_code == 200 and (r.json()["status"], r.json()["priority"]) == ("In Progress", "High")


def test_admin_cannot_use_user_only_endpoints(admin_client):
    """Scenario: spec 7 role matrix (user dashboard / create ticket = No for admin)
    Test: admin calls GET /dashboard and POST /tickets
    Assert: 403 for both"""
    assert admin_client.get("/dashboard").status_code == 403
    assert create_ticket(admin_client).status_code == 403


def test_admin_can_view_and_update_any_ticket(admin_client, user_client):
    """Scenario: spec 7 role matrix (view/update any ticket = Yes for admin)
    Test: admin GET and PUT on a normal user's ticket
    Assert: 200"""
    create_ticket(user_client)
    assert admin_client.get("/tickets/1").status_code == 200
    assert admin_client.put("/tickets/1", json={**TICKET, "title": "Edited by admin"}).status_code == 200


def test_invalid_ticket_ids(user_client):
    """Scenario: spec 8 invalid ticket IDs
    Test: GET /tickets/abc, /tickets/0, /tickets/-5
    Assert: 422 for non-positive/non-numeric ids"""
    assert user_client.get("/tickets/abc").status_code == 422
    assert user_client.get("/tickets/0").status_code == 422
    assert user_client.get("/tickets/-5").status_code == 422


def test_inactive_account_cannot_login(client):
    """Scenario: spec 6.3 step 4 (active check)
    Test: deactivate user then POST /login
    Assert: 403 'Account is inactive'"""
    register(client)
    with SessionLocal() as db:
        db.query(User).one().is_active = False
        db.commit()
    r = login(client)
    assert r.status_code == 403 and r.json()["detail"] == "Account is inactive"


def test_sessions_are_independent(user_client, other_client):
    """Scenario: spec 15.3 session demonstration
    Test: two users logged in simultaneously
    Assert: each dashboard shows only its own user; logging one out leaves the other logged in"""
    assert user_client.get("/dashboard").json()["user_id"] == 1
    assert other_client.get("/dashboard").json()["user_id"] == 2
    user_client.post("/logout")
    assert user_client.get("/dashboard").status_code == 401
    assert other_client.get("/dashboard").status_code == 200


def test_dashboard_counts_and_privacy(user_client, other_client, admin_client):
    """Scenario: spec 9.1 user dashboard
    Test: tickets in several statuses; another user's ticket exists
    Assert: counts only include the logged-in user's tickets; recent list limited to own tickets"""
    for i in range(3):
        create_ticket(user_client, title=f"T{i}")
    create_ticket(other_client, title="Ben's")
    admin_client.patch("/admin/tickets/2", json={"status": "In Progress"})
    admin_client.patch("/admin/tickets/3", json={"status": "Resolved"})
    body = user_client.get("/dashboard").json()
    assert (body["total_tickets"], body["open_tickets"], body["in_progress_tickets"],
            body["resolved_tickets"]) == (3, 1, 1, 1)
    assert {t["user_id"] for t in body["recent_tickets"]} == {1}
    assert "Ben's" not in str(body)


def test_swagger_ui_is_served_by_the_application(client):
    """Scenario: spec 15 Swagger UI at /docs inside the application
    Test: GET /docs and /openapi.json
    Assert: 200, Swagger UI page references locally served assets; every endpoint is documented"""
    r = client.get("/docs")
    assert r.status_code == 200 and "swagger-ui" in r.text
    assert "/static/swagger/swagger-ui-bundle.js" in r.text
    assert client.get("/static/swagger/swagger-ui-bundle.js").status_code == 200
    paths = client.get("/openapi.json").json()["paths"]
    for p in ("/register", "/login", "/logout", "/dashboard", "/tickets", "/tickets/{ticket_id}",
              "/admin/dashboard", "/admin/users", "/admin/tickets", "/admin/tickets/{ticket_id}"):
        assert p in paths
