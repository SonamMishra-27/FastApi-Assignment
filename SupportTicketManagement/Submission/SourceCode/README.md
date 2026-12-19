# Online Support Ticket Management System

FastAPI REST API for normal-user and administrator support-ticket workflows.

## Technology and structure

- FastAPI, SQLAlchemy, SQLite, Pydantic
- Starlette SessionMiddleware session authentication
- Python logging and per-user in-memory dictionary cache
- Pytest and unittest.mock.MagicMock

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
  tests/
  logs/application.log
  requirements.txt
  README.md
```

## Database relationship

There are exactly two tables: `users` and `support_tickets`. One `User` has many `SupportTicket` rows. `SupportTicket.user_id` is a foreign key to `User.id`.

## Setup

```powershell
cd "C:\Users\Sonam\Desktop\Fast_Api Assignment\SupportTicketManagement"
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
$env:SESSION_SECRET="replace-with-a-long-random-secret"
$env:ADMIN_EMAIL="admin@example.com"
$env:ADMIN_PASSWORD="replace-with-a-strong-password"
```

## Run

```powershell
uvicorn main:app --reload
```

Open `http://127.0.0.1:8000/docs`.

## Accounts

Public `POST /register` creates normal users and ignores public administrator role claims. The administrator is created only by setting `ADMIN_EMAIL` and `ADMIN_PASSWORD` before application startup.

## Tests

```powershell
$env:SESSION_SECRET="test-session-secret"
pytest -q
```

## Submission evidence

- Scenario screenshots: `Submission/Swagger_Screenshots`
- Pytest output: `Submission/Pytest_Results/pytest_execution.txt`
- Application log: `Submission/Logs/application.log`
- Scenario trace: `SCENARIO_VERIFICATION_SHEET.md`
- Final commit: `c52e66f7c879cc38d32cef99c5dbef894f27d424`
