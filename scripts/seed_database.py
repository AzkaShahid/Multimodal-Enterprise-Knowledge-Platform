
from getpass import getpass

from sqlalchemy import select

from app.db.session import SessionLocal
from app.db.models import User
from app.core.security import hash_password


USERS = [
    {
        "email": "admin@nexus.local",
        "full_name": "Nexus Administrator",
        "role": "ADMIN",
        "department": "IT",
    },
    {
        "email": "finance.manager@nexus.local",
        "full_name": "Finance Manager",
        "role": "MANAGER",
        "department": "Finance",
    },
    {
        "email": "hr.employee@nexus.local",
        "full_name": "HR Employee",
        "role": "EMPLOYEE",
        "department": "HR",
    },
    {
        "email": "finance.employee@nexus.local",
        "full_name": "Finance Employee",
        "role": "EMPLOYEE",
        "department": "Finance",
    },
]


def main():
    with SessionLocal() as db:
        for data in USERS:
            existing = db.scalar(
                select(User).where(
                    User.email == data["email"]
                )
            )

            if existing:
                print("Already exists:", data["email"])
                continue

            password = getpass(
                f"Password for {data['email']}: "
            )

            if len(password) < 12:
                raise ValueError(
                    "Password must have at least 12 characters"
                )

            user = User(
                **data,
                password_hash=hash_password(password),
            )

            db.add(user)
            db.commit()

            print("Created:", user.email)


if __name__ == "__main__":
    main()
