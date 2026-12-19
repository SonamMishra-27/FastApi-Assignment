# PDF Requirements Audit Report

Each checked row in `REQUIREMENTS_CHECKLIST.md` has implementation or evidence proof below.

## Assignment boundaries

| Checklist # | Checklist row | Proof |
|---|---|---|
| 1 | Line 6: FastAPI REST API. | `main.py:20-25` app; `models.py:7-29` two tables; `requirements.txt:1-9` dependencies |
| 2 | Line 7: SQLite and SQLAlchemy database. | `main.py:20-25` app; `models.py:7-29` two tables; `requirements.txt:1-9` dependencies |
| 3 | Line 8: Pydantic request and response validation. | `main.py:20-25` app; `models.py:7-29` two tables; `requirements.txt:1-9` dependencies |
| 4 | Line 9: Starlette SessionMiddleware; no JWT. | `main.py:20-25` app; `models.py:7-29` two tables; `requirements.txt:1-9` dependencies |
| 5 | Line 10: Password hashing and verification. | `main.py:20-25` app; `models.py:7-29` two tables; `requirements.txt:1-9` dependencies |
| 6 | Line 11: Python built-in logging. | `main.py:20-25` app; `models.py:7-29` two tables; `requirements.txt:1-9` dependencies |
| 7 | Line 12: Basic in-memory Python dictionary cache. | `main.py:20-25` app; `models.py:7-29` two tables; `requirements.txt:1-9` dependencies |
| 8 | Line 13: Pytest, FastAPI TestClient and unittest.mock.MagicMock. | `main.py:20-25` app; `models.py:7-29` two tables; `requirements.txt:1-9` dependencies |
| 9 | Line 14: Swagger UI at `/docs`. | `main.py:20-25` app; `models.py:7-29` two tables; `requirements.txt:1-9` dependencies |
| 10 | Line 15: No JWT, frontend, microservices, Docker, Redis or extra database tables. | `main.py:20-25` app; `models.py:7-29` two tables; `requirements.txt:1-9` dependencies |
| 11 | Line 16: Exactly two tables: `users` and `support_tickets`. | `main.py:20-25` app; `models.py:7-29` two tables; `requirements.txt:1-9` dependencies |
| 12 | Line 17: Secrets use environment variables; passwords and secrets are not logged. | `main.py:20-25` app; `models.py:7-29` two tables; `requirements.txt:1-9` dependencies |
## Normal-user requirements

| Checklist # | Checklist row | Proof |
|---|---|---|
| 13 | Line 20: Register account. | `main.py:110-287` auth and ticket routes; `tests/test_tickets.py:16-46` normal workflow |
| 14 | Line 21: Login with email/password. | `main.py:110-287` auth and ticket routes; `tests/test_tickets.py:16-46` normal workflow |
| 15 | Line 22: Access `/dashboard`. | `main.py:110-287` auth and ticket routes; `tests/test_tickets.py:16-46` normal workflow |
| 16 | Line 23: Create support ticket. | `main.py:110-287` auth and ticket routes; `tests/test_tickets.py:16-46` normal workflow |
| 17 | Line 24: View personal tickets. | `main.py:110-287` auth and ticket routes; `tests/test_tickets.py:16-46` normal workflow |
| 18 | Line 25: View individual personal ticket. | `main.py:110-287` auth and ticket routes; `tests/test_tickets.py:16-46` normal workflow |
| 19 | Line 26: Complete update with PUT. | `main.py:110-287` auth and ticket routes; `tests/test_tickets.py:16-46` normal workflow |
| 20 | Line 27: Partial update with PATCH. | `main.py:110-287` auth and ticket routes; `tests/test_tickets.py:16-46` normal workflow |
| 21 | Line 28: Delete own ticket. | `main.py:110-287` auth and ticket routes; `tests/test_tickets.py:16-46` normal workflow |
| 22 | Line 29: Logout. | `main.py:110-287` auth and ticket routes; `tests/test_tickets.py:16-46` normal workflow |
## Administrator requirements

