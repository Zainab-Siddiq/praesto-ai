"""
MVP Authentication & Role-Based Authorization Service (Phase 3 - Step 9).

Provides:
- Signed HMAC-SHA256 bearer tokens (no plain-text passwords stored)
- `get_current_user` FastAPI dependency
- `require_role(*roles)` FastAPI dependency for server-side enforcement

Security Note:
This MVP auth mechanism is intentionally minimal for hackathon/demo use
and is NOT a substitute for production IAM / OAuth2.
"""

import base64
import hashlib
import hmac
import json
import time
from typing import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.config import settings
from app.database.session import get_db
from app.models.user import User

# `auto_error=False` lets us return a clean, consistent 401 message when the header is missing.
bearer_scheme = HTTPBearer(auto_error=False)


def _b64url_encode(data: bytes) -> str:
    """URL-safe Base64 encode without trailing padding."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    """URL-safe Base64 decode restoring missing padding."""
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def create_access_token(user: User) -> str:
    """
    Create a compact HMAC-SHA256 signed token containing user ID, role, and expiry.
    Format: `<base64url(payload)>.<base64url(signature)>`
    """
    now = int(time.time())
    payload = {
        "sub": user.id,
        "role": user.role,
        "iat": now,
        "exp": now + settings.AUTH_TOKEN_EXPIRE_MINUTES * 60,
    }
    payload_bytes = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    encoded_payload = _b64url_encode(payload_bytes)

    signature = hmac.new(
        settings.AUTH_SECRET.encode("utf-8"),
        encoded_payload.encode("ascii"),
        hashlib.sha256,
    ).digest()
    return f"{encoded_payload}.{_b64url_encode(signature)}"


def verify_access_token(token: str) -> dict:
    """Validate token structure, HMAC signature, and expiration timestamp."""
    try:
        encoded_payload, encoded_sig = token.split(".", 1)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token format",
        ) from exc

    expected_sig = hmac.new(
        settings.AUTH_SECRET.encode("utf-8"),
        encoded_payload.encode("ascii"),
        hashlib.sha256,
    ).digest()

    try:
        provided_sig = _b64url_decode(encoded_sig)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed token signature",
        ) from exc

    # Constant-time comparison prevents timing attacks
    if not hmac.compare_digest(expected_sig, provided_sig):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token signature",
        )

    try:
        payload = json.loads(_b64url_decode(encoded_payload).decode("utf-8"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Malformed token payload",
        ) from exc

    if int(payload.get("exp", 0)) < int(time.time()):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication token has expired",
        )

    return payload


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Resolve and return the authenticated `User` from the Bearer token."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required (Bearer token missing)",
        )

    payload = verify_access_token(credentials.credentials)
    user_id = payload.get("sub")
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject",
        )

    user = db.get(User, int(user_id))
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User associated with token no longer exists",
        )

    return user


def require_role(*allowed_roles: str) -> Callable[..., User]:
    """
    FastAPI dependency factory enforcing server-side role checks.

    Example:
        `user: User = Depends(require_role("coordinator"))`
    """

    def _role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=(
                    f"Access denied: role '{current_user.role}' cannot perform this action. "
                    f"Required: {', '.join(allowed_roles)}."
                ),
            )
        return current_user

    return _role_checker
