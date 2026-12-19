"""Drives the REAL Swagger UI (http://127.0.0.1:8000/docs) in a Chromium browser, executes every
positive / negative / exception scenario with 'Try it out' -> 'Execute', and saves one
screenshot per scenario. Also records, per scenario, the application.log lines produced
while it ran (used for the traceability sheet). Nothing is simulated: statuses come from
the live responses and log lines come from the real logs/application.log file.

Usage:  python scripts/run_swagger_scenarios.py <submission_dir>
"""
import json
import os
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import urlparse

import httpx
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
SUBMISSION = Path(sys.argv[1]).resolve()
SHOTS = SUBMISSION / "Swagger_Screenshots"
LOG_FILE = ROOT / "logs" / "application.log"
BASE = "http://127.0.0.1:8000"

ADMIN_EMAIL, ADMIN_PASSWORD = "admin@example.com", "Admin@12345"
ENV = {**os.environ, "SESSION_SECRET_KEY": "swagger-demo-session-secret-not-logged",
       "LOG_FILE": str(LOG_FILE), "ADMIN_EMAIL": ADMIN_EMAIL, "ADMIN_PASSWORD": ADMIN_PASSWORD,
       "ADMIN_NAME": "Support Administrator"}

results: list[dict] = []
session_trace: dict[str, dict] = {}
state: dict = {}


# ------------------------------------------------------------------ server management
def start_server(cmd: list[str], db_name: str) -> subprocess.Popen:
    db = ROOT / db_name
    if db.exists():
        db.unlink()
    env = {**ENV, "DATABASE_URL": f"sqlite:///./{db_name}"}
    if "seed" not in " ".join(cmd):
        subprocess.run([sys.executable, "seed_admin.py"], cwd=ROOT, env=env, check=True,
                       stdout=subprocess.DEVNULL)
    proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(60):
        try:
            if httpx.get(BASE + "/openapi.json", timeout=1).status_code == 200:
                return proc
        except Exception:
            time.sleep(0.5)
    proc.kill()
    raise RuntimeError("server did not start")


def stop_server(proc: subprocess.Popen) -> None:
    proc.terminate()
    proc.wait(timeout=15)


# ------------------------------------------------------------------------- log capture
def log_size() -> int:
    return LOG_FILE.stat().st_size if LOG_FILE.exists() else 0


def new_log_lines(start: int) -> list[str]:
    time.sleep(0.25)
    with open(LOG_FILE, "rb") as fh:
        fh.seek(start)
        text = fh.read().decode("utf-8")
    # keep only record-start lines (drop traceback continuation lines)
    return [ln for ln in text.splitlines() if ln[:4].isdigit() and " | " in ln]


# ----------------------------------------------------------------------- swagger driver
BANNER_JS = """([title, line1, line2]) => {
  const el = arguments[0];
}"""


def add_banner(block, sid, title, expected, actual, ok):
    block.evaluate(
        """(el, args) => {
            const [sid, title, expected, actual, ok] = args;
            const d = document.createElement('div');
            d.style.cssText = 'background:#0f172a;color:#fff;padding:10px 14px;margin:-1px -1px 8px -1px;' +
                              'font-family:Arial,sans-serif;border-radius:4px 4px 0 0;';
            const a = document.createElement('div');
            a.style.cssText = 'font-size:16px;font-weight:700;';
            a.textContent = sid + ' - ' + title;
            const b = document.createElement('div');
            b.style.cssText = 'font-size:13px;margin-top:3px;color:' + (ok ? '#86efac' : '#fca5a5');
            b.textContent = 'Swagger UI (http://127.0.0.1:8000/docs)   |   Expected: HTTP ' + expected +
                            '   |   Actual: HTTP ' + actual + (ok ? '   |   PASS' : '   |   MISMATCH');
            d.appendChild(a); d.appendChild(b);
            el.prepend(d);
        }""", [sid, title, str(expected), str(actual), ok])


def swagger_call(page, method, template, path_params, body):
    page.goto(BASE + "/docs")
    page.wait_for_selector(".swagger-ui .opblock")
    block = page.locator(
        f'.opblock.opblock-{method.lower()}:has(.opblock-summary-path[data-path="{template}"])').first
    block.locator(".opblock-summary-control").click()
    block.locator("button.try-out__btn").click()
    if body is not None:
        block.locator("textarea.body-param__text").fill(json.dumps(body, indent=2))
    for name, value in path_params.items():
        block.locator(f'tr[data-param-name="{name}"] input').fill(str(value))
    resolved = template
    for name, value in path_params.items():
        resolved = resolved.replace("{" + name + "}", str(value))
    with page.expect_response(
            lambda r: r.request.method == method and urlparse(r.url).path == resolved) as info:
        block.locator("button.execute").click()
    response = info.value
    block.locator(".live-responses-table").wait_for()
    page.wait_for_timeout(500)
    return block, response, resolved