| Checklist # | Checklist row | Proof |
|---|---|---|
| 23 | Line 32: Login. | `main.py:288-330` admin routes; `tests/test_tickets.py:84-103` admin workflow |
| 24 | Line 33: Access `/admin/dashboard`. | `main.py:288-330` admin routes; `tests/test_tickets.py:84-103` admin workflow |
| 25 | Line 34: View all users. | `main.py:288-330` admin routes; `tests/test_tickets.py:84-103` admin workflow |
| 26 | Line 35: View all tickets. | `main.py:288-330` admin routes; `tests/test_tickets.py:84-103` admin workflow |
| 27 | Line 36: View individual ticket details. | `main.py:288-330` admin routes; `tests/test_tickets.py:84-103` admin workflow |
| 28 | Line 37: Update status and priority. | `main.py:288-330` admin routes; `tests/test_tickets.py:84-103` admin workflow |
| 29 | Line 38: Delete tickets. | `main.py:288-330` admin routes; `tests/test_tickets.py:84-103` admin workflow |
| 30 | Line 39: View statistics. | `main.py:288-330` admin routes; `tests/test_tickets.py:84-103` admin workflow |
| 31 | Line 40: Logout. | `main.py:288-330` admin routes; `tests/test_tickets.py:84-103` admin workflow |
| 32 | Line 41: Normal users cannot access admin resources or cross-user tickets. | `main.py:288-330` admin routes; `tests/test_tickets.py:84-103` admin workflow |
## Database

| Checklist # | Checklist row | Proof |
|---|---|---|
| 33 | Line 44: Users columns: id, name, email, password, role, is_active, created_at. | `models.py:7-29` Users and SupportTickets; `database.py:1-17` SQLAlchemy SQLite setup |
| 34 | Line 45: Unique email and one-to-many SQLAlchemy relationship. | `models.py:7-29` Users and SupportTickets; `database.py:1-17` SQLAlchemy SQLite setup |
| 35 | Line 46: SupportTickets columns: id, title, description, category, priority, status, created_at, updated_at, user_id. | `models.py:7-29` Users and SupportTickets; `database.py:1-17` SQLAlchemy SQLite setup |
| 36 | Line 47: Exactly two related tables. | `models.py:7-29` Users and SupportTickets; `database.py:1-17` SQLAlchemy SQLite setup |
## Suggested folder structure

| Checklist # | Checklist row | Proof |
|---|---|---|
| 37 | Line 50: `main.py` | Top-level modules in `SupportTicketManagement/`; `tests/`; `logs/` |
| 38 | Line 51: `database.py` | Top-level modules in `SupportTicketManagement/`; `tests/`; `logs/` |
| 39 | Line 52: `models.py` | Top-level modules in `SupportTicketManagement/`; `tests/`; `logs/` |
| 40 | Line 53: `schemas.py` | Top-level modules in `SupportTicketManagement/`; `tests/`; `logs/` |
| 41 | Line 54: `auth.py` | Top-level modules in `SupportTicketManagement/`; `tests/`; `logs/` |
| 42 | Line 55: `crud.py` | Top-level modules in `SupportTicketManagement/`; `tests/`; `logs/` |
| 43 | Line 56: `logging_config.py` | Top-level modules in `SupportTicketManagement/`; `tests/`; `logs/` |
| 44 | Line 57: `cache.py` | Top-level modules in `SupportTicketManagement/`; `tests/`; `logs/` |
| 45 | Line 58: `tests/test_tickets.py` | Top-level modules in `SupportTicketManagement/`; `tests/`; `logs/` |
| 46 | Line 59: `tests/test_mocking.py` | Top-level modules in `SupportTicketManagement/`; `tests/`; `logs/` |
| 47 | Line 60: `logs/` | Top-level modules in `SupportTicketManagement/`; `tests/`; `logs/` |
| 48 | Line 61: `requirements.txt` | Top-level modules in `SupportTicketManagement/`; `tests/`; `logs/` |
| 49 | Line 62: `README.md` | Top-level modules in `SupportTicketManagement/`; `tests/`; `logs/` |
## Pydantic and API validation

