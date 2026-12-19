import os
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from starlette.middleware.sessions import SessionMiddleware

from auth import hash_password, verify_password
from cache import get_user_tickets, invalidate_user, set_user_tickets
from database import Base, engine, get_db
from logging_config import logger
from models import SupportTicket, User
from schemas import (
    AdminDashboardResponse, AdminTicketPatch, AdminTicketResponse,
    LoginRequest, RegisterRequest, TicketCreate, TicketPatch, TicketPut,
    TicketResponse, UserDashboardResponse, UserResponse,
)

SESSION_SECRET = os.getenv("SESSION_SECRET")
if not SESSION_SECRET:
    raise RuntimeError("SESSION_SECRET environment variable is required")

app = FastAPI(title="Online Support Ticket Management System")
app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET, same_site="lax")
Base.metadata.create_all(bind=engine)

class TicketService:
    def get_ticket(self, db: Session, ticket_id: int):
        return db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()

    def create_ticket(self, db: Session, user_id: int, data: TicketCreate):
        ticket = SupportTicket(
            title=data.title,
            description=data.description,
            category=data.category.value,
            priority=data.priority.value,
            status="Open",
            user_id=user_id,
        )
        db.add(ticket)
        db.commit()
        db.refresh(ticket)
        return ticket

def get_ticket_service():
    return TicketService()

def seed_admin():
    db = next(get_db())
    try:
        email = os.getenv("ADMIN_EMAIL")
        password = os.getenv("ADMIN_PASSWORD")
        if email and password:
            existing = db.query(User).filter(User.email == email).first()
            if not existing:
                db.add(User(name="Administrator", email=email, password=hash_password(password),
                            role="admin", is_active=True))
                db.commit()
                logger.info("Administrator account seeded")
    finally:
        db.close()

seed_admin()

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    safe_errors = [
        {"loc": error["loc"], "msg": error["msg"], "type": error["type"]}
        for error in exc.errors()
    ]
    logger.warning("Request validation failure: %s", safe_errors)
    return JSONResponse(status_code=422, content={"detail": exc.errors()})

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if exc.status_code == 401:
        logger.warning("Unauthorized access attempt: %s", request.url.path)
    elif exc.status_code == 403:
        logger.warning("Forbidden access attempt: %s", request.url.path)
    elif exc.status_code == 404:
        logger.warning("Ticket not found: %s", request.url.path)
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

@app.exception_handler(Exception)
async def unexpected_exception_handler(request: Request, exc: Exception):
    logger.error("Unexpected application exception", exc_info=exc)
    return JSONResponse(status_code=500, content={"detail": "An unexpected error occurred"})

def current_session(request: Request):
    user_id = request.session.get("user_id")
    role = request.session.get("role")
    if not user_id or not role:
        raise HTTPException(status_code=401, detail="Authentication required")
    return user_id, role

def require_admin(request: Request):
    user_id, role = current_session(request)
    if role != "admin":
        raise HTTPException(status_code=403, detail="You do not have permission to access this resource")
    return user_id

def get_ticket_or_404(db: Session, ticket_id: int):
    ticket = db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()
    if not ticket:
        logger.warning("Ticket not found: id=%s", ticket_id)
        raise HTTPException(status_code=404, detail="Ticket not found")
    return ticket

def ensure_ticket_access(ticket: SupportTicket, user_id: int, role: str):
    if role != "admin" and ticket.user_id != user_id:
        raise HTTPException(status_code=403, detail="You do not have permission to access this resource")

