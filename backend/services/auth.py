"""Authenticate local users and provision administrators."""

import argparse
from getpass import getpass

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from backend.db import SessionFactory
from backend.models.user import User

_passwords = PasswordHasher()


def authenticate(username: str, password: str) -> tuple[int, str] | None:
    """Return the active user's identifier and role for valid credentials."""
    if not username.isprintable() or len(username) > 100 or len(password) > 256:
        return None
    with SessionFactory() as session:
        user = session.scalar(select(User).where(User.username == username))
        if user is None or not user.active:
            return None
        try:
            _passwords.verify(user.password_hash, password)
        except (VerificationError, InvalidHashError):
            return None
        return user.id, user.role


def main() -> None:
    """Create an administrator from a password entered at the terminal."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("username")
    args = parser.parse_args()
    if (
        not args.username.isascii()
        or not args.username.isprintable()
        or not 1 <= len(args.username) <= 100
        or any(char.isspace() or char == ":" for char in args.username)
    ):
        parser.error("Use an ASCII username without spaces or colons.")
    password = getpass("Password: ")
    if (
        not password.isascii()
        or not 12 <= len(password) <= 256
        or password != getpass("Confirm password: ")
    ):
        parser.error("Use 12 to 256 ASCII characters and confirm the same password.")
    try:
        with SessionFactory.begin() as session:
            session.add(
                User(
                    username=args.username,
                    password_hash=_passwords.hash(password),
                    role="admin",
                )
            )
    except IntegrityError:
        parser.exit(1, "The username already exists.\n")


if __name__ == "__main__":
    main()