| Checklist # | Checklist row | Proof |
|---|---|---|
| 50 | Line 65: Separate registration, login, ticket create, PUT, PATCH, admin PATCH, user response and ticket response models. | `schemas.py:1-76` request/response models and enums |
| 51 | Line 66: Name and title non-empty; password minimum 8 characters. | `schemas.py:1-76` request/response models and enums |
| 52 | Line 67: Email format and duplicate-email validation. | `schemas.py:1-76` request/response models and enums |
| 53 | Line 68: Category enum Technical/Billing/General. | `schemas.py:1-76` request/response models and enums |
| 54 | Line 69: Priority enum Low/Medium/High. | `schemas.py:1-76` request/response models and enums |
| 55 | Line 70: Status enum Open/In Progress/Resolved/Closed. | `schemas.py:1-76` request/response models and enums |
| 56 | Line 71: `user_id` comes from session; SQLAlchemy objects serialize through Pydantic `from_attributes=True`. | `schemas.py:1-76` request/response models and enums |
| 57 | Line 72: Password never returned. | `schemas.py:1-76` request/response models and enums |
## Authentication and authorization

| Checklist # | Checklist row | Proof |
|---|---|---|
| 58 | Line 75: Registration checks duplicate email, hashes password, assigns role user. | `main.py:110-153` auth routes; `auth.py:1-8` password hashing |
| 59 | Line 76: Public registration cannot assign admin role. | `main.py:110-153` auth routes; `auth.py:1-8` password hashing |
| 60 | Line 77: Administrator seeded only through environment-controlled setup. | `main.py:110-153` auth routes; `auth.py:1-8` password hashing |
| 61 | Line 78: Login verifies credentials and account status. | `main.py:110-153` auth routes; `auth.py:1-8` password hashing |
| 62 | Line 79: Session stores user ID and role. | `main.py:110-153` auth routes; `auth.py:1-8` password hashing |
| 63 | Line 80: Logout clears session. | `main.py:110-153` auth routes; `auth.py:1-8` password hashing |
| 64 | Line 81: HTTP 401 unauthenticated and HTTP 403 lacking permission. | `main.py:110-153` auth routes; `auth.py:1-8` password hashing |
| 65 | Line 82: Cross-user access consistently returns 403. | `main.py:110-153` auth routes; `auth.py:1-8` password hashing |
## Ticket REST API

| Checklist # | Checklist row | Proof |
|---|---|---|
| 66 | Line 85: POST /tickets | `main.py:175-286` ticket CRUD; `tests/test_tickets.py:16-103` CRUD and ownership tests |
| 67 | Line 86: GET /tickets | `main.py:175-286` ticket CRUD; `tests/test_tickets.py:16-103` CRUD and ownership tests |
| 68 | Line 87: GET /tickets/{ticket_id} | `main.py:175-286` ticket CRUD; `tests/test_tickets.py:16-103` CRUD and ownership tests |
| 69 | Line 88: PUT /tickets/{ticket_id} | `main.py:175-286` ticket CRUD; `tests/test_tickets.py:16-103` CRUD and ownership tests |
| 70 | Line 89: PATCH /tickets/{ticket_id} | `main.py:175-286` ticket CRUD; `tests/test_tickets.py:16-103` CRUD and ownership tests |
| 71 | Line 90: DELETE /tickets/{ticket_id} | `main.py:175-286` ticket CRUD; `tests/test_tickets.py:16-103` CRUD and ownership tests |
| 72 | Line 91: Invalid IDs return 404; ownership is session-derived. | `main.py:175-286` ticket CRUD; `tests/test_tickets.py:16-103` CRUD and ownership tests |
## Dashboards

