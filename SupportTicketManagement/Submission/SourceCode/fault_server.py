import os
from fastapi import FastAPI
from sqlalchemy.orm import Session

from main import app as real_app
from main import get_ticket_service
from database import get_db, SessionLocal
from models import SupportTicket

fault_app = real_app
fault_app.title = "Controlled Fault-Injection Server"

mode = {"value": "e05"}

class FaultTicketService:
    def get_ticket(self, db: Session, ticket_id: int):
        if mode["value"] in ("e02", "e05", "e06"):
            raise RuntimeError("controlled fault-injection failure")
        return db.query(SupportTicket).filter(SupportTicket.id == ticket_id).first()

    def create_ticket(self, db: Session, user_id: int, data):
        if mode["value"] == "e01":
            raise RuntimeError("controlled ticket creation database failure")
        raise RuntimeError("controlled ticket creation database failure")


def fault_db():
    if mode["value"] in ("e03", "e04", "e06"):
        raise RuntimeError("controlled database session failure")
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


real_app.dependency_overrides[get_ticket_service] = lambda: FaultTicketService()
real_app.dependency_overrides[get_db] = fault_db


@fault_app.post("/__fault__/mode/{name}")
def set_mode(name: str):
    mode["value"] = name
    return {"mode": name}
