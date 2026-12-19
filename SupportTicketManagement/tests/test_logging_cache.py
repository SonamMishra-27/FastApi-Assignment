"""Logging and caching tests (spec sections 10, 11 and 17)."""
import logging

from cache import TTLCache, ticket_cache, ticket_list_key
from conftest import (ADMIN_EMAIL, ADMIN_PASSWORD, PASSWORD, TICKET, create_ticket, login,
                      make_client, register)
from crud import TicketRepository
from unittest.mock import patch


def records(caplog, level=None):
    return [(r.levelname, r.getMessage()) for r in caplog.records
            if level is None or r.levelname == level]


def has(caplog, level, text):
    return any(lv == level and text in msg for lv, msg in records(caplog))


# --------------------------------------------------------------------------- logging
def test_log_levels_for_success_and_failure_events(user_client, admin_client, caplog):
    """Scenario: spec 10 / 17 log levels
    Test: execute success and failure events, inspect captured log records
    Assert: each event produced a record at the level required by the assignment"""
    with caplog.at_level(logging.INFO, logger="support_ticket_app"):
        c = make_client()
        register(c, "Cara", "cara@example.com")                        # INFO registration
        register(c, "Cara", "cara@example.com")                        # WARNING duplicate
        login(c, "cara@example.com")                                   # INFO login
        login(c, "cara@example.com", "bad-password")                   # WARNING failed login
        create_ticket(user_client)                                     # INFO create
        user_client.get("/tickets")                                    # INFO retrieval
        user_client.put("/tickets/1", json={**TICKET, "priority": "Low"})  # INFO update
        user_client.patch("/tickets/1", json={"priority": "High"})         # INFO update
        admin_client.patch("/admin/tickets/1", json={"status": "Resolved"})  # INFO admin activity
        user_client.delete("/tickets/1")                               # INFO delete
        user_client.get("/tickets/1")                                  # WARNING not found
        user_client.get("/admin/users")                                # WARNING forbidden
        make_client().get("/dashboard")                                # WARNING unauthorized
        user_client.post("/tickets", json={})                          # WARNING validation
        user_client.post("/logout")                                    # INFO logout
    expected = [
        ("INFO", "User registered successfully"), ("WARNING", "Registration failed: email already registered"),
        ("INFO", "User logged in successfully"), ("WARNING", "Invalid login credentials"),
        ("INFO", "Ticket created successfully"), ("INFO", "Tickets retrieved"),
        ("INFO", "Ticket updated successfully"), ("INFO", "Admin activity: administrator user_id=2 updated ticket_id=1"),
        ("INFO", "Ticket deleted"), ("WARNING", "Ticket not found"), ("WARNING", "Forbidden access"),
        ("WARNING", "Unauthorized access attempt"), ("WARNING", "Invalid request data"),
        ("INFO", "User logged out"),
    ]
    for level, text in expected:
        assert has(caplog, level, text), f"missing {level} log containing {text!r}"


def test_logs_never_contain_passwords_hashes_or_secrets(client, caplog):
    """Scenario: spec 10 / 17.1 item 10 - no sensitive data in logs
    Test: register/login (success and failure) and a validation failure with a password field
    Assert: the captured log text contains no password, no bcrypt hash and no session secret"""
    with caplog.at_level(logging.DEBUG, logger="support_ticket_app"):
        register(client)
        login(client)
        login(client, password="WrongPassword")
        client.post("/register", json={"name": "X", "email": "bad-email", "password": "Leak-Me-12345"})
    text = caplog.text
    for secret in (PASSWORD, "WrongPassword", "Leak-Me-12345", "$2b$", "test-only-session-secret"):
        assert secret not in text


def test_log_file_has_timestamps_and_levels(client):
    """Scenario: spec 17.1 item 9 - timestamps and log levels in the file
    Test: trigger an event and read the configured log file
    Assert: last line starts with a timestamp and contains the level name"""
    import os
    register(client, "Dina", "dina@example.com")
    with open(os.environ["LOG_FILE"], encoding="utf-8") as fh:
        last = fh.read().strip().splitlines()[-1]
    assert last[:4].isdigit() and " | INFO " in last and "User registered successfully" in last


def test_validation_errors_do_not_echo_submitted_input(client):
    """Scenario: spec 10 - safe error responses
    Test: invalid registration containing a password value
    Assert: 422 response carries loc/msg/type only (no 'input' echo)"""
    r = client.post("/register", json={"name": "X", "email": "bad", "password": "Echo-Me-12345"})
    assert r.status_code == 422
    assert "Echo-Me-12345" not in r.text and all(set(e) == {"loc", "msg", "type"} for e in r.json()["detail"])