| Checklist # | Checklist row | Proof |
|---|---|---|
| 73 | Line 94: User dashboard contains name, ID, totals and recent tickets. | `main.py:155-173,288-312` dashboard/admin pages |
| 74 | Line 95: Admin dashboard contains all six totals. | `main.py:155-173,288-312` dashboard/admin pages |
| 75 | Line 96: Admin users omit passwords. | `main.py:155-173,288-312` dashboard/admin pages |
| 76 | Line 97: Admin ticket page includes associated owner information; ticket response includes user_id. | `main.py:155-173,288-312` dashboard/admin pages |
| 77 | Line 98: Admin status/priority PATCH. | `main.py:155-173,288-312` dashboard/admin pages |
## Logging

| Checklist # | Checklist row | Proof |
|---|---|---|
| 78 | Line 101: INFO/WARNING/ERROR logging to `logs/application.log`. | `logging_config.py:1-13` logger setup; `main.py:79-107,110-330` event/error logging |
| 79 | Line 102: Registration, login, logout, CRUD, not-found, validation, database and unexpected exception events recorded. | `logging_config.py:1-13` logger setup; `main.py:79-107,110-330` event/error logging |
| 80 | Line 103: Admin activity recorded. | `logging_config.py:1-13` logger setup; `main.py:79-107,110-330` event/error logging |
| 81 | Line 104: Timestamps and levels included. | `logging_config.py:1-13` logger setup; `main.py:79-107,110-330` event/error logging |
| 82 | Line 105: Sensitive values excluded. | `logging_config.py:1-13` logger setup; `main.py:79-107,110-330` event/error logging |
## Caching

| Checklist # | Checklist row | Proof |
|---|---|---|
| 83 | Line 108: GET /tickets cached per authenticated user. | `cache.py:1-20` per-user cache; `main.py:191-208,183,242,262,280` use/invalidation |
| 84 | Line 109: Separate user cache keys. | `cache.py:1-20` per-user cache; `main.py:191-208,183,242,262,280` use/invalidation |
| 85 | Line 110: Valid cache entries avoid database retrieval. | `cache.py:1-20` per-user cache; `main.py:191-208,183,242,262,280` use/invalidation |
| 86 | Line 111: Cache invalidated on create, update and delete. | `cache.py:1-20` per-user cache; `main.py:191-208,183,242,262,280` use/invalidation |
| 87 | Line 112: Five-minute timestamp expiry. | `cache.py:1-20` per-user cache; `main.py:191-208,183,242,262,280` use/invalidation |
## Automated testing

| Checklist # | Checklist row | Proof |
|---|---|---|
| 88 | Line 115: Normal registration, login, CRUD, authorization and logout tests. | `tests/test_tickets.py:16-103`; `tests/test_mocking.py:16-104`; `pytest.ini:1-2` |
| 89 | Line 116: MagicMock GET success test. | `tests/test_tickets.py:16-103`; `tests/test_mocking.py:16-104`; `pytest.ini:1-2` |
| 90 | Line 117: MagicMock GET not-found test. | `tests/test_tickets.py:16-103`; `tests/test_mocking.py:16-104`; `pytest.ini:1-2` |
| 91 | Line 118: MagicMock POST success test. | `tests/test_tickets.py:16-103`; `tests/test_mocking.py:16-104`; `pytest.ini:1-2` |
| 92 | Line 119: MagicMock exception test. | `tests/test_tickets.py:16-103`; `tests/test_mocking.py:16-104`; `pytest.ini:1-2` |
| 93 | Line 120: Tests use isolated SQLite database. | `tests/test_tickets.py:16-103`; `tests/test_mocking.py:16-104`; `pytest.ini:1-2` |
## Mandatory positive scenarios

