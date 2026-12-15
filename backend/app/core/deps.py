"""Shared dependencies: current user, role checks, client IP."""

from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.errors import forbidden, unauthorized
from app.core.security import decode_token
from app.models import User
from app.models.enums import Role

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    cred: HTTPAuthorizationCredentials | None = Depends(bearer), db: Session = Depends(get_db)
) -> User:
    if cred is None:
        raise unauthorized()
    user_id, tv = decode_token(cred.credentials, "access")
    user = db.get(User, user_id)
    if not user or not user.is_active or user.deleted_at or user.token_version != tv:
        raise unauthorized()
    return user


def require_roles(*roles: Role):
    def dep(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise forbidden()
        return user

    return dep


def client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None