def test_unknown_route_is_logged_and_safe(client, caplog):
    """Scenario: spec 10 - handled HTTP exceptions are not silently ignored
    Test: GET /does-not-exist
    Assert: 404 JSON and a WARNING log"""
    with caplog.at_level(logging.INFO, logger="support_ticket_app"):
        r = client.get("/does-not-exist")
    assert r.status_code == 404 and has(caplog, "WARNING", "GET /does-not-exist")


# ---------------------------------------------------------------------------- caching
def test_cache_hit_avoids_database(user_client, caplog):
    """Scenario: spec 11 items 3-4 cache hit
    Test: GET /tickets twice with a spy on TicketRepository.get_tickets_by_user
    Assert: repository called once; second response logged with source=cache"""
    create_ticket(user_client)
    original = TicketRepository.get_tickets_by_user
    with patch.object(TicketRepository, "get_tickets_by_user", autospec=True, side_effect=original) as spy:
        with caplog.at_level(logging.INFO, logger="support_ticket_app"):
            first, second = user_client.get("/tickets"), user_client.get("/tickets")
    assert first.json() == second.json() and len(first.json()) == 1
    assert spy.call_count == 1
    assert has(caplog, "INFO", "source=database") and has(caplog, "INFO", "source=cache")


def test_cache_invalidated_after_create_update_delete(user_client):
    """Scenario: spec 11 item 5 invalidation
    Test: prime the cache, then create / PUT / PATCH / DELETE and read again
    Assert: every read reflects the modification (no stale data)"""
    assert user_client.get("/tickets").json() == []
    assert ticket_list_key(1) in ticket_cache
    create_ticket(user_client)
    assert len(user_client.get("/tickets").json()) == 1
    user_client.put("/tickets/1", json={**TICKET, "title": "Changed by PUT"})
    assert user_client.get("/tickets").json()[0]["title"] == "Changed by PUT"
    user_client.patch("/tickets/1", json={"priority": "High"})
    assert user_client.get("/tickets").json()[0]["priority"] == "High"
    user_client.delete("/tickets/1")
    assert user_client.get("/tickets").json() == []


def test_admin_change_invalidates_owners_cache(user_client, admin_client):
    """Scenario: spec 11 item 5 (admin modifies a user's ticket)
    Test: user primes cache; admin PATCHes then DELETEs the ticket
    Assert: user's next read shows the new status, then an empty list"""
    create_ticket(user_client)
    assert user_client.get("/tickets").json()[0]["status"] == "Open"
    admin_client.patch("/admin/tickets/1", json={"status": "Closed"})
    assert user_client.get("/tickets").json()[0]["status"] == "Closed"
    admin_client.delete("/tickets/1")
    assert user_client.get("/tickets").json() == []


def test_cache_never_leaks_between_users(user_client, other_client):
    """Scenario: spec 11 items 2 and 6 per-user keys
    Test: both users prime their caches, then read again
    Assert: distinct keys; each user only ever receives their own cached tickets"""
    create_ticket(user_client, title="Asha only")
    create_ticket(other_client, title="Ben only")
    user_client.get("/tickets"); other_client.get("/tickets")
    assert ticket_list_key(1) != ticket_list_key(2)
    assert [t["title"] for t in user_client.get("/tickets").json()] == ["Asha only"]
    assert [t["title"] for t in other_client.get("/tickets").json()] == ["Ben only"]
    create_ticket(other_client, title="Ben two")      # invalidates ONLY Ben's cache
    assert ticket_list_key(1) in ticket_cache and ticket_list_key(2) not in ticket_cache


def test_cache_entries_expire_after_ttl():
    """Scenario: spec 11 item 7 time-based expiry
    Test: TTLCache with a controllable clock
    Assert: value available before TTL, gone after TTL"""
    now = [1000.0]
    cache = TTLCache(ttl_seconds=30, time_func=lambda: now[0])
    cache.set("k", [1, 2, 3])
    now[0] = 1029.9
    assert cache.get("k") == [1, 2, 3]
    now[0] = 1030.0
    assert cache.get("k") is None


def test_cached_value_cannot_be_mutated_from_outside():
    """Scenario: spec 11 data integrity
    Test: mutate a returned cached list
    Assert: the stored value is unchanged"""
    cache = TTLCache(ttl_seconds=30)
    cache.set("k", [{"a": 1}])
    cache.get("k")[0]["a"] = 99
    assert cache.get("k") == [{"a": 1}]