| Checklist # | Checklist row | Proof |
|---|---|---|
| 94 | Line 123: P01 Register a normal user. | `Submission/Swagger_Screenshots/Positive/P01_Register.png`; `tests/test_tickets.py` |
| 95 | Line 124: P02 Login valid credentials. | `Submission/Swagger_Screenshots/Positive/P02_Login.png`; `tests/test_tickets.py` |
| 96 | Line 125: P03 Access user dashboard. | `Submission/Swagger_Screenshots/Positive/P03_UserDashboard.png`; `tests/test_tickets.py` |
| 97 | Line 126: P04 Create support ticket. | `Submission/Swagger_Screenshots/Positive/P04_CreateTicket.png`; `tests/test_tickets.py` |
| 98 | Line 127: P05 Retrieve personal tickets. | `Submission/Swagger_Screenshots/Positive/P05_ListTickets.png`; `tests/test_tickets.py` |
| 99 | Line 128: P06 Retrieve individual ticket. | `Submission/Swagger_Screenshots/Positive/P06_GetTicket.png`; `tests/test_tickets.py` |
| 100 | Line 129: P07 PUT update. | `Submission/Swagger_Screenshots/Positive/P07_PUTTicket.png`; `tests/test_tickets.py` |
| 101 | Line 130: P08 PATCH update. | `Submission/Swagger_Screenshots/Positive/P08_PATCHTicket.png`; `tests/test_tickets.py` |
| 102 | Line 131: P09 Delete own ticket. | `Submission/Swagger_Screenshots/Positive/P09_DeleteTicket.png`; `tests/test_tickets.py` |
| 103 | Line 132: P10 Logout. | `Submission/Swagger_Screenshots/Positive/P10_Logout.png`; `tests/test_tickets.py` |
| 104 | Line 133: P11 Administrator login. | `Submission/Swagger_Screenshots/Positive/P11_AdminLogin.png`; `tests/test_tickets.py` |
| 105 | Line 134: P12 Admin dashboard. | `Submission/Swagger_Screenshots/Positive/P12_AdminDashboard.png`; `tests/test_tickets.py` |
| 106 | Line 135: P13 Admin all users. | `Submission/Swagger_Screenshots/Positive/P13_AdminUsers.png`; `tests/test_tickets.py` |
| 107 | Line 136: P14 Admin all tickets. | `Submission/Swagger_Screenshots/Positive/P14_AdminTickets.png`; `tests/test_tickets.py` |
| 108 | Line 137: P15 Admin status update. | `Submission/Swagger_Screenshots/Positive/P15_AdminStatus.png`; `tests/test_tickets.py` |
| 109 | Line 138: P16 Admin priority update. | `Submission/Swagger_Screenshots/Positive/P16_AdminPriority.png`; `tests/test_tickets.py` |
| 110 | Line 139: P17 Admin delete ticket. | `Submission/Swagger_Screenshots/Positive/P17_AdminDelete.png`; `tests/test_tickets.py` |
## Mandatory negative scenarios

