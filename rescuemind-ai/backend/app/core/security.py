"""Authentication (Firebase or local dev tokens), RBAC and a small rate limiter."""
from __future__ import annotations

import time
from collections import defaultdict
from dataclasses import dataclass

from fastapi import Depends, Header, HTTPException, Request

from .config import Settings, get_settings

ROLES = {"VIEWER", "ANALYST", "OPERATOR", "ADMIN"}
PERMS: dict[str, set[str]] = {
    "VIEWER": {"read"},
    "ANALYST": {"read", "analyze"},
    "OPERATOR": {"read", "analyze", "approve", "sos_review"},
    "ADMIN": {"read", "analyze", "approve", "sos_review", "admin"},
}


@dataclass(frozen=True)
class User:
    uid: str
    role: str

    def can(self, perm: str) -> bool:
        return perm in PERMS.get(self.role, set())


def _firebase_user(token: str) -> User:  # pragma: no cover - needs Firebase project
    import firebase_admin
    from firebase_admin import auth

    if not firebase_admin._apps:
        firebase_admin.initialize_app()
    claims = auth.verify_id_token(token)
    role = claims.get("role", "VIEWER")
    return User(claims["uid"], role if role in ROLES else "VIEWER")


def authenticate(authorization: str | None, settings: Settings) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "missing bearer token")
    token = authorization[7:].strip()
    if settings.auth_mode == "dev":
        parts = token.split(":")
        if len(parts) == 3 and parts[0] == "dev" and parts[1] in ROLES and parts[2].isalnum():
            return User(parts[2], parts[1])
        raise HTTPException(401, "invalid dev token")
    try:
        return _firebase_user(token)
    except Exception as e:  # noqa: BLE001
        raise HTTPException(401, "invalid or expired token") from e


_hits: dict[str, list[float]] = defaultdict(list)


def current_user(request: Request, authorization: str | None = Header(default=None)) -> User:
    settings = get_settings()
    user = authenticate(authorization, settings)
    now = time.monotonic()
    window = [t for t in _hits[user.uid] if now - t < 60]
    if len(window) >= settings.rate_limit_per_min:
        raise HTTPException(429, "rate limit exceeded")
    window.append(now)
    _hits[user.uid] = window
    return user


def require(perm: str):
    def dep(user: User = Depends(current_user)) -> User:
        if not user.can(perm):
            raise HTTPException(403, f"role {user.role} lacks '{perm}' permission")
        return user

    return dep
