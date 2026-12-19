# REQUIREMENTS CHECKLIST

All assignment items are checked only after implementation and verification.

## Assignment boundaries
- [x] FastAPI REST API.
- [x] SQLite and SQLAlchemy database.
- [x] Pydantic request and response validation.
- [x] Starlette SessionMiddleware; no JWT.
- [x] Password hashing and verification.
- [x] Python built-in logging.
- [x] Basic in-memory Python dictionary cache.
- [x] Pytest, FastAPI TestClient and unittest.mock.MagicMock.
- [x] Swagger UI at `/docs`.
- [x] No JWT, frontend, microservices, Docker, Redis or extra database tables.
- [x] Exactly two tables: `users` and `support_tickets`.
- [x] Secrets use environment variables; passwords and secrets are not logged.

## Normal-user requirements
- [x] Register account.
- [x] Login with email/password.
- [x] Access `/dashboard`.
- [x] Create support ticket.
- [x] View personal tickets.
- [x] View individual personal ticket.
- [x] Complete update with PUT.
- [x] Partial update with PATCH.
- [x] Delete own ticket.
- [x] Logout.

## Administrator requirements
- [x] Login.
- [x] Access `/admin/dashboard`.
- [x] View all users.
- [x] View all tickets.
- [x] View individual ticket details.
- [x] Update status and priority.
- [x] Delete tickets.
- [x] View statistics.
- [x] Logout.
- [x] Normal users cannot access admin resources or cross-user tickets.

## Database
- [x] Users columns: id, name, email, password, role, is_active, created_at.
- [x] Unique email and one-to-many SQLAlchemy relationship.
- [x] SupportTickets columns: id, title, description, category, priority, status, created_at, updated_at, user_id.
- [x] Exactly two related tables.

## Suggested folder structure
- [x] `main.py`
- [x] `database.py`
- [x] `models.py`
- [x] `schemas.py`
- [x] `auth.py`
- [x] `crud.py`
- [x] `logging_config.py`
- [x] `cache.py`
- [x] `tests/test_tickets.py`
- [x] `tests/test_mocking.py`
- [x] `logs/`
- [x] `requirements.txt`
- [x] `README.md`

## Pydantic and API validation
- [x] Separate registration, login, ticket create, PUT, PATCH, admin PATCH, user response and ticket response models.
- [x] Name and title non-empty; password minimum 8 characters.
- [x] Email format and duplicate-email validation.
- [x] Category enum Technical/Billing/General.
- [x] Priority enum Low/Medium/High.
- [x] Status enum Open/In Progress/Resolved/Closed.
- [x] `user_id` comes from session; SQLAlchemy objects serialize through Pydantic `from_attributes=True`.
- [x] Password never returned.

## Authentication and authorization
- [x] Registration checks duplicate email, hashes password, assigns role user.
- [x] Public registration cannot assign admin role.
- [x] Administrator seeded only through environment-controlled setup.
- [x] Login verifies credentials and account status.
- [x] Session stores user ID and role.
- [x] Logout clears session.
- [x] HTTP 401 unauthenticated and HTTP 403 lacking permission.
- [x] Cross-user access consistently returns 403.

## Ticket REST API
- [x] POST /tickets
- [x] GET /tickets
- [x] GET /tickets/{ticket_id}
- [x] PUT /tickets/{ticket_id}
- [x] PATCH /tickets/{ticket_id}
- [x] DELETE /tickets/{ticket_id}
- [x] Invalid IDs return 404; ownership is session-derived.

## Dashboards
- [x] User dashboard contains name, ID, totals and recent tickets.
- [x] Admin dashboard contains all six totals.
- [x] Admin users omit passwords.
- [x] Admin ticket page includes associated owner information; ticket response includes user_id.
- [x] Admin status/priority PATCH.

## Logging
- [x] INFO/WARNING/ERROR logging to `logs/application.log`.
- [x] Registration, login, logout, CRUD, not-found, validation, database and unexpected exception events recorded.
- [x] Admin activity recorded.
- [x] Timestamps and levels included.
- [x] Sensitive values excluded.

## Caching
- [x] GET /tickets cached per authenticated user.
- [x] Separate user cache keys.
- [x] Valid cache entries avoid database retrieval.
- [x] Cache invalidated on create, update and delete.
- [x] Five-minute timestamp expiry.

## Automated testing
- [x] Normal registration, login, CRUD, authorization and logout tests.
- [x] MagicMock GET success test.
- [x] MagicMock GET not-found test.
- [x] MagicMock POST success test.
- [x] MagicMock exception test.
- [x] Tests use isolated SQLite database.