@app.post("/register", status_code=201)
def register(data: RegisterRequest, db: Session = Depends(get_db)):
    try:
        existing = db.query(User).filter(User.email == data.email).first()
        if existing:
            raise HTTPException(status_code=409, detail="Email already registered")
        user = User(name=data.name, email=str(data.email), password=hash_password(data.password),
                    role="user", is_active=True)
        db.add(user)
        db.commit()
        db.refresh(user)
        logger.info("New user registered: id=%s", user.id)
        return {"detail": "User registered successfully", "user": UserResponse.model_validate(user)}
    except HTTPException:
        raise
    except Exception:
        db.rollback()
        logger.error("Database operation failed during registration", exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")

@app.post("/login")
def login(data: LoginRequest, request: Request, db: Session = Depends(get_db)):
    try:
        user = db.query(User).filter(User.email == str(data.email)).first()
        if not user or not verify_password(data.password, user.password) or not user.is_active:
            logger.warning("Invalid login credentials")
            raise HTTPException(status_code=401, detail="Invalid email or password")
        request.session.clear()
        request.session["user_id"] = user.id
        request.session["role"] = user.role
        logger.info("User logged in successfully: id=%s", user.id)
        return {"detail": "Login successful", "user": UserResponse.model_validate(user)}
    except HTTPException:
        raise
    except Exception:
        logger.error("Unexpected login exception", exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")

@app.post("/logout")
def logout(request: Request):
    current_session(request)
    request.session.clear()
    logger.info("User logged out")
    return {"detail": "Logout successful"}

@app.get("/dashboard", response_model=UserDashboardResponse)
def user_dashboard(request: Request, db: Session = Depends(get_db)):
    user_id, role = current_session(request)
    if role != "user":
        raise HTTPException(status_code=403, detail="You do not have permission to access this resource")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required")
    tickets = db.query(SupportTicket).filter(SupportTicket.user_id == user_id).all()
    logger.info("Tickets retrieved for user dashboard: id=%s", user_id)
    return {
        "user_id": user.id,
        "user_name": user.name,
        "total_tickets": len(tickets),
        "open_tickets": sum(t.status == "Open" for t in tickets),
        "in_progress_tickets": sum(t.status == "In Progress" for t in tickets),
        "resolved_tickets": sum(t.status == "Resolved" for t in tickets),
        "recent_tickets": [TicketResponse.model_validate(t) for t in sorted(tickets, key=lambda x: x.created_at, reverse=True)[:5]],
    }

@app.post("/tickets", response_model=TicketResponse, status_code=201)
def create_ticket(data: TicketCreate, request: Request, db: Session = Depends(get_db),
                  service: TicketService = Depends(get_ticket_service)):
    user_id, role = current_session(request)
    if role != "user":
        raise HTTPException(status_code=403, detail="You do not have permission to access this resource")
    try:
        ticket = service.create_ticket(db, user_id, data)
        invalidate_user(user_id)
        logger.info("Ticket created successfully: id=%s", ticket.id)
        return ticket
    except Exception:
        db.rollback()
        logger.error("Database exception during ticket creation", exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")

@app.get("/tickets", response_model=list[TicketResponse])
def list_tickets(request: Request, db: Session = Depends(get_db)):
    user_id, role = current_session(request)
    if role not in ("user", "admin"):
        raise HTTPException(status_code=403, detail="You do not have permission")
    cached = get_user_tickets(user_id)
    if cached is not None:
        logger.info("Tickets retrieved from cache: id=%s", user_id)
        return cached
    try:
        query = db.query(SupportTicket)
        tickets = query.all() if role == "admin" else query.filter(SupportTicket.user_id == user_id).all()
        set_user_tickets(user_id, [TicketResponse.model_validate(t).model_dump() for t in tickets])
        logger.info("Tickets retrieved: id=%s", user_id)
        return tickets
    except Exception:
        logger.error("Database exception during ticket retrieval", exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")

@app.get("/tickets/{ticket_id}", response_model=TicketResponse)
def get_ticket(ticket_id: int, request: Request, db: Session = Depends(get_db),
               service: TicketService = Depends(get_ticket_service)):
    user_id, role = current_session(request)
    try:
        ticket = service.get_ticket(db, ticket_id)
        if not ticket:
            logger.warning("Ticket not found: id=%s", ticket_id)
            raise HTTPException(status_code=404, detail="Ticket not found")
        ensure_ticket_access(ticket, user_id, role)
        logger.info("Ticket retrieved: id=%s", ticket_id)
        return ticket
    except HTTPException:
        raise
    except Exception:
        logger.error("Database exception during ticket retrieval", exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")

@app.put("/tickets/{ticket_id}", response_model=TicketResponse)
def put_ticket(ticket_id: int, data: TicketPut, request: Request, db: Session = Depends(get_db)):
    user_id, role = current_session(request)
    ticket = get_ticket_or_404(db, ticket_id)
    ensure_ticket_access(ticket, user_id, role)
    try:
        ticket.title = data.title
        ticket.description = data.description
        ticket.category = data.category.value
        ticket.priority = data.priority.value
        db.commit()
        db.refresh(ticket)
        invalidate_user(user_id)
        if role == "admin":
            invalidate_user(ticket.user_id)
        logger.info("Ticket updated successfully: id=%s", ticket_id)
        return ticket
    except Exception:
        db.rollback()
        logger.error("Unexpected exception during ticket update", exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")

@app.patch("/tickets/{ticket_id}", response_model=TicketResponse)
def patch_ticket(ticket_id: int, data: TicketPatch, request: Request, db: Session = Depends(get_db)):
    user_id, role = current_session(request)
    ticket = get_ticket_or_404(db, ticket_id)
    ensure_ticket_access(ticket, user_id, role)
    try:
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(ticket, field, value.value if hasattr(value, "value") else value)
        db.commit()
        db.refresh(ticket)
        invalidate_user(user_id)
        if role == "admin":
            invalidate_user(ticket.user_id)
        logger.info("Ticket updated successfully: id=%s", ticket_id)
        return ticket
    except Exception:
        db.rollback()
        logger.error("Unexpected exception during ticket update", exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")

@app.delete("/tickets/{ticket_id}")
def delete_ticket(ticket_id: int, request: Request, db: Session = Depends(get_db)):
    user_id, role = current_session(request)
    ticket = get_ticket_or_404(db, ticket_id)
    ensure_ticket_access(ticket, user_id, role)
    try:
        owner_id = ticket.user_id
        db.delete(ticket)
        db.commit()
        invalidate_user(owner_id)
        invalidate_user(user_id)
        logger.info("Ticket deleted: id=%s", ticket_id)
        return {"detail": "Ticket deleted"}
    except Exception:
        db.rollback()
        logger.error("Unexpected exception during ticket deletion", exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")

@app.get("/admin/dashboard", response_model=AdminDashboardResponse)
def admin_dashboard(request: Request, db: Session = Depends(get_db)):
    require_admin(request)
    tickets = db.query(SupportTicket).all()
    return {
        "total_users": db.query(User).count(),
        "total_tickets": len(tickets),
        "open_tickets": sum(t.status == "Open" for t in tickets),
        "in_progress_tickets": sum(t.status == "In Progress" for t in tickets),
        "resolved_tickets": sum(t.status == "Resolved" for t in tickets),
        "closed_tickets": sum(t.status == "Closed" for t in tickets),
    }

@app.get("/admin/users", response_model=list[UserResponse])
def admin_users(request: Request, db: Session = Depends(get_db)):
    require_admin(request)
    users = db.query(User).all()
    logger.info("Administrator retrieved all users")
    return users

@app.get("/admin/tickets", response_model=list[AdminTicketResponse])
def admin_tickets(request: Request, db: Session = Depends(get_db)):
    require_admin(request)
    tickets = db.query(SupportTicket).all()
    logger.info("Administrator retrieved all tickets")
    return [
        {
            **TicketResponse.model_validate(ticket).model_dump(),
            "associated_user": UserResponse.model_validate(ticket.user),
        }
        for ticket in tickets
    ]

@app.patch("/admin/tickets/{ticket_id}", response_model=TicketResponse)
def admin_patch_ticket(ticket_id: int, data: AdminTicketPatch, request: Request, db: Session = Depends(get_db)):
    require_admin(request)
    ticket = get_ticket_or_404(db, ticket_id)
    try:
        for field, value in data.model_dump(exclude_unset=True).items():
            setattr(ticket, field, value.value)
        db.commit()
        db.refresh(ticket)
        invalidate_user(ticket.user_id)
        logger.info("Administrator updated ticket status/priority: id=%s", ticket_id)
        return ticket
    except Exception:
        db.rollback()
        logger.error("Database exception during administrator ticket update", exc_info=True)
        raise HTTPException(status_code=500, detail="An unexpected error occurred")
