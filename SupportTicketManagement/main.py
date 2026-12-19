"""Online Support Ticket Management System - FastAPI application."""
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import List

from fastapi import Depends, FastAPI, Path as PathParam, Request
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

import auth
import crud
import models
import schemas
from cache import ticket_cache, ticket_list_key
from crud import TicketRepository, get_ticket_repository
from database import Base, engine, get_db
from exceptions import (FORBIDDEN_DETAIL, AppHTTPException, db_guard,
                        register_exception_handlers)
from logging_config import setup_logging
from models import SupportTicket, User

setup_logging()
logger = logging.getLogger("support_ticket_app.api")

BASE_DIR = Path(__file__).resolve().parent

# The session secret MUST come from the environment - never hardcoded, never logged.
SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY")
if not SESSION_SECRET_KEY:
    raise RuntimeError("SESSION_SECRET_KEY environment variable is not set (see README).")

TAGS = [
    {"name": "Authentication", "description": "Register, log in and log out (session cookie based)."},
    {"name": "User Dashboard", "description": "Dashboard for authenticated normal users."},
    {"name": "Tickets", "description": "Support ticket CRUD. Users see only their own tickets."},
    {"name": "Administrator", "description": "Administrator-only dashboard, users, tickets and updates."},
]

R401 = {401: {"description": "Authentication required"}}
R403 = {403: {"description": "You do not have permission to access this resource"}}
R404 = {404: {"description": "Ticket not found"}}
R422 = {422: {"description": "Validation error"}}
R500 = {500: {"description": "Database failure / unexpected error (safe message only)"}}


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)  # creates the two tables if missing
    logger.info("Application started")
    yield
    logger.info("Application stopped")


app = FastAPI(
    title="Online Support Ticket Management System",
    description=("REST API for raising and managing support tickets. Authentication is "
                 "session based: call **POST /login** first - Swagger UI then sends the "
                 "session cookie automatically with every request."),
    version="1.0.0",
    openapi_tags=TAGS,
    docs_url=None,   # custom /docs below (Swagger assets are served locally, no CDN)
    redoc_url=None,
    lifespan=lifespan,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SESSION_SECRET_KEY,
    session_cookie="session",
    max_age=60 * 60,        # 1 hour
    same_site="lax",
    https_only=False,       # set True behind HTTPS in production
)
register_exception_handlers(app)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.get("/docs", include_in_schema=False)
def swagger_ui():
    return get_swagger_ui_html(
        openapi_url="/openapi.json",
        title=f"{app.title} - Swagger UI",
        swagger_js_url="/static/swagger/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger/swagger-ui.css",
        swagger_favicon_url="/static/swagger/favicon-32x32.png",
        swagger_ui_parameters={"displayRequestDuration": True, "tryItOutEnabled": False,
                               "docExpansion": "list"},
    )


# =========================================================================== helpers
TicketId = PathParam(..., ge=1, le=2_147_483_647, description="Ticket ID")


def _ticket_dict(ticket: SupportTicket) -> dict:
    return schemas.TicketResponse.model_validate(ticket).model_dump(mode="json")


def _invalidate_user_cache(user_id: int) -> None:
    if ticket_cache.delete(ticket_list_key(user_id)):
        logger.info("Cache invalidated: key=%s", ticket_list_key(user_id))


def _get_accessible_ticket(ticket_id: int, user: User, repo: TicketRepository,
                           request: Request) -> SupportTicket:
    """Ownership check: 404 if missing; 403 if it belongs to someone else (admins may access all)."""
    with db_guard("retrieving ticket"):
        ticket = repo.get_ticket(ticket_id)
    if ticket is None:
        raise AppHTTPException(
            404, "Ticket not found",
            log_message=(f"Ticket not found: ticket_id={ticket_id} requested by user_id={user.id} "
                         f"({request.method} {request.url.path})"))
    if user.role != "admin" and ticket.user_id != user.id:
        raise AppHTTPException(
            403, FORBIDDEN_DETAIL,
            log_message=(f"Forbidden access: user_id={user.id} attempted to access ticket_id={ticket_id} "
                         f"owned by user_id={ticket.user_id} ({request.method} {request.url.path})"))
    return ticket


