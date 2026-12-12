from datetime import datetime, timedelta, timezone
from typing import Annotated, Callable
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db

settings = get_settings()

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer(auto_error=False)

ROLE_SUPER_ADMIN = "SUPER_ADMIN"
ROLE_BUSINESS_ADMIN = "BUSINESS_ADMIN"
ROLE_ANALYST = "ANALYST"
ROLE_INVENTORY_MANAGER = "INVENTORY_MANAGER"
ROLE_LOGISTICS_MANAGER = "LOGISTICS_MANAGER"
ROLE_APPROVER = "APPROVER"

ALL_ROLES = [
    ROLE_SUPER_ADMIN,
    ROLE_BUSINESS_ADMIN,
    ROLE_ANALYST,
    ROLE_INVENTORY_MANAGER,
    ROLE_LOGISTICS_MANAGER,
    ROLE_APPROVER,
]


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(
    user_id: str,
    organization_id: str,
    role: str,
    token_version: int = 1,
    expires_delta: timedelta | None = None,
) -> str:
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    payload = {
        "sub": user_id,
        "org_id": organization_id,
        "role": role,
        "tv": token_version,
        "exp": expire,
        "type": "access",
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_access_token(token: str) -> dict:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if payload.get("type") != "access" or not payload.get("sub") or not payload.get("org_id"):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication token.",
            )
        return payload
    except JWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials.",
        ) from exc


class CurrentContext:
    def __init__(self, user, organization_id: str, role: str):
        self.user = user
        self.user_id: str = str(user.id)
        self.organization_id: str = str(organization_id)
        self.role: str = role


def get_current_context(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> CurrentContext:
    from app.models.core import OrganizationMember, Role, User

    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    payload = decode_access_token(credentials.credentials)
    user_id = payload["sub"]
    org_id = payload["org_id"]

    user = db.scalar(select(User).where(User.id == user_id, User.is_active.is_(True)))
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or inactive.",
        )
    if payload.get("tv") is not None and payload.get("tv") != user.token_version:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has been logged out or revoked.",
        )

    membership = db.execute(
        select(OrganizationMember, Role)
        .join(Role, OrganizationMember.role_id == Role.id)
        .where(
            OrganizationMember.user_id == user_id,
            OrganizationMember.organization_id == org_id,
        )
    ).first()

    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User does not belong to the active organization.",
        )

    _, role_obj = membership
    return CurrentContext(user=user, organization_id=org_id, role=role_obj.name)


def require_roles(*allowed_roles: str) -> Callable[[CurrentContext], CurrentContext]:
    def dependency(ctx: Annotated[CurrentContext, Depends(get_current_context)]) -> CurrentContext:
        if ctx.role in (ROLE_SUPER_ADMIN, ROLE_BUSINESS_ADMIN):
            return ctx
        if ctx.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{ctx.role}' lacks permission. Required: {', '.join(allowed_roles)}.",
            )
        return ctx

    return dependency
