"""Enforce administrator access on inventory endpoints."""

from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from backend.services.auth import authenticate

_basic = HTTPBasic()


def require_user(
    credentials: Annotated[HTTPBasicCredentials, Depends(_basic)],
) -> tuple[int, str]:
    """Return an active authenticated user and their role."""
    identity = authenticate(credentials.username, credentials.password)
    if identity is None:
        raise HTTPException(
            401, "Invalid credentials.", headers={"WWW-Authenticate": "Basic"}
        )
    return identity


def require_admin(identity: Annotated[tuple[int, str], Depends(require_user)]) -> int:
    """Return the authenticated administrator's identifier."""
    user_id, role = identity
    if role != "admin":
        raise HTTPException(403, "Administrator access required.")
    return user_id