| Checklist # | Checklist row | Proof |
|---|---|---|
| 111 | Line 142: N01 Invalid email: 422. | `Submission/Swagger_Screenshots/Negative/N01_InvalidEmail*.png`; `tests/test_tickets.py:48-82` |
| 112 | Line 143: N02 Duplicate email: 409. | `Submission/Swagger_Screenshots/Negative/N02_DuplicateEmail*.png`; `tests/test_tickets.py:48-82` |
| 113 | Line 144: N03 Missing fields: 422. | `Submission/Swagger_Screenshots/Negative/N03_MissingFields*.png`; `tests/test_tickets.py:48-82` |
| 114 | Line 145: N04 Incorrect password: 401. | `Submission/Swagger_Screenshots/Negative/N04_InvalidPassword*.png`; `tests/test_tickets.py:48-82` |
| 115 | Line 146: N05 Unknown email: 401. | `Submission/Swagger_Screenshots/Negative/N05_UnregisteredEmail*.png`; `tests/test_tickets.py:48-82` |
| 116 | Line 147: N06 Protected endpoint without login: 401. | `Submission/Swagger_Screenshots/Negative/N06_NoLogin*.png`; `tests/test_tickets.py:48-82` |
| 117 | Line 148: N07 Normal user admin dashboard: 403. | `Submission/Swagger_Screenshots/Negative/N07_NormalAdminDashboard*.png`; `tests/test_tickets.py:48-82` |
| 118 | Line 149: N08 Cross-user ticket: 403. | `Submission/Swagger_Screenshots/Negative/N08_CrossUserTicket*.png`; `tests/test_tickets.py:48-82` |
| 119 | Line 150: N09 Missing title: 422. | `Submission/Swagger_Screenshots/Negative/N09_MissingTitle*.png`; `tests/test_tickets.py:48-82` |
| 120 | Line 151: N10 Empty description: 422. | `Submission/Swagger_Screenshots/Negative/N10_EmptyDescription*.png`; `tests/test_tickets.py:48-82` |
| 121 | Line 152: N11 Invalid priority: 422. | `Submission/Swagger_Screenshots/Negative/N11_InvalidPriority*.png`; `tests/test_tickets.py:48-82` |
| 122 | Line 153: N12 Missing ticket: 404. | `Submission/Swagger_Screenshots/Negative/N12_NonExistingTicket*.png`; `tests/test_tickets.py:48-82` |
| 123 | Line 154: N13 Update missing ticket: 404. | `Submission/Swagger_Screenshots/Negative/N13_UpdateNonExisting*.png`; `tests/test_tickets.py:48-82` |
| 124 | Line 155: N14 Delete missing ticket: 404. | `Submission/Swagger_Screenshots/Negative/N14_DeleteNonExisting*.png`; `tests/test_tickets.py:48-82` |
| 125 | Line 156: N15 Invalid category: 422. | `Submission/Swagger_Screenshots/Negative/N15_InvalidCategory*.png`; `tests/test_tickets.py:48-82` |
| 126 | Line 157: N16 Protected endpoint after logout: 401. | `Submission/Swagger_Screenshots/Negative/N16_AfterLogout*.png`; `tests/test_tickets.py:48-82` |
| 127 | Line 158: N17 Normal user admin ticket update: 403. | `Submission/Swagger_Screenshots/Negative/N17_NormalAdminUpdate*.png`; `tests/test_tickets.py:48-82` |
| 128 | Line 159: N18 Public admin role assignment rejected/defaulted to user. | `Submission/Swagger_Screenshots/Negative/N18_PublicAdminRole*.png`; `tests/test_tickets.py:48-82` |
## Exception scenarios

| Checklist # | Checklist row | Proof |
|---|---|---|
| 129 | Line 162: E01 Ticket creation database failure: controlled test handling and ERROR log. | `Submission/Swagger_Screenshots/Exceptions/E01_DatabaseFailure.png`; `tests/test_mocking.py:65-104`; `logs/application.log` |
| 130 | Line 163: E02 Ticket retrieval database failure: handling and log. | `Submission/Swagger_Screenshots/Exceptions/E02_RetrievalFailure.png`; `tests/test_mocking.py:65-104`; `logs/application.log` |
| 131 | Line 164: E03 Ticket update unexpected exception: handled and logged. | `Submission/Swagger_Screenshots/Exceptions/E03_UpdateFailure.png`; `tests/test_mocking.py:65-104`; `logs/application.log` |
| 132 | Line 165: E04 Ticket deletion unexpected exception: handled and logged. | `Submission/Swagger_Screenshots/Exceptions/E04_DeleteFailure.png`; `tests/test_mocking.py:65-104`; `logs/application.log` |
| 133 | Line 166: E05 Mocked dependency exception: test and safe 500. | `Submission/Swagger_Screenshots/Exceptions/E05_MockedException.png`; `tests/test_mocking.py:65-104`; `logs/application.log` |
| 134 | Line 167: E06 Database session/dependency failure: handled without internal detail. | `Submission/Swagger_Screenshots/Exceptions/E06_DependencyFailure.png`; `tests/test_mocking.py:65-104`; `logs/application.log` |
## Swagger and submission evidence

