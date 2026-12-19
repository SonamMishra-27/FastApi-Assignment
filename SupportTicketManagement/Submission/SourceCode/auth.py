"""Password hashing, session helpers and role-based authorization dependencies."""
import logging

from fastapi import Depends, Request
from passlib.context import CryptContext
from sqlalchemy.orm import Session

import crud
from database import get_db
from exceptions import (FORBIDDEN_DETAIL, UNAUTHENTICATED_DETAIL, AppHTTPException, db_guard)
from models import User

logger = logging.getLogger("support_ticket_app.auth")

# bcrypt password hashing via passlib
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
_DUMMY_HASH = pwd_context.hash("dummy-password-for-timing")

SESSION_USER_ID = "user_id"
SESSION_ROLE = "role"


def hash_password(plain_password: str) -> str:
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def burn_password_check(plain_password: str) -> None:
    """Spend the same time as a real check so unknown emails are not detectable by timing."""
    pwd_context.verify(plain_password, _DUMMY_HASH)


def start_session(request: Request, user: User) -> None:
    request.session.clear()  # never reuse a previous session
    request.session[SESSION_USER_ID] = user.id
    request.session[SESSION_ROLE] = user.role


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    """Authentication: validates the session cookie and loads the user (HTTP 401 otherwise)."""
    user_id = request.session.get(SESSION_USER_ID)
    if not user_id:
        raise AppHTTPException(
            401, UNAUTHENTICATED_DETAIL,
            log_message=f"Unauthorized access attempt: {request.method} {request.url.path} without a valid session",
        )
    with db_guard("validating session"):
        user = crud.get_user_by_id(db, user_id)
    if user is None or not user.is_active:
        request.session.clear()
        raise AppHTTPException(
            401, UNAUTHENTICATED_DETAIL,
            log_message=(f"Unauthorized access attempt: {request.method} {request.url.path} "
                         f"- session refers to a missing/inactive account (user_id={user_id})"),
        )
    return user


def require_admin(request: Request, user: User = Depends(get_current_user)) -> User:
    """Authorization: administrators only (HTTP 403 otherwise)."""
    if user.role != "admin":
        raise AppHTTPException(
            403, FORBIDDEN_DETAIL,
            log_message=(f"Forbidden access: user_id={user.id} role={user.role} attempted "
                         f"administrator operation ({request.method} {request.url.path})"),
        )
    return user


def require_user(request: Request, user: User = Depends(get_current_user)) -> User:
    """Authorization: normal users only (HTTP 403 otherwise)."""
    if user.role != "user":
        raise AppHTTPException(
            403, FORBIDDEN_DETAIL,
            log_message=(f"Forbidden access: user_id={user.id} role={user.role} attempted "
                         f"a normal-user-only operation ({request.method} {request.url.path})"),
        )
    return user
