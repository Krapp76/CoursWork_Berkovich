"""Administrator CLI: run only inside trusted server environment."""

import argparse
from app.core.database import SessionLocal
from app.models import User


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("email")
    parser.add_argument(
        "--role", choices=["user", "moderator", "admin"], default="moderator"
    )
    args = parser.parse_args()
    with SessionLocal() as db:
        user = db.query(User).filter_by(email=args.email).first()
        if user is None:
            raise SystemExit("Account not found")
        user.role = args.role
        db.commit()
        print(f"{user.email}: {user.role}")


if __name__ == "__main__":
    main()