def _log_ticket_change(user: User, ticket: SupportTicket, verb: str, detail: str = "") -> None:
    if user.role == "admin":
        logger.info("Admin activity: administrator user_id=%s %s ticket_id=%s (owner user_id=%s)%s",
                    user.id, verb, ticket.id, ticket.user_id, detail)
    else:
        logger.info("Ticket %s successfully: ticket_id=%s by user_id=%s%s",
                    verb, ticket.id, user.id, detail)


# ============================================================== authentication routes
@app.post("/register", response_model=schemas.RegisterResponse, status_code=201,
          tags=["Authentication"], operation_id="register_user",
          responses={**R422, 409: {"description": "Email already registered"}, **R500},
          summary="Register a new normal user")
def register(payload: schemas.UserRegister, db: Session = Depends(get_db)):
    with db_guard("checking existing email"):
        existing = crud.get_user_by_email(db, payload.email)
    if existing:
        raise AppHTTPException(
            409, "Email already registered",
            log_message=f"Registration failed: email already registered (email={payload.email})")
    try:
        with db_guard("registering user"):
            user = crud.create_user(db, payload.name, payload.email,
                                    auth.hash_password(payload.password), role="user")
    except AppHTTPException:
        raise
    logger.info("User registered successfully: user_id=%s email=%s role=%s",
                user.id, user.email, user.role)
    return {"message": "User registered successfully", "user": user}


@app.post("/login", response_model=schemas.LoginResponse, tags=["Authentication"],
          operation_id="login_user", summary="Log in and create a session",
          responses={401: {"description": "Invalid email or password"},
                     403: {"description": "Account is inactive"}, **R422, **R500})
def login(payload: schemas.LoginRequest, request: Request, db: Session = Depends(get_db)):
    with db_guard("authenticating user"):
        user = crud.get_user_by_email(db, payload.email)
    if user is None:
        auth.burn_password_check(payload.password)
        raise AppHTTPException(
            401, "Invalid email or password",
            log_message=f"Invalid login credentials: no account for email={payload.email}")
    if not auth.verify_password(payload.password, user.password):
        raise AppHTTPException(
            401, "Invalid email or password",
            log_message=f"Invalid login credentials: wrong password for email={payload.email}")
    if not user.is_active:
        raise AppHTTPException(
            403, "Account is inactive",
            log_message=f"Login blocked: account is inactive (user_id={user.id})")
    auth.start_session(request, user)
    logger.info("User logged in successfully: user_id=%s role=%s", user.id, user.role)
    return {"message": "Login successful", "user": user}


@app.post("/logout", response_model=schemas.MessageResponse, tags=["Authentication"],
          operation_id="logout_user", summary="Log out and clear the session",
          responses={**R401})
def logout(request: Request, current_user: User = Depends(auth.get_current_user)):
    request.session.clear()
    logger.info("User logged out: user_id=%s", current_user.id)
    return {"message": "Logged out successfully"}


# ================================================================ user dashboard
@app.get("/dashboard", response_model=schemas.DashboardResponse, tags=["User Dashboard"],
         operation_id="user_dashboard", summary="User dashboard (normal users only)",
         responses={**R401, **R403, **R500})
def user_dashboard(current_user: User = Depends(auth.require_user),
                   repo: TicketRepository = Depends(get_ticket_repository)):
    with db_guard("loading user dashboard"):
        counts = repo.get_status_counts(current_user.id)
        recent = repo.get_recent_tickets(current_user.id, limit=5)
    logger.info("User dashboard viewed: user_id=%s total_tickets=%s", current_user.id, counts["total"])
    return {
        "welcome_message": f"Welcome, {current_user.name} (User ID: {current_user.id})",
        "user_id": current_user.id,
        "user_name": current_user.name,
        "total_tickets": counts["total"],
        "open_tickets": counts["Open"],
        "in_progress_tickets": counts["In Progress"],
        "resolved_tickets": counts["Resolved"],
        "closed_tickets": counts["Closed"],
        "recent_tickets": recent,
    }


