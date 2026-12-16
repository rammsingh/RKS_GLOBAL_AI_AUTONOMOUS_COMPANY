"""FastAPI RBAC, authentication dependencies, and 10-seat delegation helpers."""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable

from fastapi import Depends, Header, HTTPException, Request, status
import jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.database import get_db
from backend.models.identity import Role, RolePermission, Permission, User, UserRole
from backend.security.auth import decode_token, verify_csrf_token


@dataclass
class AuthenticatedPrincipal:
    user_id: str
    email: str
    full_name: str
    tenant_id: str
    is_founder: bool
    seats: list[str]
    permissions: set[str]


async def get_current_principal(
    request: Request,
    authorization: str | None = Header(default=None),
    x_csrf_token: str | None = Header(default=None),
    db: AsyncSession = Depends(get_db),
) -> AuthenticatedPrincipal:
    token: str | None = None
    using_cookie = False
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1].strip()
    elif request.cookies.get("rks_access_token"):
        token = request.cookies.get("rks_access_token")
        using_cookie = True

    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )

    try:
        payload = decode_token(token)
    except jwt.PyJWTError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
        ) from exc

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Malformed token")

    if using_cookie and request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        if not x_csrf_token or not verify_csrf_token(user_id, x_csrf_token):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="CSRF token validation failed",
            )

    user = await db.scalar(
        select(User).where(User.id == user_id, User.is_active.is_(True), User.deleted_at.is_(None))
    )
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive")

    now = datetime.now(timezone.utc)
    # Collect active direct roles + active delegated roles
    direct_rows = (
        await db.execute(
            select(UserRole, Role)
            .join(Role, UserRole.role_id == Role.id)
            .where(UserRole.user_id == user.id)
        )
    ).all()
    delegated_rows = (
        await db.execute(
            select(UserRole, Role)
            .join(Role, UserRole.role_id == Role.id)
            .where(UserRole.delegated_to_user_id == user.id)
        )
    ).all()

    seats: list[str] = []
    role_ids: list[str] = []
    for ur, role in [*direct_rows, *delegated_rows]:
        if ur.valid_from and ur.valid_from.replace(tzinfo=timezone.utc) > now:
            continue
        if ur.valid_until and ur.valid_until.replace(tzinfo=timezone.utc) < now:
            continue
        role_ids.append(role.id)
        if role.seat_number and role.seat_number not in seats:
            seats.append(role.seat_number)

    perm_codes: set[str] = set()
    if role_ids:
        perm_rows = (
            await db.execute(
                select(Permission.code)
                .join(RolePermission, RolePermission.permission_id == Permission.id)
                .where(RolePermission.role_id.in_(role_ids))
            )
        ).scalars().all()
        perm_codes.update(perm_rows)

    if user.is_founder:
        perm_codes.add("*")
        if "H01" not in seats:
            seats.insert(0, "H01")

    return AuthenticatedPrincipal(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        tenant_id=user.tenant_id,
        is_founder=user.is_founder,
        seats=seats,
        permissions=perm_codes,
    )


def require_permission(required_permission: str):
    async def _dependency(
        principal: AuthenticatedPrincipal = Depends(get_current_principal),
    ) -> AuthenticatedPrincipal:
        if "*" in principal.permissions or required_permission in principal.permissions:
            return principal
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Missing required permission: {required_permission}",
        )

    return _dependency


def require_seats(allowed_seats: Iterable[str]):
    allowed = set(allowed_seats)

    async def _dependency(
        principal: AuthenticatedPrincipal = Depends(get_current_principal),
    ) -> AuthenticatedPrincipal:
        if principal.is_founder or "H01" in principal.seats:
            return principal
        if allowed.intersection(principal.seats):
            return principal
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Requires one of supervisory seats: {sorted(allowed)}",
        )

    return _dependency
