"""Controlled local administrator creation; never permits public admin registration."""
import getpass

from sqlalchemy import select

from app.database.session import SessionLocal
from app.core.security import hash_password
from app.models import User
from app.schemas.auth import validate_password


if __name__ == "__main__":
    if SessionLocal is None:
        raise RuntimeError("DATABASE_URL is not configured")
    email = input("Administrator email: ").strip()
    password = getpass.getpass("Administrator password: ")
    validate_password(password)
    with SessionLocal.begin() as session:
        if session.scalar(select(User).where(User.email == email.casefold())):
            raise RuntimeError("An account with this email already exists")
        session.add(User(email=email.casefold(), password_hash=hash_password(password), role="administrator", status="active"))
    print("administrator_created")
