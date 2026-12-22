"""Authentication, 10-employee headcount vs 10-seat RBAC, assignment & delegation APIs."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.agents.seeder import ensure_founder_account, seed_core_organization
from backend.api.schemas import (
    AssignSeatRequest,
    BootstrapFounderRequest,
    CreateUserRequest,
    DelegateSeatRequest,
    LoginRequest,
)
from backend.core.config import get_settings
from backend.core.database import get_db
from backend.models.governance import AuditLog
from backend.models.identity import Role, User, UserRole
from backend.security.auth import (
    create_access_token,
    generate_csrf_token,
    hash_password,
    verify_password,
)
from backend.security.rbac import (
    AuthenticatedPrincipal,
    get_current_principal,
    require_permission,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication & Human Organization"])


@router.post("/bootstrap-founder", status_code=status.HTTP_201_CREATED)
async def bootstrap_founder(
    body: BootstrapFounderRequest,
    db: AsyncSession = Depends(get_db),
):
    """One-time Founder (H01) account creation when zero human users exist."""
    settings = get_settings()
    user_count = await db.scalar(
        select(func.count(User.id)).where(User.tenant_id == settings.tenant_id)
    )
    if user_count and user_count > 0:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Founder account already bootstrapped.",
        )
    await seed_core_organization(db, settings.tenant_id)
    founder = await ensure_founder_account(
        db=db,
        email=body.email,
        full_name=body.full_name,
        password=body.password,
        tenant_id=settings.tenant_id,
    )
    return {"id": founder.id, "email": founder.email, "seat": "H01"}


@router.post("/login")
async def login(
    body: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    user = await db.scalar(
        select(User).where(
            User.tenant_id == settings.tenant_id,
            User.email == body.email,
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
    )
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    user.last_login_at = datetime.now(timezone.utc)
    role_rows = (
        await db.execute(
            select(Role.seat_number)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(UserRole.user_id == user.id)
        )
    ).scalars().all()
    seats = [s for s in role_rows if s]
    if user.is_founder and "H01" not in seats:
        seats.insert(0, "H01")

    token = create_access_token(
        subject=user.id,
        tenant_id=user.tenant_id,
        seats=seats,
        permissions=["*"],
    )
    csrf = generate_csrf_token(user.id)
    response.set_cookie(
        key="rks_access_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=settings.app_env == "production",
    )
    db.add(
        AuditLog(
            tenant_id=user.tenant_id,
            actor_type="user",
            actor_id=user.id,
            action="user_login",
            resource_type="user",
            resource_id=user.id,
        )
    )
    await db.commit()
    return {
        "access_token": token,
        "token_type": "bearer",
        "csrf_token": csrf,
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "is_founder": user.is_founder,
            "seats": seats,
        },
    }


@router.post("/logout")
async def logout(response: Response):
    """Clear HttpOnly session cookie cleanly."""
    response.delete_cookie(key="rks_access_token")
    return {"status": "logged_out"}


@router.get("/me")
async def get_me(principal: AuthenticatedPrincipal = Depends(get_current_principal)):
    return {
        "user_id": principal.user_id,
        "email": principal.email,
        "full_name": principal.full_name,
        "is_founder": principal.is_founder,
        "seats": principal.seats,
        "permissions": sorted(principal.permissions),
    }


@router.get("/organization")
async def get_human_organization(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    """Report actual active human employee headcount separately from 10 supervisory seats."""
    users = (
        await db.scalars(
            select(User).where(
                User.tenant_id == principal.tenant_id,
                User.is_active.is_(True),
                User.deleted_at.is_(None),
            )
        )
    ).all()
    roles = (
        await db.scalars(
            select(Role)
            .where(Role.tenant_id == principal.tenant_id, Role.is_supervisory_seat.is_(True))
            .order_by(Role.code)
        )
    ).all()

    now = datetime.now(timezone.utc)
    user_roles = (
        await db.scalars(select(UserRole).where(UserRole.tenant_id == principal.tenant_id))
    ).all()

    seat_assignments: dict[str, list[dict]] = {r.code: [] for r in roles}
    user_map = {u.id: u for u in users}
    for ur in user_roles:
        role = next((r for r in roles if r.id == ur.role_id), None)
        if not role:
            continue
        if ur.valid_until and ur.valid_until.replace(tzinfo=timezone.utc) < now:
            continue
        holder = user_map.get(ur.delegated_to_user_id or ur.user_id)
        if holder:
            seat_assignments[role.code].append(
                {
                    "user_id": holder.id,
                    "full_name": holder.full_name,
                    "email": holder.email,
                    "is_delegated": bool(ur.delegated_to_user_id),
                    "valid_from": ur.valid_from.isoformat() if ur.valid_from else None,
                    "valid_until": ur.valid_until.isoformat() if ur.valid_until else None,
                }
            )

    occupied_seats = sum(1 for v in seat_assignments.values() if len(v) > 0)
    return {
        "target_employee_headcount": 10,
        "actual_employee_count": len(users),
        "total_supervisory_seats": len(roles),
        "occupied_seat_count": occupied_seats,
        "employees": [
            {"id": u.id, "email": u.email, "full_name": u.full_name, "is_founder": u.is_founder}
            for u in users
        ],
        "seats": [
            {
                "code": r.code,
                "name": r.name,
                "description": r.description,
                "status": "occupied" if seat_assignments[r.code] else "unassigned",
                "holders": seat_assignments[r.code],
            }
            for r in roles
        ],
    }


@router.post("/users", status_code=status.HTTP_201_CREATED)
async def create_human_employee(
    body: CreateUserRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
):
    exists = await db.scalar(
        select(User).where(User.tenant_id == principal.tenant_id, User.email == body.email)
    )
    if exists:
        raise HTTPException(status_code=409, detail="Email already exists")
    user = User(
        tenant_id=principal.tenant_id,
        email=body.email,
        full_name=body.full_name,
        password_hash=hash_password(body.password),
        is_active=True,
        is_founder=False,
    )
    db.add(user)
    await db.flush()
    for seat in body.seat_codes:
        role = await db.scalar(
            select(Role).where(Role.tenant_id == principal.tenant_id, Role.code == seat)
        )
        if role:
            db.add(UserRole(tenant_id=principal.tenant_id, user_id=user.id, role_id=role.id))
    db.add(
        AuditLog(
            tenant_id=principal.tenant_id,
            actor_type="user",
            actor_id=principal.user_id,
            action="employee_created",
            resource_type="user",
            resource_id=user.id,
            metadata_json={"seats": body.seat_codes},
        )
    )
    await db.commit()
    return {"id": user.id, "email": user.email, "seats": body.seat_codes}


@router.post("/seats/assign")
async def assign_seat(
    body: AssignSeatRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
):
    role = await db.scalar(
        select(Role).where(Role.tenant_id == principal.tenant_id, Role.code == body.seat_code)
    )
    user = await db.scalar(
        select(User).where(
            User.tenant_id == principal.tenant_id,
            User.id == body.user_id,
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
    )
    if not role or not user:
        raise HTTPException(status_code=404, detail="User or seat not found")
    existing = await db.scalar(
        select(UserRole).where(
            UserRole.tenant_id == principal.tenant_id,
            UserRole.user_id == user.id,
            UserRole.role_id == role.id,
            UserRole.delegated_to_user_id.is_(None),
        )
    )
    if not existing:
        db.add(UserRole(tenant_id=principal.tenant_id, user_id=user.id, role_id=role.id))
    db.add(
        AuditLog(
            tenant_id=principal.tenant_id,
            actor_type="user",
            actor_id=principal.user_id,
            action="seat_assigned",
            resource_type="role",
            resource_id=role.id,
            metadata_json={"seat_code": body.seat_code, "user_id": user.id},
        )
    )
    await db.commit()
    return {"status": "assigned", "seat_code": body.seat_code, "user_id": user.id}


@router.post("/seats/delegate")
async def delegate_seat(
    body: DelegateSeatRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
):
    if body.valid_until <= body.valid_from:
        raise HTTPException(status_code=422, detail="valid_until must be after valid_from")
    role = await db.scalar(
        select(Role).where(Role.tenant_id == principal.tenant_id, Role.code == body.seat_code)
    )
    from_user = await db.scalar(
        select(User).where(
            User.tenant_id == principal.tenant_id,
            User.id == body.from_user_id,
            User.deleted_at.is_(None),
        )
    )
    to_user = await db.scalar(
        select(User).where(
            User.tenant_id == principal.tenant_id,
            User.id == body.to_user_id,
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
    )
    if not role or not from_user or not to_user:
        raise HTTPException(status_code=404, detail="Seat or active tenant users not found")
    db.add(
        UserRole(
            tenant_id=principal.tenant_id,
            user_id=body.from_user_id,
            role_id=role.id,
            delegated_to_user_id=body.to_user_id,
            is_temporary=True,
            valid_from=body.valid_from,
            valid_until=body.valid_until,
        )
    )
    db.add(
        AuditLog(
            tenant_id=principal.tenant_id,
            actor_type="user",
            actor_id=principal.user_id,
            action="seat_delegated",
            resource_type="role",
            resource_id=role.id,
            metadata_json={"seat": body.seat_code, "to_user_id": body.to_user_id},
        )
    )
    await db.commit()
    return {"status": "delegated", "seat_code": body.seat_code, "to_user_id": body.to_user_id}