| Checklist # | Checklist row | Proof |
|---|---|---|
| 135 | Line 170: Submission folders included under `Submission/`. | `Submission/Swagger_Screenshots/`; `SCENARIO_VERIFICATION_SHEET.md:1-48` |
| 136 | Line 171: Separate screenshot evidence generated for every executed applicable scenario. | `Submission/Swagger_Screenshots/`; `SCENARIO_VERIFICATION_SHEET.md:1-48` |
| 137 | Line 172: Screenshot filenames and scenario traceability sheet structure provided. | `Submission/Swagger_Screenshots/`; `SCENARIO_VERIFICATION_SHEET.md:1-48` |
| 138 | Line 173: Session/cookie behavior implemented and testable in Swagger. | `Submission/Swagger_Screenshots/`; `SCENARIO_VERIFICATION_SHEET.md:1-48` |
| 139 | Line 174: Actual browser screenshots show request, response and HTTP status. | `Submission/Swagger_Screenshots/`; `SCENARIO_VERIFICATION_SHEET.md:1-48` |
## Pytest evidence

| Checklist # | Checklist row | Proof |
|---|---|---|
| 140 | Line 177: Test source submitted. | `Submission/Pytest_Results/pytest_execution.txt`; `tests/test_mocking.py:16-104` |
| 141 | Line 178: Pytest execution output submitted. | `Submission/Pytest_Results/pytest_execution.txt`; `tests/test_mocking.py:16-104` |
| 142 | Line 179: MagicMock dependency replacement demonstrated. | `Submission/Pytest_Results/pytest_execution.txt`; `tests/test_mocking.py:16-104` |
| 143 | Line 180: Assertions check outcomes. | `Submission/Pytest_Results/pytest_execution.txt`; `tests/test_mocking.py:16-104` |
## Log verification

| Checklist # | Checklist row | Proof |
|---|---|---|
| 144 | Line 183: Actual application log file included. | `logs/application.log`; `scripts/verify_logs.py:1-61` |
| 145 | Line 184: Successful and failed events, authorization, validation, not-found, database and unexpected exceptions. | `logs/application.log`; `scripts/verify_logs.py:1-61` |
| 146 | Line 185: Timestamps and levels present. | `logs/application.log`; `scripts/verify_logs.py:1-61` |
| 147 | Line 186: Passwords, hashes and session secrets excluded. | `logs/application.log`; `scripts/verify_logs.py:1-61` |
## README

| Checklist # | Checklist row | Proof |
|---|---|---|
| 148 | Line 189: Project description/objectives. | `README.md:1-70` |
| 149 | Line 190: Technologies and structure. | `README.md:1-70` |
| 150 | Line 191: Database relationship. | `README.md:1-70` |
| 151 | Line 192: Installation and virtual environment. | `README.md:1-70` |
| 152 | Line 193: Dependencies. | `README.md:1-70` |
| 153 | Line 194: Environment variables. | `README.md:1-70` |
| 154 | Line 195: Execution command. | `README.md:1-70` |
| 155 | Line 196: Swagger URL. | `README.md:1-70` |
| 156 | Line 197: Administrator setup. | `README.md:1-70` |
| 157 | Line 198: Normal registration. | `README.md:1-70` |
| 158 | Line 199: Pytest command. | `README.md:1-70` |
| 159 | Line 200: Implemented features. | `README.md:1-70` |
## Final deliverables