def S(sid, folder, title, page, method, template, *, body=None, params=None, expect, log=None,
      fname=None, shot=True, trace=False):
    """Execute one scenario in Swagger UI, screenshot it, verify status + log line."""
    params = params or {}
    start = log_size()
    block, response, resolved = swagger_call(page, method, template, params, body)
    actual = response.status
    try:
        payload = response.json()
    except Exception:
        payload = None
    lines = new_log_lines(start)
    ok = actual == expect
    matched = ""
    if log:
        level, text = log
        for ln in lines:
            if f"| {level}" in ln and text in ln:
                matched = ln
                break
    if shot:
        add_banner(block, sid, title, expect, actual, ok)
        dest = SHOTS / folder / fname
        dest.parent.mkdir(parents=True, exist_ok=True)
        block.screenshot(path=str(dest))
    if trace:
        session_trace[sid] = {
            "title": title, "method": method, "path": resolved, "status": actual,
            "request_cookie": response.request.all_headers().get("cookie", ""),
            "set_cookie": response.all_headers().get("set-cookie", ""),
        }
    rec = {"id": sid, "folder": folder, "title": title, "method": method, "path": resolved,
           "request_body": body, "expected": expect, "actual": actual, "status_ok": ok,
           "screenshot": f"{folder}/{fname}" if shot else "", "log_expect": list(log) if log else None,
           "log_verified": bool(matched) if log else None, "log_line": matched, "log_lines": lines}
    results.append(rec)
    flag = "OK " if ok and (matched or not log) else "!! "
    print(f"{flag}{sid:5} {method:6} {resolved:28} expected={expect} actual={actual} log={'yes' if matched else 'NO'}")
    if not ok or (log and not matched):
        print("     response:", payload, "\n     new log lines:", lines)
    return payload