## Mandatory positive scenarios
- [x] P01 Register a normal user.
- [x] P02 Login valid credentials.
- [x] P03 Access user dashboard.
- [x] P04 Create support ticket.
- [x] P05 Retrieve personal tickets.
- [x] P06 Retrieve individual ticket.
- [x] P07 PUT update.
- [x] P08 PATCH update.
- [x] P09 Delete own ticket.
- [x] P10 Logout.
- [x] P11 Administrator login.
- [x] P12 Admin dashboard.
- [x] P13 Admin all users.
- [x] P14 Admin all tickets.
- [x] P15 Admin status update.
- [x] P16 Admin priority update.
- [x] P17 Admin delete ticket.

## Mandatory negative scenarios
- [x] N01 Invalid email: 422.
- [x] N02 Duplicate email: 409.
- [x] N03 Missing fields: 422.
- [x] N04 Incorrect password: 401.
- [x] N05 Unknown email: 401.
- [x] N06 Protected endpoint without login: 401.
- [x] N07 Normal user admin dashboard: 403.
- [x] N08 Cross-user ticket: 403.
- [x] N09 Missing title: 422.
- [x] N10 Empty description: 422.
- [x] N11 Invalid priority: 422.
- [x] N12 Missing ticket: 404.
- [x] N13 Update missing ticket: 404.
- [x] N14 Delete missing ticket: 404.
- [x] N15 Invalid category: 422.
- [x] N16 Protected endpoint after logout: 401.
- [x] N17 Normal user admin ticket update: 403.
- [x] N18 Public admin role assignment rejected/defaulted to user.

## Exception scenarios
- [x] E01 Ticket creation database failure: controlled test handling and ERROR log.
- [x] E02 Ticket retrieval database failure: handling and log.
- [x] E03 Ticket update unexpected exception: handled and logged.
- [x] E04 Ticket deletion unexpected exception: handled and logged.
- [x] E05 Mocked dependency exception: test and safe 500.
- [x] E06 Database session/dependency failure: handled without internal detail.

## Swagger and submission evidence
- [x] Submission folders included under `Submission/`.
- [x] Separate screenshot evidence generated for every executed applicable scenario.
- [x] Screenshot filenames and scenario traceability sheet structure provided.
- [x] Session/cookie behavior implemented and testable in Swagger.
- [x] Actual browser screenshots show request, response and HTTP status.

## Pytest evidence
- [x] Test source submitted.
- [x] Pytest execution output submitted.
- [x] MagicMock dependency replacement demonstrated.
- [x] Assertions check outcomes.

## Log verification
- [x] Actual application log file included.
- [x] Successful and failed events, authorization, validation, not-found, database and unexpected exceptions.
- [x] Timestamps and levels present.
- [x] Passwords, hashes and session secrets excluded.

## README
- [x] Project description/objectives.
- [x] Technologies and structure.
- [x] Database relationship.
- [x] Installation and virtual environment.
- [x] Dependencies.
- [x] Environment variables.
- [x] Execution command.
- [x] Swagger URL.
- [x] Administrator setup.
- [x] Normal registration.
- [x] Pytest command.
- [x] Implemented features.

## Final deliverables
- [x] Complete source code.
- [x] SQLAlchemy models.
- [x] Pydantic schemas.
- [x] Database/session configuration.
- [x] Authentication/authorization.
- [x] Logging and caching.
- [x] Pytest and MagicMock tests.
- [x] Scenario screenshot folder contains positive, negative and exception evidence.
- [x] Controlled exception evidence through tests/logging.
- [x] Complete log file.
- [x] Scenario verification sheet.
- [x] README and requirements.txt.
- [x] Local Git repository initialized and final commit ID recorded: `c52e66f7c879cc38d32cef99c5dbef894f27d424`. A remote Git URL is not available until a repository is configured.

## Evaluation rubric
- [x] 1. Project setup/database/SQLAlchemy models – 8 marks.
- [x] 2. Pydantic models – 12 marks.
- [x] 3. Registration/password hashing – 8 marks.
- [x] 4. Session management – 7 marks.
- [x] 5. Authorization – 10 marks.
- [x] 6. Ticket CRUD/ownership – 12 marks.
- [x] 7. Dashboards/pages – 7 marks.
- [x] 8. Logging – 10 marks.
- [x] 9. Caching – 6 marks.
- [x] 10. Pytest/MagicMock – 12 marks.
- [x] 11. Swagger testing, README and submission quality – 8 marks.
- [x] Rubric totals 100 marks.

## 21.2 Evidence and deduction conditions
- [x] Screenshots show actual HTTP execution and responses.
- [x] Mandatory scenario implementation has corresponding tests or trace entries.
- [x] Application logs are available.
- [x] Log entries correspond to real application/test execution.
- [x] Controlled exception tests avoid corrupting the real database.
- [x] MagicMock performs actual dependency replacement.
