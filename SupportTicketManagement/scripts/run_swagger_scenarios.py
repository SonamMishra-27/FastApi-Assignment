import json
import sys
import httpx
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
BASE = "http://127.0.0.1:8000"
OUT = ROOT / "Submission" / "Swagger_Screenshots"
RESULTS = ROOT / "Submission" / "scenario_run_results.json"

POSITIVES = {
    "P01": ("POST", "/register", {"name": "Asha Rao", "email": "asha@example.com", "password": "Evidence@123"}),
    "P02": ("POST", "/login", {"email": "asha@example.com", "password": "Evidence@123"}),
    "P03": ("GET", "/dashboard", None),
    "P04": ("POST", "/tickets", {"title": "Unable to access email", "description": "The email application displays an access error.", "category": "Technical", "priority": "Medium"}),
    "P05": ("GET", "/tickets", None),
    "P06": ("GET", "/tickets/{ticket_id}", None),
    "P07": ("PUT", "/tickets/{ticket_id}", {"title": "Unable to access email", "description": "Issue continues after restarting.", "category": "Technical", "priority": "High"}),
    "P08": ("PATCH", "/tickets/{ticket_id}", {"priority": "High"}),
    "P09": ("DELETE", "/tickets/{ticket_id}", None),
    "P10": ("POST", "/logout", None),
    "P11": ("POST", "/login", {"email": "admin@example.com", "password": "EvidenceAdmin@123"}),
    "P12": ("GET", "/admin/dashboard", None),
    "P13": ("GET", "/admin/users", None),
    "P14": ("GET", "/admin/tickets", None),
    "P15": ("PATCH", "/admin/tickets/{ticket_id}", {"status": "In Progress"}),
    "P16": ("PATCH", "/admin/tickets/{ticket_id}", {"priority": "High"}),
    "P17": ("DELETE", "/tickets/{ticket_id}", None),
}

NEGATIVES = {
    "N01": ("POST", "/register", {"name": "Asha Rao", "email": "asha.example.com", "password": "Evidence@123"}, 422),
    "N02": ("POST", "/register", {"name": "Asha Rao", "email": "asha@example.com", "password": "Evidence@123"}, 409),
    "N03": ("POST", "/register", {"email": "asha@example.com", "password": "Evidence@123"}, 422),
    "N04": ("POST", "/login", {"email": "asha@example.com", "password": "WrongPassword"}, 401),
    "N05": ("POST", "/login", {"email": "unknown@example.com", "password": "Evidence@123"}, 401),
    "N06": ("GET", "/dashboard", None, 401),
    "N07": ("GET", "/admin/dashboard", None, 403),
    "N08": ("GET", "/tickets/{ticket_id}", None, 403),
    "N09": ("POST", "/tickets", {"description": "Missing title", "category": "Technical", "priority": "Low"}, 422),
    "N10": ("POST", "/tickets", {"title": "Empty description", "description": "", "category": "Technical", "priority": "Low"}, 422),
    "N11": ("POST", "/tickets", {"title": "Invalid priority", "description": "Test", "category": "Technical", "priority": "Urgent"}, 422),
    "N12": ("GET", "/tickets/{ticket_id}", None, 404),
    "N13": ("PUT", "/tickets/{ticket_id}", {"title": "Missing", "description": "Missing", "category": "Technical", "priority": "Low"}, 404),
    "N14": ("DELETE", "/tickets/{ticket_id}", None, 404),
    "N15": ("POST", "/tickets", {"title": "Invalid category", "description": "Test", "category": "Accounts", "priority": "Low"}, 422),
    "N16": ("GET", "/dashboard", None, 401),
    "N17": ("PATCH", "/admin/tickets/{ticket_id}", {"status": "Closed"}, 403),
    "N18": ("POST", "/register", {"name": "Public Admin", "email": "public-admin@example.com", "password": "Evidence@123", "role": "admin"}, 201),
}


def find_opblock(page, method, path):
    opclass = {"GET": "get", "POST": "post", "PUT": "put", "PATCH": "patch", "DELETE": "delete"}[method]
    opblocks = page.locator(f".opblock.opblock-{opclass}")
    for i in range(opblocks.count()):
        block = opblocks.nth(i)
        summary = block.locator(".opblock-summary-path")
        if summary.count() and summary.first.inner_text().strip() == path:
            return block
    raise RuntimeError(f"Swagger operation not found: {method} {path}")


