# Online Support Ticket Management System

## Project description

This project is a FastAPI REST API for registered normal users and an environment-seeded administrator. Normal users can register, establish a session, create and manage their own tickets, and view a personal dashboard. Administrators can view users and tickets, update status or priority, delete tickets, and view dashboard statistics.

## Technologies used

- FastAPI
- SQLite
- SQLAlchemy
- Pydantic
- Starlette `SessionMiddleware`
- Python `bcrypt` password hashing
- Python built-in logging
- Per-user in-memory dictionary cache
- Pytest and FastAPI `TestClient`
- `unittest.mock.MagicMock`
- Playwright for real Swagger and evidence automation

## Database relationship

The application creates exactly two tables: `users` and `support_tickets`. `users.id` is the primary key. `support_tickets.user_id` is a foreign key to `users.id`. Each user can have multiple tickets and every ticket belongs to one user.

## Actual folder structure

```text
SupportTicketManagement/
  main.py
  database.py
  models.py
  schemas.py
  auth.py
  crud.py
  logging_config.py
  cache.py
  AUDIT_REPORT.md
  SCENARIO_VERIFICATION_SHEET.md
  .gitignore
  seed_admin.py
  fault_server.py
  pytest.ini
  requirements.txt
  README.md
  logs/application.log
  tests/
    conftest.py
    test_tickets.py
    test_mocking.py
    test_logging_cache.py
  scripts/
    run_swagger_scenarios.py
    generate_pytest_evidence.py
    generate_magicmock_screenshots.py
    generate_log_screenshots.py
    build_scenario_sheet.py
    verify_logs.py
  Submission/
    SourceCode/
    Swagger_Screenshots/
      Positive/
      Negative/
      Exceptions/
      Session_Demonstration/
    Pytest_Results/
    Log_Screenshots/
    Logs/application.log
    Scenario_Verification_Sheet.xlsx
    Scenario_Verification_Sheet.md
    scenario_run_results.json
    AUDIT_REPORT.md
    README.md
```

## Virtual environment and installation

```powershell
cd "C:\Users\Sonam\Desktop\Fast_Api Assignment\SupportTicketManagement"
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m playwright install chromium
```

## Environment variables

```powershell
$env:SESSION_SECRET="use-a-long-random-secret"
$env:ADMIN_EMAIL="admin@example.com"
$env:ADMIN_PASSWORD="use-a-strong-admin-password"
$env:DATABASE_URL="sqlite:///./support_tickets.db"
```

`SESSION_SECRET` is required. `ADMIN_EMAIL` and `ADMIN_PASSWORD` are required for controlled administrator seeding.

## Fresh database and administrator setup

```powershell
python -c "from database import Base,engine; import models; Base.metadata.create_all(bind=engine)"
python seed_admin.py
```

The public `/register` endpoint always creates a normal user. Public requests containing `role=admin` do not promote the account.

## Run the application

```powershell
uvicorn main:app --host 127.0.0.1 --port 8000
```

Swagger UI: `http://127.0.0.1:8000/docs`

## Normal user registration and login

1. Use `POST /register` with `name`, `email`, and `password`.
2. Use `POST /login` with the registered email and password.
3. Swagger retains the signed session cookie in the browser context.
4. Use `/dashboard`, `/tickets`, and the ticket CRUD operations.
5. Use `POST /logout`; subsequent protected requests return HTTP 401.

## Authorization and cross-user policy

Unauthenticated protected requests return HTTP 401. Authenticated users without sufficient role return HTTP 403. For a normal user accessing another user's ticket, the project consistently returns HTTP 403.

Administrators may view all users and tickets and may update or delete any ticket. Normal users may not access administrator endpoints or create tickets as administrators.

## Caching

`GET /tickets` caches the logged-in user's ticket list in `cache.py` for 300 seconds. Cache keys contain the authenticated user ID, so cache entries are not shared across users. Ticket creation, PUT/PATCH update, and deletion invalidate the relevant owner's cache entry.

## Implemented features

- User registration and login
- Password hashing and account activation checks
- Session-based authentication and logout
- Role-based normal-user/administrator authorization
- Ticket CRUD and ownership enforcement
- User and administrator dashboards
- Pydantic validation and enums
- SQLAlchemy relationships
- Timestamped INFO/WARNING/ERROR logging
- Safe validation and exception responses
- Per-user 300-second cache
- Pytest and MagicMock evidence

## Test command

```powershell
$env:SESSION_SECRET="pytest-evidence-session-secret"
$env:ADMIN_EMAIL="admin@example.com"
$env:ADMIN_PASSWORD="PytestEvidenceAdmin@123"
python -m pytest -v
```

The suite currently contains 15 tests:

- 3 logging/cache tests
- 7 MagicMock and controlled-exception test functions
- 5 normal/negative/admin API test functions

## Real evidence generation

Delete the old database and log, seed the administrator, start `uvicorn main:app --host 127.0.0.1 --port 8000`, start the fault server with `uvicorn fault_server:fault_app --host 127.0.0.1 --port 8001`, then run:

```powershell
python scripts/run_swagger_scenarios.py
python scripts/generate_pytest_evidence.py
python scripts/generate_magicmock_screenshots.py
python scripts/generate_log_screenshots.py
python scripts/build_scenario_sheet.py
python scripts/verify_logs.py
```

`run_swagger_scenarios.py` uses Playwright to open real Swagger UI pages, click Try it out and Execute, verify the actual HTTP status, and save screenshots. Exception scenarios run against the controlled fault-injection server and do not modify the real database.

The evidence folders contain:

- 17 Positive Swagger screenshots
- 18 Negative Swagger screenshots
- 6 Exception Swagger screenshots
- 5 Session Demonstration screenshots
- Real terminal pytest screenshots and raw/JUnit output
- Readable real application-log screenshots
- `Scenario_Verification_Sheet.xlsx`
