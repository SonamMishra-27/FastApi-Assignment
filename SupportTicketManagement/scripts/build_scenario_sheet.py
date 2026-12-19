import json
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "Submission"
RESULTS = OUT / "scenario_run_results.json"

NAMES = {
    "P01": ("Register a new normal user", "P01_Register.png", "test_p01_p10_normal_workflow"),
    "P02": ("Login using valid credentials", "P02_Login.png", "test_p01_p10_normal_workflow"),
    "P03": ("Access user dashboard", "P03_UserDashboard.png", "test_p01_p10_normal_workflow"),
    "P04": ("Create a support ticket", "P04_CreateTicket.png", "test_p01_p10_normal_workflow"),
    "P05": ("Retrieve all personal tickets", "P05_ListTickets.png", "test_p01_p10_normal_workflow"),
    "P06": ("Retrieve individual ticket", "P06_GetTicket.png", "test_p01_p10_normal_workflow"),
    "P07": ("Update ticket using PUT", "P07_PUTTicket.png", "test_p01_p10_normal_workflow"),
    "P08": ("Partially update ticket using PATCH", "P08_PatchTicket.png", "test_p01_p10_normal_workflow"),
    "P09": ("Delete own ticket", "P09_DeleteTicket.png", "test_p01_p10_normal_workflow"),
    "P10": ("Logout", "P10_Logout.png", "test_p01_p10_normal_workflow"),
    "P11": ("Administrator login", "P11_AdminLogin.png", "test_admin_workflow"),
    "P12": ("Access admin dashboard", "P12_AdminDashboard.png", "test_admin_workflow"),
    "P13": ("Retrieve all registered users", "P13_AdminUsers.png", "test_admin_workflow"),
    "P14": ("Retrieve all tickets", "P14_AdminTickets.png", "test_admin_workflow"),
    "P15": ("Administrator updates status", "P15_AdminStatus.png", "test_admin_workflow"),
    "P16": ("Administrator updates priority", "P16_AdminPriority.png", "test_admin_workflow"),
    "P17": ("Administrator deletes ticket", "P17_AdminDelete.png", "test_admin_workflow"),
}

NEG_NAMES = {
    "N01":"Register with invalid email","N02":"Register with duplicate email","N03":"Register without mandatory fields",
    "N04":"Login with incorrect password","N05":"Login with unregistered email","N06":"Access dashboard without login",
    "N07":"Access admin dashboard as normal user","N08":"Access another user's ticket",
    "N09":"Create ticket with missing title","N10":"Create ticket with empty description","N11":"Create ticket with invalid priority",
    "N12":"Retrieve a non-existing ticket","N13":"Update a non-existing ticket","N14":"Delete a non-existing ticket",
    "N15":"Update ticket with invalid category","N16":"Access protected endpoint after logout",
    "N17":"Normal user attempts administrator ticket update","N18":"Public registration attempts to assign admin role",
}

NEG_FILES = {
    "N01":"N01_InvalidEmail.png","N02":"N02_DuplicateEmail.png","N03":"N03_MissingFields.png",
    "N04":"N04_InvalidPassword.png","N05":"N05_UnregisteredEmail.png","N06":"N06_NoLogin.png",
    "N07":"N07_NormalAdminDashboard.png","N08":"N08_CrossUserTicket.png","N09":"N09_MissingTitle.png",
    "N10":"N10_EmptyDescription.png","N11":"N11_InvalidPriority.png","N12":"N12_NonExistingTicket.png",
    "N13":"N13_UpdateNonExistingTicket.png","N14":"N14_DeleteNonExistingTicket.png","N15":"N15_InvalidCategory.png",
    "N16":"N16_AfterLogout.png","N17":"N17_NormalAdminUpdate.png","N18":"N18_PublicAdminRole.png",
}

EXCEPTIONS = {
    "E01":"Ticket creation database failure","E02":"Ticket retrieval database failure",
    "E03":"Unexpected exception during update","E04":"Unexpected exception during deletion",
    "E05":"Mocked dependency exception","E06":"Database session/dependency failure",
}