def execute(page, method, path, body=None, ticket_id=None):
    block = find_opblock(page, method, path)
    block.locator(".opblock-summary").click()
    page.wait_for_timeout(150)
    try_out = block.locator("button.try-out__btn")
    if try_out.count() and try_out.first.inner_text().strip() == "Try it out":
        try_out.first.click()
    if ticket_id is not None:
        inputs = block.locator("input")
        for i in range(inputs.count()):
            inp = inputs.nth(i)
            if inp.is_visible():
                inp.fill(str(ticket_id))
                break
    if body is not None:
        textarea = block.locator("textarea")
        if textarea.count():
            textarea.first.fill(json.dumps(body, ensure_ascii=False))
    execute_btn = block.locator("button.execute")
    with page.expect_response(lambda r: r.request.method == method) as response_info:
        execute_btn.click()
    response_result = response_info.value
    page.wait_for_timeout(700)
    response_text = block.locator(".responses-wrapper .highlight-code").first.inner_text().strip()
    return response_result.status, response_text


def main():
    for folder in ("Positive", "Negative", "Exceptions", "Session_Demonstration"):
        folder_path = OUT / folder
        folder_path.mkdir(parents=True, exist_ok=True)
        for old in folder_path.glob("*.png"):
            old.unlink()
    for folder in ("Positive", "Negative", "Exceptions", "Session_Demonstration"):
        (OUT / folder).mkdir(parents=True, exist_ok=True)
    results = {}
    mismatches = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        normal = browser.new_context()
        admin = browser.new_context()
        cross = browser.new_context()
        unauth = browser.new_context()
        normal_page = normal.new_page()
        admin_page = admin.new_page()

        def run(page, context_name, scenario, folder, filename, method, path, body, expected, ticket_id=None):
            page.goto(BASE + "/docs")
            page.wait_for_selector(".swagger-ui")
            page.wait_for_selector(".opblock-summary-path")
            status, response = execute(page, method, path, body, ticket_id)
            evidence = OUT / folder / filename
            block = find_opblock(page, method, path)
            block.screenshot(path=str(evidence))
            ok = status == expected
            results[scenario] = {
                "executed": True,
                "folder": folder,
                "filename": filename,
                "method": method,
                "path": path,
                "expected": expected,
                "actual": status,
                "passed": ok,
                "response": response,
            }
            if not ok:
                mismatches.append((scenario, expected, status))
            print(f"{scenario}: expected {expected}, actual {status} {'PASS' if ok else 'FAIL'}")

        # Normal user positive scenarios
        run(normal_page, "normal", "P01", "Positive", "P01_Register.png", *POSITIVES["P01"], 201)
        run(normal_page, "normal", "P02", "Positive", "P02_Login.png", *POSITIVES["P02"], 200)
        run(normal_page, "normal", "P03", "Positive", "P03_UserDashboard.png", *POSITIVES["P03"], 200)
        run(normal_page, "normal", "P04", "Positive", "P04_CreateTicket.png", *POSITIVES["P04"], 201)
        run(normal_page, "normal", "P05", "Positive", "P05_ListTickets.png", *POSITIVES["P05"], 200)
        run(normal_page, "normal", "P06", "Positive", "P06_GetTicket.png", *POSITIVES["P06"], 200, ticket_id=1)
        run(normal_page, "normal", "P07", "Positive", "P07_PUTTicket.png", *POSITIVES["P07"], 200, ticket_id=1)
        run(normal_page, "normal", "P08", "Positive", "P08_PatchTicket.png", *POSITIVES["P08"], 200, ticket_id=1)
        run(normal_page, "normal", "P09", "Positive", "P09_DeleteTicket.png", *POSITIVES["P09"], 200, ticket_id=1)
        run(normal_page, "normal", "P10", "Positive", "P10_Logout.png", *POSITIVES["P10"], 200)

        # Admin session and positive scenarios
        run(admin_page, "admin", "P11", "Positive", "P11_AdminLogin.png", *POSITIVES["P11"], 200)
        run(admin_page, "admin", "P12", "Positive", "P12_AdminDashboard.png", *POSITIVES["P12"], 200)
        run(admin_page, "admin", "P13", "Positive", "P13_AdminUsers.png", *POSITIVES["P13"], 200)
        run(admin_page, "admin", "P14", "Positive", "P14_AdminTickets.png", *POSITIVES["P14"], 200)

        # Create admin target with normal context before P15-P17
        run(normal_page, "normal", "P10_relogin", "Positive", "P10_Relogin.png",
            "POST", "/login", {"email":"asha@example.com","password":"Evidence@123"}, 200)
        run(normal_page, "normal", "P04_target", "Positive", "P04_TargetTicket.png", "POST", "/tickets",
            {"title": "Admin target", "description": "Target for administrator operations", "category": "General", "priority": "Low"}, 201)
        run(admin_page, "admin", "P15", "Positive", "P15_AdminStatus.png", *POSITIVES["P15"], 200, ticket_id=1)
        run(admin_page, "admin", "P16", "Positive", "P16_AdminPriority.png", *POSITIVES["P16"], 200, ticket_id=1)
        run(admin_page, "admin", "P17", "Positive", "P17_AdminDelete.png", *POSITIVES["P17"], 200, ticket_id=1)

        # Negative scenarios
        unauth_page = unauth.new_page()
        run(unauth_page, "unauth", "N01", "Negative", "N01_InvalidEmail.png", *NEGATIVES["N01"][:3], NEGATIVES["N01"][3])
        run(unauth_page, "unauth", "N02", "Negative", "N02_DuplicateEmail.png", *NEGATIVES["N02"][:3], NEGATIVES["N02"][3])
        run(unauth_page, "unauth", "N03", "Negative", "N03_MissingFields.png", *NEGATIVES["N03"][:3], NEGATIVES["N03"][3])
        run(unauth_page, "unauth", "N04", "Negative", "N04_InvalidPassword.png", *NEGATIVES["N04"][:3], NEGATIVES["N04"][3])
        run(unauth_page, "unauth", "N05", "Negative", "N05_UnregisteredEmail.png", *NEGATIVES["N05"][:3], NEGATIVES["N05"][3])

        # Re-register/login normal for authenticated negative scenarios
        run(normal_page, "normal", "N18_setup", "Negative", "N18_PublicAdminRole.png",
            "POST", "/register", {"name": "Role Test", "email": "role@example.com", "password": "Evidence@123", "role": "admin"}, 201)
        run(normal_page, "normal", "N18_login", "Negative", "N18_PublicAdminRole_Login.png",
            "POST", "/login", {"email": "role@example.com", "password": "Evidence@123"}, 200)

        run(normal_page, "normal", "N07", "Negative", "N07_NormalAdminDashboard.png", *NEGATIVES["N07"][:3], NEGATIVES["N07"][3])
        run(normal_page, "normal", "N09", "Negative", "N09_MissingTitle.png", *NEGATIVES["N09"][:3], NEGATIVES["N09"][3])
        run(normal_page, "normal", "N10", "Negative", "N10_EmptyDescription.png", *NEGATIVES["N10"][:3], NEGATIVES["N10"][3])
        run(normal_page, "normal", "N11", "Negative", "N11_InvalidPriority.png", *NEGATIVES["N11"][:3], NEGATIVES["N11"][3])
        run(normal_page, "normal", "N15", "Negative", "N15_InvalidCategory.png", *NEGATIVES["N15"][:3], NEGATIVES["N15"][3])
        run(normal_page, "normal", "N12", "Negative", "N12_NonExistingTicket.png", *NEGATIVES["N12"][:3], NEGATIVES["N12"][3], ticket_id=999999)
        run(normal_page, "normal", "N13", "Negative", "N13_UpdateNonExistingTicket.png", *NEGATIVES["N13"][:3], NEGATIVES["N13"][3], ticket_id=999999)
        run(normal_page, "normal", "N14", "Negative", "N14_DeleteNonExistingTicket.png", *NEGATIVES["N14"][:3], NEGATIVES["N14"][3], ticket_id=999999)

        # Cross-user access
        run(normal_page, "normal", "N08_create", "Negative", "N08_OwnerTicket.png",
            "POST", "/tickets", {"title": "Private ticket", "description": "Owner evidence", "category": "General", "priority": "Low"}, 201)
        cross_page = cross.new_page()
        run(cross_page, "cross", "N08_register", "Negative", "N08_CrossUserRegister.png",
            "POST", "/register", {"name": "Other User", "email": "other@example.com", "password": "Evidence@123"}, 201)
        run(cross_page, "cross", "N08_login", "Negative", "N08_CrossUserLogin.png",
            "POST", "/login", {"email": "other@example.com", "password": "Evidence@123"}, 200)
        run(cross_page, "cross", "N08", "Negative", "N08_CrossUserTicket.png",
            "GET", "/tickets/{ticket_id}", None, 403, ticket_id=1)

        run(normal_page, "normal", "N17", "Negative", "N17_NormalAdminUpdate.png",
            "PATCH", "/admin/tickets/{ticket_id}", {"status": "Closed"}, 403, ticket_id=3)
        run(normal_page, "normal", "N16_logout", "Negative", "N16_Logout.png", "POST", "/logout", None, 200)
        run(normal_page, "normal", "N16", "Negative", "N16_AfterLogout.png", "GET", "/dashboard", None, 401)
        run(normal_page, "normal", "N18", "Negative", "N18_PublicAdminRole.png",
            "POST", "/register", {"name": "Public Admin", "email": "public-admin@example.com", "password": "Evidence@123", "role": "admin"}, 201)
        run(unauth_page, "unauth", "N06", "Negative", "N06_NoLogin.png", "GET", "/dashboard", None, 401)

        # Session demonstration screenshots
        session_page = browser.new_context().new_page()
        run(session_page, "session", "SESSION_login", "Session_Demonstration", "01_LoginCookieSet.png",
            "POST", "/login", {"email": "asha@example.com", "password": "Evidence@123"}, 200)
        run(session_page, "session", "SESSION_authenticated", "Session_Demonstration", "02_CookieSentOnNextRequest.png",
            "GET", "/dashboard", None, 200)
        run(session_page, "session", "SESSION_logout", "Session_Demonstration", "03_LogoutClearsCookie.png",
            "POST", "/logout", None, 200)
        run(session_page, "session", "SESSION_401", "Session_Demonstration", "04_401AfterLogout.png",
            "GET", "/dashboard", None, 401)
        run(session_page, "session", "SESSION_admin_restriction", "Session_Demonstration", "05_AdminVsUserRestriction.png",
            "GET", "/admin/dashboard", None, 401)

        # Controlled fault-injection server on port 8001
        fault_context = browser.new_context()
        fault_page = fault_context.new_page()
        fault_page.goto("http://127.0.0.1:8001/docs")
        fault_page.wait_for_selector(".swagger-ui")
        fault_page.wait_for_selector(".opblock-summary-path")
        login_status, _ = execute(fault_page, "POST", "/login",
                                  {"email":"asha@example.com","password":"Evidence@123"})
        if login_status != 200:
            raise RuntimeError(f"Fault server login failed: {login_status}")
        fault_cases = [
            ("E01", "E01_DatabaseFailure.png", "e01", "POST", "/tickets", {"title":"Controlled failure","description":"Database failure","category":"General","priority":"Low"}, 500),
            ("E02", "E02_RetrievalFailure.png", "e02", "GET", "/tickets/{ticket_id}", None, 500),
            ("E03", "E03_UpdateFailure.png", "e03", "PUT", "/tickets/{ticket_id}", {"title":"Controlled","description":"Update failure","category":"General","priority":"Low"}, 500),
            ("E04", "E04_DeleteFailure.png", "e04", "DELETE", "/tickets/{ticket_id}", None, 500),
            ("E05", "E05_MockedException.png", "e05", "GET", "/tickets/{ticket_id}", None, 500),
            ("E06", "E06_DependencyFailure.png", "e06", "GET", "/tickets/{ticket_id}", None, 500),
        ]
        for scenario, filename, mode, method, path, body, expected in fault_cases:
            httpx.post(f"http://127.0.0.1:8001/__fault__/mode/{mode}")
            fault_page.goto("http://127.0.0.1:8001/docs")
            fault_page.wait_for_selector(".swagger-ui")
            status, response = execute(fault_page, method, path, body, ticket_id=1 if "{ticket_id}" in path or path.endswith("/1") else None)
            block = find_opblock(fault_page, method, path)
            evidence = OUT / "Exceptions" / filename
            block.screenshot(path=str(evidence))
            ok = status == expected
            results[scenario] = {
                "executed": True, "folder": "Exceptions", "filename": filename,
                "method": method, "path": path, "expected": expected, "actual": status,
                "passed": ok, "response": response,
            }
            if not ok:
                mismatches.append((scenario, expected, status))
            print(f"{scenario}: expected {expected}, actual {status} {'PASS' if ok else 'FAIL'}")

        browser.close()

    for extra in (
        "P10_Relogin.png", "P04_TargetTicket.png",
        "N18_PublicAdminRole_Login.png", "N08_OwnerTicket.png",
        "N08_CrossUserRegister.png", "N08_CrossUserLogin.png",
        "N16_Logout.png",
    ):
        (OUT / ("Positive" if extra.startswith("P") else "Negative") / extra).unlink(missing_ok=True)
    RESULTS.write_text(json.dumps(results, indent=2), encoding="utf-8")
    if mismatches:
        print("FAIL: status mismatches:", mismatches, file=sys.stderr)
        return 1
    print("PASS: all real Swagger scenarios matched expected statuses")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
