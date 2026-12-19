"""Controlled-failure demo server used ONLY to capture Swagger evidence for E01-E06.

It runs the real application, but replaces dependencies (dependency_overrides) with
fault-injecting versions that fail on demand. The real database is never corrupted:
the failures are raised in code, exactly like the MagicMock/Pytest tests do.

    POST /_fault/{mode}   modes: none | create_db_error | retrieve_db_error |
                          update_unexpected | delete_unexpected |
                          mock_dependency_raises | db_session_fails
"""
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import uvicorn  # noqa: E402
from fastapi import Depends  # noqa: E402
from sqlalchemy.exc import OperationalError  # noqa: E402

from crud import TicketRepository, get_ticket_repository  # noqa: E402
from database import get_db  # noqa: E402
from main import app  # noqa: E402

FAULT = {"mode": "none"}


def _db_error(statement: str) -> OperationalError:
    return OperationalError(statement, {}, Exception("simulated database failure (controlled)"))


class FaultInjectingRepository(TicketRepository):
    def create_ticket(self, user_id, data):
        if FAULT["mode"] == "create_db_error":
            raise _db_error("INSERT INTO support_tickets ...")
        return super().create_ticket(user_id, data)

    def get_tickets_by_user(self, user_id):
        if FAULT["mode"] == "retrieve_db_error":
            raise _db_error("SELECT ... FROM support_tickets ...")
        return super().get_tickets_by_user(user_id)

    def update_ticket(self, ticket, changes):
        if FAULT["mode"] == "update_unexpected":
            raise RuntimeError("simulated unexpected failure during update (controlled)")
        return super().update_ticket(ticket, changes)

    def delete_ticket(self, ticket):
        if FAULT["mode"] == "delete_unexpected":
            raise RuntimeError("simulated unexpected failure during delete (controlled)")
        return super().delete_ticket(ticket)


def repository_override(db=Depends(get_db)):
    if FAULT["mode"] == "mock_dependency_raises":
        repo = MagicMock(spec=TicketRepository, name="MockTicketRepository")
        repo.get_ticket.side_effect = RuntimeError("Simulated failure raised by a mocked dependency")
        return repo
    return FaultInjectingRepository(db)


_real_get_db = get_db


def db_override():
    if FAULT["mode"] == "db_session_fails":
        raise _db_error("SELECT 1")
    yield from _real_get_db()


app.dependency_overrides[get_ticket_repository] = repository_override
app.dependency_overrides[get_db] = db_override


@app.post("/_fault/{mode}", include_in_schema=False)
def set_fault(mode: str):
    FAULT["mode"] = mode
    return {"fault_mode": mode}


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=int(os.getenv("PORT", "8000")), log_level="warning")