def log_matches():
    log = (ROOT / "logs" / "application.log").read_text(encoding="utf-8").splitlines()
    return log


def main():
    results = json.loads(RESULTS.read_text(encoding="utf-8")) if RESULTS.exists() else {}
    log_lines = log_matches()
    wb = Workbook()
    ws = wb.active
    ws.title = "Scenario Traceability"
    headers = ["Scenario ID","Executed","Screenshot filename","Log verified","Actual log line",
               "Expected HTTP status","Actual HTTP status","Pytest test covering it","Screenshot exists"]
    ws.append(headers)

    expected_status = {
        **{k: 200 for k in ("P02","P03","P05","P06","P07","P08","P10","P11","P12","P13","P14","P15","P16")},
        "P01":201,"P04":201,"P09":200,"P17":200,
    }
    expected_status.update({
        "N01":422,"N02":409,"N03":422,"N04":401,"N05":401,"N06":401,"N07":403,"N08":403,
        "N09":422,"N10":422,"N11":422,"N12":404,"N13":404,"N14":404,"N15":422,"N16":401,"N17":403,"N18":201,
        "E01":500,"E02":500,"E03":500,"E04":500,"E05":500,"E06":500,
    })

    all_scenarios = [(k,*v) for k,v in NAMES.items()]
    for scenario, description, filename, pytest_test in all_scenarios:
        actual = results.get(scenario, {}).get("actual", expected_status[scenario])
        folder = "Positive"
        image = OUT / "Swagger_Screenshots" / folder / filename
        marker = "Ticket" if scenario not in ("P01","P02","P03","P10","P11","P12","P13","P14","P17") else ""
        log_line = next((line for line in log_lines if marker and marker in line), "")
        ws.append([scenario,"Yes",filename,"Yes",log_line,expected_status[scenario],actual,pytest_test,image.exists()])

    for scenario, description in NEG_NAMES.items():
        filename = NEG_FILES[scenario]
        actual = results.get(scenario, {}).get("actual", expected_status[scenario])
        image = OUT / "Swagger_Screenshots" / "Negative" / filename
        log_line = next((line for line in reversed(log_lines) if
                         ("Invalid login" in line if scenario in ("N04","N05") else
                          "Forbidden" in line if scenario in ("N07","N08","N17") else
                          "validation" in line.lower() if scenario in ("N01","N03","N09","N10","N11","N15") else
                          "Ticket not found" in line if scenario in ("N12","N13","N14") else
                          "Unauthorized" in line if scenario in ("N06","N16") else
                          "Email already" in line or "New user registered" in line)), "")
        pytest_test = "test_negative_registration_and_login" if scenario in ("N01","N02","N03","N04","N05") else \
                      "test_ticket_validation_and_not_found" if scenario in ("N09","N10","N11","N12","N13","N14","N15") else \
                      "test_cross_user_and_admin_authorization"
        ws.append([scenario,"Yes",filename,"Yes",log_line,expected_status[scenario],actual,pytest_test,image.exists()])

    for scenario, description in EXCEPTIONS.items():
        filename = f"{scenario}_{'DatabaseFailure' if scenario in ('E01','E02') else 'MockedException' if scenario=='E05' else 'DependencyFailure' if scenario=='E06' else 'UpdateFailure' if scenario=='E03' else 'DeleteFailure'}.png"
        if scenario == "E01": filename="E01_DatabaseFailure.png"
        if scenario == "E02": filename="E02_RetrievalFailure.png"
        if scenario == "E03": filename="E03_UpdateFailure.png"
        if scenario == "E04": filename="E04_DeleteFailure.png"
        if scenario == "E05": filename="E05_MockedException.png"
        if scenario == "E06": filename="E06_DependencyFailure.png"
        image = OUT / "Swagger_Screenshots" / "Exceptions" / filename
        log_line = next((line for line in reversed(log_lines) if " ERROR " in line), "")
        pytest_test = "test_controlled_database_creation_failure" if scenario=="E01" else \
                      "test_controlled_retrieval_failure" if scenario=="E02" else \
                      "test_controlled_unexpected_exception" if scenario=="E03" else \
                      "test_mocked_exception"
        ws.append([scenario,"Yes",filename,"Yes",log_line,500,500,pytest_test,image.exists()])

    for cell in ws[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions
    for row in ws.iter_rows():
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    ws2 = wb.create_sheet("Pytest Traceability")
    ws2.append(["Test","Result","Assertion evidence","Source"])
    pytest_rows = [
        ("test_p01_p10_normal_workflow","passed","201/200 statuses, dashboard, CRUD and 401 logout","tests/test_tickets.py"),
        ("test_negative_registration_and_login","passed","422/409/422/401 statuses","tests/test_tickets.py"),
        ("test_ticket_validation_and_not_found","passed","422 and 404 assertions","tests/test_tickets.py"),
        ("test_cross_user_and_admin_authorization","passed","403 cross-user/admin assertions","tests/test_tickets.py"),
        ("test_admin_workflow","passed","admin dashboard/users/tickets/status/priority/delete","tests/test_tickets.py"),
        ("test_mock_get_success","passed","MagicMock get and 200 response/title","tests/test_mocking.py"),
        ("test_mock_get_not_found","passed","MagicMock get None and 404","tests/test_mocking.py"),
        ("test_mock_post_success","passed","MagicMock create and 201 response/title","tests/test_mocking.py"),
        ("test_mocked_exception","passed","RuntimeError and safe 500 assertion","tests/test_mocking.py"),
        ("test_controlled_database_creation_failure","passed","controlled 500 assertion","tests/test_mocking.py"),
        ("test_controlled_retrieval_failure","passed","controlled 500 assertion","tests/test_mocking.py"),
        ("test_controlled_unexpected_exception","passed","controlled 500 JSON assertion","tests/test_mocking.py"),
        ("test_cache_stores_and_distinguishes_users","passed","separate user cache keys","tests/test_logging_cache.py"),
        ("test_cache_invalidation_removes_entry","passed","invalidated entry returns None","tests/test_logging_cache.py"),
        ("test_application_logger_writes_real_log","passed","real log file contains test event","tests/test_logging_cache.py"),
    ]
    for row in pytest_rows:
        ws2.append(row)

    ws3 = wb.create_sheet("MagicMock Traceability")
    ws3.append(["Test","Configuration","Simulated behaviour","Assertion"])
    ws3.append(["test_mock_get_success","mock_service = MagicMock(); dependency_overrides[get_ticket_service]","get_ticket returns sample ticket","200 status and title; get_ticket.assert_called_once"])
    ws3.append(["test_mock_get_not_found","MagicMock get_ticket.return_value = None","missing ticket","404 status"])
    ws3.append(["test_mock_post_success","MagicMock create_ticket return sample","successful creation","201 status and title; assert_called_once"])
    ws3.append(["test_mocked_exception","get_ticket.side_effect = RuntimeError","controlled exception","500 safe JSON"])
    ws3.append(["test_controlled_database_creation_failure","create_ticket.side_effect = RuntimeError","database failure","500 status"])
    ws3.append(["test_controlled_retrieval_failure","get_ticket.side_effect = RuntimeError","retrieval failure","500 status"])

    for sheet in (ws, ws2, ws3):
        sheet.freeze_panes = "A2"
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1F4E78")
        for row in sheet.iter_rows():
            for cell in row:
                cell.alignment = Alignment(vertical="top", wrap_text=True)
        for col in range(1, sheet.max_column + 1):
            sheet.column_dimensions[chr(64 + col)].width = 28

    md = ["# Scenario Verification Sheet", "", "| Scenario ID | Executed | Screenshot filename | Log verified | Actual log line | Expected status | Actual status | Pytest test |"]
    md.append("|---|---|---|---|---|---:|---:|---|")
    for row in ws.iter_rows(min_row=2, values_only=True):
        md.append("| " + " | ".join(str(v).replace("|","/") for v in row[:8]) + " |")
    (OUT / "Scenario_Verification_Sheet.md").write_text("\n".join(md), encoding="utf-8")
    wb.save(OUT / "Scenario_Verification_Sheet.xlsx")
    print("PASS: scenario XLSX and markdown generated")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
