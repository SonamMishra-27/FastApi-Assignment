"""Controlled initial setup: creates the administrator account.

Usage (credentials come from environment variables, never from source code):
    export ADMIN_EMAIL=admin@example.com ADMIN_PASSWORD='Admin@12345' ADMIN_NAME='Support Admin'
    python seed_admin.py
"""
import logging
import os
import sys

import auth
import crud
import models  # noqa: F401  (registers the tables)
import schemas
from database import Base, SessionLocal, engine
from logging_config import setup_logging

setup_logging()
logger = logging.getLogger("support_ticket_app.seed")


def seed_admin(name: str, email: str, password: str) -> str:
    # Reuse the registration validation rules (valid email, minimum password length)
    valid = schemas.UserRegister(name=name, email=email, password=password)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        if crud.get_user_by_email(db, valid.email):
            return "exists"
        admin = crud.create_user(db, valid.name, valid.email, auth.hash_password(valid.password), role="admin")
        logger.info("Administrator account created via seed script: user_id=%s email=%s", admin.id, admin.email)
        return "created"


if __name__ == "__main__":
    email, password = os.getenv("ADMIN_EMAIL"), os.getenv("ADMIN_PASSWORD")
    if not email or not password:
        sys.exit("Set ADMIN_EMAIL and ADMIN_PASSWORD environment variables first.")
    result = seed_admin(os.getenv("ADMIN_NAME", "System Administrator"), email, password)
    print(f"Administrator account {result}: {email}")
