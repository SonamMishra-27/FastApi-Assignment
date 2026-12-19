import os
from database import SessionLocal
from models import User
from auth import hash_password
from logging_config import logger


def seed_admin() -> None:
    email = os.getenv("ADMIN_EMAIL")
    password = os.getenv("ADMIN_PASSWORD")
    if not email or not password:
        raise RuntimeError("ADMIN_EMAIL and ADMIN_PASSWORD are required")

    db = SessionLocal()
    try:
        existing = db.query(User).filter(User.email == email).first()
        if existing:
            existing.role = "admin"
            existing.is_active = True
            db.commit()
            print(f"Administrator already exists: {email}")
            logger.info("Administrator account verified")
            return
        db.add(User(
            name="Administrator",
            email=email,
            password=hash_password(password),
            role="admin",
            is_active=True,
        ))
        db.commit()
        print(f"Administrator seeded: {email}")
        logger.info("Administrator account seeded")
    finally:
        db.close()


if __name__ == "__main__":
    seed_admin()