def main():
    for sub in ("Positive", "Negative", "Exceptions", "Additional", "Session_Demonstration"):
        for old in (SHOTS / sub).glob("*"):
            old.unlink()
    LOG_FILE.parent.mkdir(exist_ok=True)
    if LOG_FILE.exists():
        LOG_FILE.unlink()                      # fresh log generated by this run only

    ASHA = {"name": "Asha Rao", "email": "asha@example.com", "password": "Support@123"}
    TICKET = {"title": "Unable to access email",
              "description": "The email application displays an access error.",
              "category": "Technical", "priority": "Medium"}

    server = start_server([sys.executable, "-m", "uvicorn", "main:app", "--host", "127.0.0.1",
                           "--port", "8000", "--log-level", "warning"], "swagger_demo.db")
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()

            def new_page():
                ctx = browser.new_context(viewport={"width": 1300, "height": 900}, device_scale_factor=1.5)
                return ctx, ctx.new_page()

            _, anon = new_page()
            user_ctx, user = new_page()
            _, user2 = new_page()
            _, admin = new_page()

            P, N, A = "Positive", "Negative", "Additional"
            # ---- anonymous access first
            S("N06", N, "Access dashboard without login", anon, "GET", "/dashboard", expect=401,
              log=("WARNING", "Unauthorized access attempt"), fname="N06_DashboardWithoutLogin.png")

            # ---- registration
            S("P01", P, "Register a new normal user", user, "POST", "/register", body=ASHA, expect=201,
              log=("INFO", "User registered successfully"), fname="P01_Register.png")
            S("N01", N, "Register with invalid email", user, "POST", "/register",
              body={**ASHA, "email": "asha.example.com"}, expect=422,
              log=("WARNING", "Invalid request data"), fname="N01_InvalidEmail.png")
            S("N02", N, "Register with duplicate email", user, "POST", "/register", body=ASHA, expect=409,
              log=("WARNING", "Registration failed: email already registered"), fname="N02_DuplicateEmail.png")
            S("N03", N, "Register without mandatory fields (name missing)", user, "POST", "/register",
              body={"email": "asha@example.com", "password": "Support@123"}, expect=422,
              log=("WARNING", "Invalid request data"), fname="N03_MissingFields.png")
            S("N18", N, "Public registration tries to assign admin role", user, "POST", "/register",
              body={"name": "Mallory", "email": "mallory@example.com", "password": "Support@123", "role": "admin"},
              expect=422, log=("WARNING", "body.role"), fname="N18_AdminRoleViaRegistration.png")

            # ---- login
            S("N04", N, "Login with incorrect password", user, "POST", "/login",
              body={"email": "asha@example.com", "password": "WrongPassword"}, expect=401,
              log=("WARNING", "Invalid login credentials"), fname="N04_IncorrectPassword.png")
            S("N05", N, "Login with unregistered email", user, "POST", "/login",
              body={"email": "unknown@example.com", "password": "Support@123"}, expect=401,
              log=("WARNING", "Invalid login credentials"), fname="N05_UnregisteredEmail.png")
            S("P02", P, "Login using valid credentials (session created)", user, "POST", "/login",
              body={"email": "asha@example.com", "password": "Support@123"}, expect=200,
              log=("INFO", "User logged in successfully"), fname="P02_Login.png", trace=True)
            S("P03", P, "Access user dashboard (session cookie sent)", user, "GET", "/dashboard", expect=200,
              log=("INFO", "User dashboard viewed"), fname="P03_UserDashboard.png", trace=True)

            # ---- ticket creation + validation failures
            t1 = S("P04", P, "Create a support ticket", user, "POST", "/tickets", body=TICKET, expect=201,
                   log=("INFO", "Ticket created successfully"), fname="P04_CreateTicket.png")["id"]
            S("A01", A, "user_id in request body is rejected (ownership from session)", user, "POST", "/tickets",
              body={**TICKET, "user_id": 99}, expect=422, log=("WARNING", "body.user_id"),
              fname="A01_UserIdInBodyRejected.png")
            S("N09", N, "Create ticket with missing title", user, "POST", "/tickets",
              body={k: v for k, v in TICKET.items() if k != "title"}, expect=422,
              log=("WARNING", "body.title"), fname="N09_MissingTitle.png")
            S("N10", N, "Create ticket with empty description", user, "POST", "/tickets",
              body={**TICKET, "description": ""}, expect=422, log=("WARNING", "body.description"),
              fname="N10_EmptyDescription.png")
            S("N11", N, "Create ticket with invalid priority", user, "POST", "/tickets",
              body={**TICKET, "priority": "Urgent"}, expect=422, log=("WARNING", "body.priority"),
              fname="N11_InvalidPriority.png")
            S("A02", A, "Create ticket with invalid category", user, "POST", "/tickets",
              body={"title": "Invoice question", "description": "Please explain the invoice.",
                    "category": "Accounts", "priority": "Low"}, expect=422,
              log=("WARNING", "body.category"), fname="A02_InvalidCategoryOnCreate.png")

            # ---- retrieval + caching
            S("P05", P, "Retrieve all personal tickets (database, then cached)", user, "GET", "/tickets",
              expect=200, log=("INFO", "source=database"), fname="P05_RetrieveTickets.png")
            S("A03", A, "Second GET /tickets is served from the in-memory cache", user, "GET", "/tickets",
              expect=200, log=("INFO", "source=cache"), fname="A03_CacheHit.png")
            S("P06", P, "Retrieve individual ticket", user, "GET", "/tickets/{ticket_id}",
              params={"ticket_id": t1}, expect=200, log=("INFO", "Ticket retrieved"),
              fname="P06_RetrieveTicket.png")

            # ---- updates
            S("P07", P, "Update ticket using PUT", user, "PUT", "/tickets/{ticket_id}", params={"ticket_id": t1},
              body={"title": "Unable to access email", "description": "The issue still occurs after restarting.",
                    "category": "Technical", "priority": "High"}, expect=200,
              log=("INFO", "method=PUT"), fname="P07_UpdateTicketPUT.png")
            S("A04", A, "Cache invalidated after update: GET /tickets reads the database again", user, "GET",
              "/tickets", expect=200, log=("INFO", "source=database"), fname="A04_CacheInvalidatedAfterUpdate.png")
            S("N15", N, "Update ticket with invalid category (PUT)", user, "PUT", "/tickets/{ticket_id}",
              params={"ticket_id": t1}, body={"title": "Unable to access email", "description": "Retry",
              "category": "Accounts", "priority": "High"}, expect=422, log=("WARNING", "body.category"),
              fname="N15_InvalidCategoryUpdate.png")
            S("P08", P, "Partially update ticket using PATCH (only priority)", user, "PATCH",
              "/tickets/{ticket_id}", params={"ticket_id": t1}, body={"priority": "Medium"}, expect=200,
              log=("INFO", "method=PATCH"), fname="P08_PatchTicket.png")
            S("N12", N, "Retrieve a non-existing ticket", user, "GET", "/tickets/{ticket_id}",
              params={"ticket_id": 9999}, expect=404, log=("WARNING", "Ticket not found"),
              fname="N12_GetNonExistingTicket.png")
            S("N13", N, "Update a non-existing ticket", user, "PUT", "/tickets/{ticket_id}",
              params={"ticket_id": 9999}, body=TICKET, expect=404, log=("WARNING", "Ticket not found"),
              fname="N13_UpdateNonExistingTicket.png")
            S("N14", N, "Delete a non-existing ticket", user, "DELETE", "/tickets/{ticket_id}",
              params={"ticket_id": 9999}, expect=404, log=("WARNING", "Ticket not found"),
              fname="N14_DeleteNonExistingTicket.png")

            # ---- second normal user: cross-user access
            S("A05", A, "Register a second normal user (Ben)", user2, "POST", "/register",
              body={"name": "Ben Iyer", "email": "ben@example.com", "password": "Support@123"}, expect=201,
              log=("INFO", "User registered successfully"), fname="A05_RegisterSecondUser.png")
            S("A06", A, "Login as the second normal user", user2, "POST", "/login",
              body={"email": "ben@example.com", "password": "Support@123"}, expect=200,
              log=("INFO", "User logged in successfully"), fname="A06_LoginSecondUser.png")
            S("N08", N, "Access another user's ticket (policy: 403 Forbidden)", user2, "GET",
              "/tickets/{ticket_id}", params={"ticket_id": t1}, expect=403,
              log=("WARNING", "Forbidden access"), fname="N08_AccessOtherUsersTicket.png")
            S("A07", A, "Delete another user's ticket is forbidden", user2, "DELETE", "/tickets/{ticket_id}",
              params={"ticket_id": t1}, expect=403, log=("WARNING", "Forbidden access"),
              fname="A07_DeleteOtherUsersTicket.png")

            # ---- normal user against administrator endpoints
            S("N07", N, "Access admin dashboard as normal user", user, "GET", "/admin/dashboard", expect=403,
              log=("WARNING", "Forbidden access"), fname="N07_AdminDashboardAsUser.png", trace=True)
            S("N17", N, "Normal user attempts administrator ticket update", user, "PATCH",
              "/admin/tickets/{ticket_id}", params={"ticket_id": t1}, body={"status": "Closed"}, expect=403,
              log=("WARNING", "Forbidden access"), fname="N17_AdminTicketUpdateAsUser.png")

            # ---- second ticket, delete own ticket, logout
            t2 = S("A08", A, "Create a second ticket (to be deleted by its owner)", user, "POST", "/tickets",
                   body={"title": "Invoice question", "description": "Please explain the invoice.",
                         "category": "Billing", "priority": "Low"}, expect=201,
                   log=("INFO", "Ticket created successfully"), fname="A08_CreateSecondTicket.png")["id"]
            S("P09", P, "Delete own ticket", user, "DELETE", "/tickets/{ticket_id}", params={"ticket_id": t2},
              expect=200, log=("INFO", "Ticket deleted"), fname="P09_DeleteOwnTicket.png")
            S("P10", P, "Logout (session cleared)", user, "POST", "/logout", expect=200,
              log=("INFO", "User logged out"), fname="P10_Logout.png", trace=True)
            S("N16", N, "Access protected endpoint after logout", user, "GET", "/tickets", expect=401,
              log=("WARNING", "Unauthorized access attempt"), fname="N16_AccessAfterLogout.png", trace=True)

            # ---- administrator workflow
            S("P11", P, "Administrator login (admin session created)", admin, "POST", "/login",
              body={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, expect=200,
              log=("INFO", "User logged in successfully"), fname="P11_AdminLogin.png", trace=True)
            S("P12", P, "Access admin dashboard", admin, "GET", "/admin/dashboard", expect=200,
              log=("INFO", "Admin dashboard viewed"), fname="P12_AdminDashboard.png", trace=True)
            S("P13", P, "Retrieve all registered users", admin, "GET", "/admin/users", expect=200,
              log=("INFO", "Admin retrieved all users"), fname="P13_AdminAllUsers.png")
            S("P14", P, "Retrieve all tickets", admin, "GET", "/admin/tickets", expect=200,
              log=("INFO", "Admin retrieved all tickets"), fname="P14_AdminAllTickets.png")
            S("P15", P, "Administrator updates ticket status", admin, "PATCH", "/admin/tickets/{ticket_id}",
              params={"ticket_id": t1}, body={"status": "In Progress"}, expect=200,
              log=("INFO", "Admin activity"), fname="P15_AdminUpdateStatus.png")
            S("P16", P, "Administrator updates priority", admin, "PATCH", "/admin/tickets/{ticket_id}",
              params={"ticket_id": t1}, body={"priority": "Low"}, expect=200,
              log=("INFO", "Admin activity"), fname="P16_AdminUpdatePriority.png")
            S("A09", A, "Administrator updates status and priority together", admin, "PATCH",
              "/admin/tickets/{ticket_id}", params={"ticket_id": t1},
              body={"status": "In Progress", "priority": "High"}, expect=200,
              log=("INFO", "Admin activity"), fname="A09_AdminUpdateStatusAndPriority.png")
            S("A10", A, "Administrator cannot create tickets (role matrix)", admin, "POST", "/tickets",
              body=TICKET, expect=403, log=("WARNING", "Forbidden access"), fname="A10_AdminCannotCreateTicket.png")
            S("P17", P, "Administrator deletes ticket", admin, "DELETE", "/tickets/{ticket_id}",
              params={"ticket_id": t1}, expect=200, log=("INFO", "Admin activity"),
              fname="P17_AdminDeleteTicket.png")
            S("A11", A, "Administrator logout", admin, "POST", "/logout", expect=200,
              log=("INFO", "User logged out"), fname="A11_AdminLogout.png")
            S("A12", A, "Admin endpoint after admin logout is rejected", admin, "GET", "/admin/users",
              expect=401, log=("WARNING", "Unauthorized access attempt"), fname="A12_AdminAfterLogout.png")
            browser.close()
    finally:
        stop_server(server)

    # ================================================ exception scenarios (controlled failures)
    server = start_server([sys.executable, "scripts/fault_demo_server.py"], "swagger_demo_faults.db")
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            ctx = browser.new_context(viewport={"width": 1300, "height": 900}, device_scale_factor=1.5)
            page = ctx.new_page()
            # normal set-up (real requests, real session) before faults are switched on
            ctx.request.post(BASE + "/register", data=ASHA)
            assert ctx.request.post(BASE + "/login", data={"email": ASHA["email"], "password": ASHA["password"]}).ok
            assert ctx.request.post(BASE + "/tickets", data=TICKET).ok

            def fault(mode):
                httpx.post(f"{BASE}/_fault/{mode}")

            E = "Exceptions"
            fault("create_db_error")
            S("E01", E, "Database operation fails during ticket creation (controlled)", page, "POST", "/tickets",
              body=TICKET, expect=500, log=("ERROR", "Database operation failed while creating ticket"),
              fname="E01_DatabaseFailure.png")
            fault("retrieve_db_error")
            S("E02", E, "Database operation fails during ticket retrieval (controlled)", page, "GET", "/tickets",
              expect=500, log=("ERROR", "Database operation failed while retrieving tickets"),
              fname="E02_RetrievalFailure.png")
            fault("update_unexpected")
            S("E03", E, "Unexpected exception during ticket update (controlled)", page, "PUT",
              "/tickets/{ticket_id}", params={"ticket_id": 1},
              body={**TICKET, "priority": "High"}, expect=500,
              log=("ERROR", "Unexpected application exception during PUT /tickets/1"),
              fname="E03_UpdateException.png")
            fault("delete_unexpected")
            S("E04", E, "Unexpected exception during ticket deletion (controlled)", page, "DELETE",
              "/tickets/{ticket_id}", params={"ticket_id": 1}, expect=500,
              log=("ERROR", "Unexpected application exception during DELETE /tickets/1"),
              fname="E04_DeleteException.png")
            fault("mock_dependency_raises")
            S("E05", E, "Mocked dependency (MagicMock) raises an exception", page, "GET",
              "/tickets/{ticket_id}", params={"ticket_id": 1}, expect=500,
              log=("ERROR", "Unexpected application exception during GET /tickets/1"),
              fname="E05_MockedDependencyException.png")
            fault("db_session_fails")
            S("E06", E, "Database session dependency fails (controlled)", page, "GET", "/tickets",
              expect=500, log=("ERROR", "Database operation failed: GET /tickets"),
              fname="E06_DatabaseSessionFailure.png")
            fault("none")
            browser.close()
    finally:
        stop_server(server)

    (SUBMISSION / "Pytest_Results").mkdir(exist_ok=True)
    out = SUBMISSION / "Logs" / "scenario_run_results.json"
    out.write_text(json.dumps({"results": results, "session_trace": session_trace}, indent=2))
    bad = [r["id"] for r in results if not r["status_ok"] or (r["log_expect"] and not r["log_verified"])]
    print(f"\nScenarios executed: {len(results)}   problems: {bad or 'none'}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
