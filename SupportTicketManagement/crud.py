"""Database operations (SQLAlchemy). Routes talk to the DB only through this module."""
from typing import Dict, List, Optional

from fastapi import Depends
from sqlalchemy import func
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from database import get_db
from models import SupportTicket, User, utcnow

STATUSES = ("Open", "In Progress", "Resolved", "Closed")


# ----------------------------------------------------------------------------- users
def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email.lower()).first()


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.get(User, user_id)


def create_user(db: Session, name: str, email: str, password_hash: str, role: str = "user") -> User:
    user = User(name=name, email=email.lower(), password=password_hash, role=role, is_active=True)
    db.add(user)
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    db.refresh(user)
    return user


def get_all_users(db: Session) -> List[User]:
    return db.query(User).order_by(User.id).all()


def count_users(db: Session) -> int:
    return db.query(func.count(User.id)).scalar() or 0


# --------------------------------------------------------------------------- tickets
class TicketRepository:
    """All ticket queries. Injected into routes via Depends(get_ticket_repository),
    which is what the MagicMock tests replace with dependency_overrides."""

    def __init__(self, db: Session):
        self.db = db

    def _commit(self) -> None:
        try:
            self.db.commit()
        except SQLAlchemyError:
            self.db.rollback()
            raise

    def create_ticket(self, user_id: int, data: dict) -> SupportTicket:
        ticket = SupportTicket(user_id=user_id, status="Open", **data)
        self.db.add(ticket)
        self._commit()
        self.db.refresh(ticket)
        return ticket

    def get_ticket(self, ticket_id: int) -> Optional[SupportTicket]:
        return self.db.get(SupportTicket, ticket_id)

    def get_tickets_by_user(self, user_id: int) -> List[SupportTicket]:
        return (self.db.query(SupportTicket)
                .filter(SupportTicket.user_id == user_id)
                .order_by(SupportTicket.id).all())

    def get_recent_tickets(self, user_id: int, limit: int = 5) -> List[SupportTicket]:
        return (self.db.query(SupportTicket)
                .filter(SupportTicket.user_id == user_id)
                .order_by(SupportTicket.created_at.desc(), SupportTicket.id.desc())
                .limit(limit).all())

    def get_all_tickets(self) -> List[SupportTicket]:
        return (self.db.query(SupportTicket)
                .options(joinedload(SupportTicket.owner))
                .order_by(SupportTicket.id).all())

    def update_ticket(self, ticket: SupportTicket, changes: dict) -> SupportTicket:
        for field, value in changes.items():
            setattr(ticket, field, value)
        ticket.updated_at = utcnow()
        self._commit()
        self.db.refresh(ticket)
        return ticket

    def delete_ticket(self, ticket: SupportTicket) -> None:
        self.db.delete(ticket)
        self._commit()

    def get_status_counts(self, user_id: Optional[int] = None) -> Dict[str, int]:
        """Counts per status (and total); for one user or, if user_id is None, for everyone."""
        query = self.db.query(SupportTicket.status, func.count(SupportTicket.id))
        if user_id is not None:
            query = query.filter(SupportTicket.user_id == user_id)
        counts = {status: 0 for status in STATUSES}
        for status, count in query.group_by(SupportTicket.status).all():
            counts[status] = count
        counts["total"] = sum(counts[s] for s in STATUSES)
        return counts


def get_ticket_repository(db: Session = Depends(get_db)) -> TicketRepository:
    return TicketRepository(db)