# ===================================================================== tickets CRUD
@app.post("/tickets", response_model=schemas.TicketResponse, status_code=201,
          tags=["Tickets"], operation_id="create_ticket", summary="Create a ticket",
          responses={**R401, **R403, **R422, **R500})
def create_ticket(payload: schemas.TicketCreate,
                  current_user: User = Depends(auth.require_user),
                  repo: TicketRepository = Depends(get_ticket_repository)):
    # user_id comes from the session, never from the request body
    with db_guard("creating ticket"):
        ticket = repo.create_ticket(current_user.id, payload.model_dump(mode="json"))
    _invalidate_user_cache(current_user.id)
    logger.info("Ticket created successfully: ticket_id=%s user_id=%s category=%s priority=%s",
                ticket.id, current_user.id, ticket.category, ticket.priority)
    return ticket


@app.get("/tickets", response_model=List[schemas.TicketResponse], tags=["Tickets"],
         operation_id="list_my_tickets", summary="List the logged-in user's tickets (cached)",
         responses={**R401, **R500})
def list_tickets(current_user: User = Depends(auth.get_current_user),
                 repo: TicketRepository = Depends(get_ticket_repository)):
    key = ticket_list_key(current_user.id)
    cached = ticket_cache.get(key)
    if cached is not None:
        logger.info("Tickets retrieved: user_id=%s count=%s source=cache", current_user.id, len(cached))
        return cached
    with db_guard("retrieving tickets"):
        tickets = repo.get_tickets_by_user(current_user.id)
    data = [_ticket_dict(t) for t in tickets]
    ticket_cache.set(key, data)
    logger.info("Tickets retrieved: user_id=%s count=%s source=database (cached for %ss)",
                current_user.id, len(data), ticket_cache.ttl_seconds)
    return data


@app.get("/tickets/{ticket_id}", response_model=schemas.TicketResponse, tags=["Tickets"],
         operation_id="get_ticket", summary="Get one ticket",
         responses={**R401, **R403, **R404, **R422, **R500})
def get_ticket(request: Request, ticket_id: int = TicketId,
               current_user: User = Depends(auth.get_current_user),
               repo: TicketRepository = Depends(get_ticket_repository)):
    ticket = _get_accessible_ticket(ticket_id, current_user, repo, request)
    logger.info("Ticket retrieved: ticket_id=%s user_id=%s", ticket.id, current_user.id)
    return ticket


@app.put("/tickets/{ticket_id}", response_model=schemas.TicketResponse, tags=["Tickets"],
         operation_id="update_ticket_put", summary="Update an entire ticket (PUT)",
         responses={**R401, **R403, **R404, **R422, **R500})
def update_ticket(payload: schemas.TicketUpdate, request: Request, ticket_id: int = TicketId,
                  current_user: User = Depends(auth.get_current_user),
                  repo: TicketRepository = Depends(get_ticket_repository)):
    ticket = _get_accessible_ticket(ticket_id, current_user, repo, request)
    with db_guard("updating ticket"):
        ticket = repo.update_ticket(ticket, payload.model_dump(mode="json"))
    _invalidate_user_cache(ticket.user_id)  # the ticket OWNER's cache
    _log_ticket_change(current_user, ticket, "updated", " method=PUT")
    return ticket


@app.patch("/tickets/{ticket_id}", response_model=schemas.TicketResponse, tags=["Tickets"],
           operation_id="update_ticket_patch", summary="Partially update a ticket (PATCH)",
           responses={**R401, **R403, **R404, **R422, **R500})
def patch_ticket(payload: schemas.TicketPatch, request: Request, ticket_id: int = TicketId,
                 current_user: User = Depends(auth.get_current_user),
                 repo: TicketRepository = Depends(get_ticket_repository)):
    ticket = _get_accessible_ticket(ticket_id, current_user, repo, request)
    changes = payload.model_dump(mode="json", exclude_unset=True)  # only the sent fields
    with db_guard("patching ticket"):
        ticket = repo.update_ticket(ticket, changes)
    _invalidate_user_cache(ticket.user_id)
    _log_ticket_change(current_user, ticket, "updated", f" method=PATCH fields={sorted(changes)}")
    return ticket


