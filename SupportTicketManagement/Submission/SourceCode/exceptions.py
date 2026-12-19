"""Central exception handling + logging. No stack traces or internals reach clients."""
import logging
from contextlib import contextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("support_ticket_app.errors")

DB_ERROR_DETAIL = "Database operation failed"
UNEXPECTED_ERROR_DETAIL = "An unexpected error occurred"
FORBIDDEN_DETAIL = "You do not have permission to access this resource"
UNAUTHENTICATED_DETAIL = "Authentication required"


class AppHTTPException(StarletteHTTPException):
    """HTTPException that carries the log message to write (and whether it was logged)."""

    def __init__(self, status_code: int, detail: str, log_message: str | None = None,
                 logged: bool = False, headers: dict | None = None):
        super().__init__(status_code=status_code, detail=detail, headers=headers)
        self.log_message = log_message
        self.logged = logged


@contextmanager
def db_guard(action: str):
    """Turn SQLAlchemy failures into a logged ERROR plus a safe HTTP 500."""
    try:
        yield
    except SQLAlchemyError as exc:
        # Only the exception CLASS is logged: SQLAlchemy messages can embed SQL parameters.
        logger.error("Database operation failed while %s (%s)", action, type(exc).__name__)
        raise AppHTTPException(500, DB_ERROR_DETAIL, logged=True) from exc


def _safe_validation_errors(exc: RequestValidationError) -> list[dict]:
    """Strip the submitted input values (could contain passwords) from error details."""
    return [
        {"loc": list(err["loc"]), "msg": err["msg"], "type": err["type"]}
        for err in exc.errors()
    ]


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: StarletteHTTPException):
        if not getattr(exc, "logged", False):
            message = getattr(exc, "log_message", None) or (
                f"HTTP {exc.status_code} - {exc.detail}: {request.method} {request.url.path}"
            )
            level = logging.ERROR if exc.status_code >= 500 else logging.WARNING
            logger.log(level, "%s [status=%s]", message, exc.status_code)
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail},
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        errors = _safe_validation_errors(exc)
        summary = "; ".join(f"{'.'.join(str(p) for p in e['loc'])}: {e['msg']}" for e in errors)
        logger.warning("Invalid request data: %s %s - %s [status=422]",
                       request.method, request.url.path, summary)
        return JSONResponse(status_code=422, content={"detail": errors})

    @app.exception_handler(SQLAlchemyError)
    async def database_exception_handler(request: Request, exc: SQLAlchemyError):
        logger.error("Database operation failed: %s %s (%s) [status=500]",
                     request.method, request.url.path, type(exc).__name__)
        return JSONResponse(status_code=500, content={"detail": DB_ERROR_DETAIL})

    @app.exception_handler(Exception)
    async def unexpected_exception_handler(request: Request, exc: Exception):
        logger.error("Unexpected application exception during %s %s: %s [status=500]",
                     request.method, request.url.path, type(exc).__name__, exc_info=exc)
        return JSONResponse(status_code=500, content={"detail": UNEXPECTED_ERROR_DETAIL})