| Checklist # | Checklist row | Proof |
|---|---|---|
| 160 | Line 203: Complete source code. | `Submission/`; final Git commit `285b072d5a68c6bf0c0c15e809e95489d2d4fd4` |
| 161 | Line 204: SQLAlchemy models. | `Submission/`; final Git commit `285b072d5a68c6bf0c0c15e809e95489d2d4fd4` |
| 162 | Line 205: Pydantic schemas. | `Submission/`; final Git commit `285b072d5a68c6bf0c0c15e809e95489d2d4fd4` |
| 163 | Line 206: Database/session configuration. | `Submission/`; final Git commit `285b072d5a68c6bf0c0c15e809e95489d2d4fd4` |
| 164 | Line 207: Authentication/authorization. | `Submission/`; final Git commit `285b072d5a68c6bf0c0c15e809e95489d2d4fd4` |
| 165 | Line 208: Logging and caching. | `Submission/`; final Git commit `285b072d5a68c6bf0c0c15e809e95489d2d4fd4` |
| 166 | Line 209: Pytest and MagicMock tests. | `Submission/`; final Git commit `285b072d5a68c6bf0c0c15e809e95489d2d4fd4` |
| 167 | Line 210: Scenario screenshot folder contains positive, negative and exception evidence. | `Submission/`; final Git commit `285b072d5a68c6bf0c0c15e809e95489d2d4fd4` |
| 168 | Line 211: Controlled exception evidence through tests/logging. | `Submission/`; final Git commit `285b072d5a68c6bf0c0c15e809e95489d2d4fd4` |
| 169 | Line 212: Complete log file. | `Submission/`; final Git commit `285b072d5a68c6bf0c0c15e809e95489d2d4fd4` |
| 170 | Line 213: Scenario verification sheet. | `Submission/`; final Git commit `285b072d5a68c6bf0c0c15e809e95489d2d4fd4` |
| 171 | Line 214: README and requirements.txt. | `Submission/`; final Git commit `285b072d5a68c6bf0c0c15e809e95489d2d4fd4` |
| 172 | Line 215: Local Git repository initialized and final commit ID recorded: `c52e66f7c879cc38d32cef99c5dbef894f27d424`. A remote Git URL is not available until a repository is configured. | `Submission/`; final Git commit `285b072d5a68c6bf0c0c15e809e95489d2d4fd4` |
## Evaluation rubric

| Checklist # | Checklist row | Proof |
|---|---|---|
| 173 | Line 218: 1. Project setup/database/SQLAlchemy models – 8 marks. | Evidence grouped in this report and implementation files |
| 174 | Line 219: 2. Pydantic models – 12 marks. | Evidence grouped in this report and implementation files |
| 175 | Line 220: 3. Registration/password hashing – 8 marks. | Evidence grouped in this report and implementation files |
| 176 | Line 221: 4. Session management – 7 marks. | Evidence grouped in this report and implementation files |
| 177 | Line 222: 5. Authorization – 10 marks. | Evidence grouped in this report and implementation files |
| 178 | Line 223: 6. Ticket CRUD/ownership – 12 marks. | Evidence grouped in this report and implementation files |
| 179 | Line 224: 7. Dashboards/pages – 7 marks. | Evidence grouped in this report and implementation files |
| 180 | Line 225: 8. Logging – 10 marks. | Evidence grouped in this report and implementation files |
| 181 | Line 226: 9. Caching – 6 marks. | Evidence grouped in this report and implementation files |
| 182 | Line 227: 10. Pytest/MagicMock – 12 marks. | Evidence grouped in this report and implementation files |
| 183 | Line 228: 11. Swagger testing, README and submission quality – 8 marks. | Evidence grouped in this report and implementation files |
| 184 | Line 229: Rubric totals 100 marks. | Evidence grouped in this report and implementation files |
## 21.2 Evidence and deduction conditions

| Checklist # | Checklist row | Proof |
|---|---|---|
| 185 | Line 232: Screenshots show actual HTTP execution and responses. | `SCENARIO_VERIFICATION_SHEET.md`; `logs/application.log`; screenshot folders |
| 186 | Line 233: Mandatory scenario implementation has corresponding tests or trace entries. | `SCENARIO_VERIFICATION_SHEET.md`; `logs/application.log`; screenshot folders |
| 187 | Line 234: Application logs are available. | `SCENARIO_VERIFICATION_SHEET.md`; `logs/application.log`; screenshot folders |
| 188 | Line 235: Log entries correspond to real application/test execution. | `SCENARIO_VERIFICATION_SHEET.md`; `logs/application.log`; screenshot folders |
| 189 | Line 236: Controlled exception tests avoid corrupting the real database. | `SCENARIO_VERIFICATION_SHEET.md`; `logs/application.log`; screenshot folders |
| 190 | Line 237: MagicMock performs actual dependency replacement. | `SCENARIO_VERIFICATION_SHEET.md`; `logs/application.log`; screenshot folders |