@app.delete("/tickets/{ticket_id}", response_model=schemas.DeleteResponse, tags=["Tickets"],
            operation_id="delete_ticket", summary="Delete a ticket",
            responses={**R401, **R403, **R404, **R422, **R500})
def delete_ticket(request: Request, ticket_id: int = TicketId,
                  current_user: User = Depends(auth.get_current_user),
                  repo: TicketRepository = Depends(get_ticket_repository)):
    ticket = _get_accessible_ticket(ticket_id, current_user, repo, request)
    owner_id = ticket.user_id
    with db_guard("deleting ticket"):
        repo.delete_ticket(ticket)
    _invalidate_user_cache(owner_id)
    if current_user.role == "admin":
        logger.info("Admin activity: administrator user_id=%s deleted ticket_id=%s (owner user_id=%s)",
                    current_user.id, ticket_id, owner_id)
    logger.info("Ticket deleted: ticket_id=%s by user_id=%s", ticket_id, current_user.id)
    return {"message": "Ticket deleted successfully", "ticket_id": ticket_id}


# ============================================================== administrator pages
@app.get("/admin/dashboard", response_model=schemas.AdminDashboardResponse,
         tags=["Administrator"], operation_id="admin_dashboard",
         summary="Administrator dashboard / ticket statistics",
         responses={**R401, **R403, **R500})
def admin_dashboard(admin: User = Depends(auth.require_admin),
                    db: Session = Depends(get_db),
                    repo: TicketRepository = Depends(get_ticket_repository)):
    with db_guard("loading admin dashboard"):
        counts = repo.get_status_counts(None)
        total_users = crud.count_users(db)
    logger.info("Admin dashboard viewed: administrator user_id=%s", admin.id)
    return {"total_users": total_users, "total_tickets": counts["total"],
            "open_tickets": counts["Open"], "in_progress_tickets": counts["In Progress"],
            "resolved_tickets": counts["Resolved"], "closed_tickets": counts["Closed"]}


@app.get("/admin/users", response_model=List[schemas.UserResponse], tags=["Administrator"],
         operation_id="admin_list_users", summary="List all registered users",
         responses={**R401, **R403, **R500})
def admin_users(admin: User = Depends(auth.require_admin), db: Session = Depends(get_db)):
    with db_guard("retrieving all users"):
        users = crud.get_all_users(db)
    logger.info("Admin retrieved all users: administrator user_id=%s count=%s", admin.id, len(users))
    return users


@app.get("/admin/tickets", response_model=List[schemas.AdminTicketResponse],
         tags=["Administrator"], operation_id="admin_list_tickets",
         summary="List all tickets with user information",
         responses={**R401, **R403, **R500})
def admin_tickets(admin: User = Depends(auth.require_admin),
                  repo: TicketRepository = Depends(get_ticket_repository)):
    with db_guard("retrieving all tickets"):
        tickets = repo.get_all_tickets()
    logger.info("Admin retrieved all tickets: administrator user_id=%s count=%s", admin.id, len(tickets))
    return tickets


@app.patch("/admin/tickets/{ticket_id}", response_model=schemas.TicketResponse,
           tags=["Administrator"], operation_id="admin_update_ticket",
           summary="Update ticket status and/or priority",
           responses={**R401, **R403, **R404, **R422, **R500})
def admin_update_ticket(payload: schemas.AdminTicketPatch, request: Request,
                        ticket_id: int = TicketId,
                        admin: User = Depends(auth.require_admin),
                        repo: TicketRepository = Depends(get_ticket_repository)):
    ticket = _get_accessible_ticket(ticket_id, admin, repo, request)
    changes = payload.model_dump(mode="json", exclude_unset=True)
    before = {field: getattr(ticket, field) for field in changes}
    with db_guard("updating ticket as administrator"):
        ticket = repo.update_ticket(ticket, changes)
    _invalidate_user_cache(ticket.user_id)
    summary = ", ".join(f"{f} '{before[f]}' -> '{changes[f]}'" for f in changes)
    logger.info("Admin activity: administrator user_id=%s updated ticket_id=%s (owner user_id=%s): %s",
                admin.id, ticket.id, ticket.user_id, summary)
    return ticket
