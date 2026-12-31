"""Authentication, User ID logins, password resets, profiles, 10-seat RBAC & Admin/VP/HR promotion/demotion."""

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import delete, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.agents.seeder import ensure_founder_account, seed_core_organization
from backend.api.schemas import (
    AdminResetUserPasswordRequest,
    AssignSeatRequest,
    BootstrapFounderRequest,
    CreateUserRequest,
    DelegateSeatRequest,
    LoginRequest,
    ResetPasswordRequest,
    RoleChangeRequest,
    ToggleUserActiveRequest,
    UpdateOwnProfileRequest,
)
from backend.core.config import get_settings
from backend.core.database import get_db
from backend.models.governance import AuditLog, Notification
from backend.models.identity import Role, User, UserRole
from backend.security.auth import (
    create_access_token,
    generate_csrf_token,
    hash_password,
    verify_password,
)
from backend.security.org_hierarchy import (
    ALL_DEPARTMENT_CODES,
    DEPARTMENT_DEFAULT_MODULES,
    ORG_ROLE_HIERARCHY,
    assert_can_manage_target_role,
    classify_role_transition,
    get_effective_actor_role,
    get_role_rank,
    list_role_catalog_for_actor,
    normalize_org_role,
    resolve_profile_modules,
    sanitize_username,
)
from backend.security.rbac import (
    AuthenticatedPrincipal,
    get_current_principal,
    require_permission,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication & Human Organization"])


def _serialize_user_profile(user: User, seats: list[str], permissions: list[str] | None = None) -> dict[str, Any]:
    norm_role = normalize_org_role(getattr(user, "org_role", None), is_founder=user.is_founder)
    dept_code = (getattr(user, "department_code", None) or "MGT").upper()
    explicit_mods = list(getattr(user, "allowed_modules_json", None) or [])
    resolved_mods, default_mod = resolve_profile_modules(norm_role, dept_code, explicit_mods)
    return {
        "id": user.id,
        "user_id": user.id,
        "username": user.username or user.email.split("@", 1)[0].lower(),
        "email": user.email,
        "full_name": user.full_name,
        "is_active": user.is_active,
        "is_founder": user.is_founder,
        "org_role": norm_role,
        "role_label": ORG_ROLE_HIERARCHY[norm_role]["label"],
        "role_rank": get_role_rank(norm_role, is_founder=user.is_founder),
        "job_title": getattr(user, "job_title", None) or ORG_ROLE_HIERARCHY[norm_role]["label"],
        "department_code": dept_code,
        "experience_band": getattr(user, "experience_band", None) or "2 yr",
        "profile_summary": getattr(user, "profile_summary", "") or "",
        "skills": list(getattr(user, "skills_json", None) or []),
        "allowed_modules": resolved_mods,
        "default_module": default_mod,
        "must_reset_password": bool(getattr(user, "must_reset_password", False)),
        "reporting_to_user_id": getattr(user, "reporting_to_user_id", None),
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
        "seats": seats,
        **({"permissions": permissions} if permissions is not None else {}),
    }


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
    if body.username:
        try:
            founder.username = sanitize_username(body.username, body.email)
            await db.commit()
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {"id": founder.id, "username": founder.username, "email": founder.email, "seat": "H01"}


@router.post("/login")
async def login(
    body: LoginRequest,
    response: Response,
    db: AsyncSession = Depends(get_db),
):
    settings = get_settings()
    ident = (body.identifier or body.email or "").strip().lower()
    user = await db.scalar(
        select(User).where(
            User.tenant_id == settings.tenant_id,
            or_(func.lower(User.email) == ident, func.lower(User.username) == ident),
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
    )
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

    if user.is_founder and user.org_role != "admin":
        user.org_role = "admin"
    if not user.username:
        user.username = sanitize_username(None, user.email)

    user.last_login_at = datetime.now(timezone.utc)
    role_rows = (
        await db.execute(
            select(Role.seat_number)
            .join(UserRole, UserRole.role_id == Role.id)
            .where(or_(UserRole.user_id == user.id, UserRole.delegated_to_user_id == user.id))
        )
    ).scalars().all()
    seats: list[str] = []
    for s in role_rows:
        if s and s not in seats:
            seats.append(s)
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
            metadata_json={"identifier": ident, "org_role": user.org_role},
        )
    )
    await db.commit()
    return {
        "access_token": token,
        "token_type": "bearer",
        "csrf_token": csrf,
        "user": _serialize_user_profile(user, seats),
    }


@router.post("/logout")
async def logout(response: Response):
    """Clear HttpOnly session cookie cleanly."""
    response.delete_cookie(key="rks_access_token")
    return {"status": "logged_out"}


@router.get("/me")
async def get_me(
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
):
    user = await db.get(User, principal.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return _serialize_user_profile(
        user,
        principal.seats,
        permissions=sorted(principal.permissions),
    )


@router.post("/reset-password")
async def reset_own_password(
    body: ResetPasswordRequest,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
):
    """Allow an employee or Admin/VP/HR to reset their own password and clear first-login reset flag."""
    user = await db.scalar(
        select(User).where(
            User.id == principal.user_id,
            User.tenant_id == principal.tenant_id,
            User.is_active.is_(True),
            User.deleted_at.is_(None),
        )
    )
    if not user or not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Current password is incorrect")
    if verify_password(body.new_password, user.password_hash):
        raise HTTPException(status_code=422, detail="New password must differ from current password")

    user.password_hash = hash_password(body.new_password)
    user.must_reset_password = False
    user.password_changed_at = datetime.now(timezone.utc)
    db.add(
        AuditLog(
            tenant_id=principal.tenant_id,
            actor_type="user",
            actor_id=user.id,
            action="user_password_reset",
            resource_type="user",
            resource_id=user.id,
            metadata_json={"self_service": True},
        )
    )
    await db.commit()
    return {"status": "password_updated", "must_reset_password": False}


@router.put("/me/profile")
async def update_own_profile(
    body: UpdateOwnProfileRequest,
    principal: AuthenticatedPrincipal = Depends(get_current_principal),
    db: AsyncSession = Depends(get_db),
):
    """Allow the signed-in team member to explain their background, skills, and profile summary."""
    user = await db.scalar(
        select(User).where(
            User.id == principal.user_id,
            User.tenant_id == principal.tenant_id,
            User.deleted_at.is_(None),
        )
    )
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if body.full_name is not None:
        user.full_name = body.full_name.strip()
    if body.job_title is not None:
        user.job_title = body.job_title.strip()
    if body.experience_band is not None:
        user.experience_band = body.experience_band.strip()
    if body.profile_summary is not None:
        user.profile_summary = body.profile_summary.strip()
    if body.skills is not None:
        user.skills_json = [s.strip() for s in body.skills if s.strip()][:25]

    db.add(
        AuditLog(
            tenant_id=principal.tenant_id,
            actor_type="user",
            actor_id=user.id,
            action="user_profile_updated",
            resource_type="user",
            resource_id=user.id,
            metadata_json={"skills_count": len(user.skills_json or [])},
        )
    )
    await db.commit()
    return _serialize_user_profile(user, principal.seats, permissions=sorted(principal.permissions))


@router.get("/organization")
async def get_human_organization(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    """Report actual human employees (with roles/profiles/skills) separately from 10 supervisory seats."""
    users = (
        await db.scalars(
            select(User)
            .where(User.tenant_id == principal.tenant_id, User.deleted_at.is_(None))
            .order_by(User.created_at)
        )
    ).all()
    active_users = [u for u in users if u.is_active]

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
    user_seats: dict[str, list[str]] = {u.id: [] for u in users}
    user_map = {u.id: u for u in active_users}
    role_by_id = {r.id: r for r in roles}

    for ur in user_roles:
        role = role_by_id.get(ur.role_id)
        if not role:
            continue
        if ur.valid_until and ur.valid_until.replace(tzinfo=timezone.utc) < now:
            continue
        holder_id = ur.delegated_to_user_id or ur.user_id
        holder = user_map.get(holder_id)
        if holder:
            if role.code not in user_seats[holder.id]:
                user_seats[holder.id].append(role.code)
            seat_assignments[role.code].append(
                {
                    "user_id": holder.id,
                    "username": holder.username,
                    "full_name": holder.full_name,
                    "email": holder.email,
                    "org_role": normalize_org_role(holder.org_role, is_founder=holder.is_founder),
                    "is_delegated": bool(ur.delegated_to_user_id),
                    "valid_from": ur.valid_from.isoformat() if ur.valid_from else None,
                    "valid_until": ur.valid_until.isoformat() if ur.valid_until else None,
                }
            )

    for u in active_users:
        if u.is_founder and "H01" not in user_seats[u.id]:
            user_seats[u.id].insert(0, "H01")

    actor_eff_role = get_effective_actor_role(
        principal.is_founder, principal.org_role, principal.seats
    )
    occupied_seats = sum(1 for v in seat_assignments.values() if len(v) > 0)
    return {
        "target_employee_headcount": 10,
        "actual_employee_count": len(active_users),
        "total_supervisory_seats": len(roles),
        "occupied_seat_count": occupied_seats,
        "can_manage_roles": actor_eff_role in {"admin", "vp", "hr"},
        "actor_effective_role": actor_eff_role,
        "role_catalog": list_role_catalog_for_actor(actor_eff_role),
        "department_modules_map": DEPARTMENT_DEFAULT_MODULES,
        "employees": [
            _serialize_user_profile(u, user_seats.get(u.id, []))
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
    """Create a team member login with assigned User ID, temp password, role & profile (Admin/VP/HR)."""
    try:
        username = sanitize_username(body.username, body.email)
        norm_role = normalize_org_role(body.org_role)
        assert_can_manage_target_role(
            actor_user_id=principal.user_id,
            actor_is_founder=principal.is_founder,
            actor_org_role=principal.org_role,
            actor_seats=principal.seats,
            target_user_id=None,
            target_is_founder=False,
            target_current_role=None,
            new_org_role=norm_role,
            target_seats=body.seat_codes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    dept_code = (body.department_code or "MGT").strip().upper()
    if dept_code not in ALL_DEPARTMENT_CODES:
        raise HTTPException(status_code=422, detail=f"Invalid department_code '{dept_code}'")

    exists_email = await db.scalar(
        select(User).where(
            User.tenant_id == principal.tenant_id,
            func.lower(User.email) == body.email.strip().lower(),
        )
    )
    if exists_email:
        raise HTTPException(status_code=409, detail="Email already exists")

    exists_username = await db.scalar(
        select(User).where(
            User.tenant_id == principal.tenant_id,
            func.lower(User.username) == username.lower(),
        )
    )
    if exists_username:
        raise HTTPException(status_code=409, detail=f"User ID '{username}' already exists")

    resolved_mods, default_mod = resolve_profile_modules(norm_role, dept_code, body.allowed_modules)
    user = User(
        tenant_id=principal.tenant_id,
        username=username,
        email=body.email.strip().lower(),
        full_name=body.full_name.strip(),
        password_hash=hash_password(body.password),
        is_active=True,
        is_founder=False,
        org_role=norm_role,
        job_title=body.job_title.strip() or ORG_ROLE_HIERARCHY[norm_role]["label"],
        department_code=dept_code,
        experience_band=body.experience_band.strip() or "2 yr",
        profile_summary=body.profile_summary.strip(),
        skills_json=[s.strip() for s in body.skills if s.strip()][:25],
        allowed_modules_json=resolved_mods,
        must_reset_password=body.must_reset_password,
        reporting_to_user_id=body.reporting_to_user_id,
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
        Notification(
            tenant_id=principal.tenant_id,
            recipient_user_id=user.id,
            seat_code="H10" if norm_role not in {"admin", "vp"} else "H01",
            channel="in_app",
            title=f"New User Account Assigned: {user.full_name} ({username})",
            body=(
                f"Assigned role={norm_role}, dept={dept_code}, landing={default_mod}. "
                f"Initial password reset required: {user.must_reset_password}."
            ),
        )
    )
    db.add(
        AuditLog(
            tenant_id=principal.tenant_id,
            actor_type="user",
            actor_id=principal.user_id,
            action="employee_created",
            resource_type="user",
            resource_id=user.id,
            metadata_json={
                "username": username,
                "org_role": norm_role,
                "department_code": dept_code,
                "seats": body.seat_codes,
                "created_by_role": principal.org_role,
            },
        )
    )
    await db.commit()
    return {
        "id": user.id,
        "username": username,
        "email": user.email,
        "org_role": norm_role,
        "department_code": dept_code,
        "allowed_modules": resolved_mods,
        "default_module": default_mod,
        "must_reset_password": user.must_reset_password,
        "seats": body.seat_codes,
    }


@router.post("/users/{user_id}/role-change")
async def promote_or_demote_user(
    user_id: str,
    body: RoleChangeRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
):
    """Promote, demote, or transfer an employee's organizational role & profile (Admin > VP > HR)."""
    target = await db.scalar(
        select(User).where(
            User.tenant_id == principal.tenant_id,
            User.id == user_id,
            User.deleted_at.is_(None),
        )
    )
    if not target:
        raise HTTPException(status_code=404, detail="Target employee not found")

    try:
        new_role = normalize_org_role(body.new_org_role)
        actor_eff = assert_can_manage_target_role(
            actor_user_id=principal.user_id,
            actor_is_founder=principal.is_founder,
            actor_org_role=principal.org_role,
            actor_seats=principal.seats,
            target_user_id=target.id,
            target_is_founder=target.is_founder,
            target_current_role=target.org_role,
            new_org_role=new_role,
            target_seats=body.seat_codes,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    old_role = normalize_org_role(target.org_role, is_founder=target.is_founder)
    old_dept = target.department_code
    new_dept = (body.new_department_code or target.department_code or "MGT").strip().upper()
    if new_dept not in ALL_DEPARTMENT_CODES:
        raise HTTPException(status_code=422, detail=f"Invalid department_code '{new_dept}'")

    transition = classify_role_transition(old_role, new_role)
    explicit_mods = body.allowed_modules if body.allowed_modules is not None else []
    resolved_mods, default_mod = resolve_profile_modules(new_role, new_dept, explicit_mods)

    target.org_role = new_role
    target.department_code = new_dept
    target.job_title = (
        body.new_job_title.strip()
        if body.new_job_title and body.new_job_title.strip()
        else ORG_ROLE_HIERARCHY[new_role]["label"]
    )
    if body.new_experience_band and body.new_experience_band.strip():
        target.experience_band = body.new_experience_band.strip()
    if body.reporting_to_user_id is not None:
        target.reporting_to_user_id = body.reporting_to_user_id or None
    target.allowed_modules_json = resolved_mods

    updated_seats: list[str] = []
    if body.seat_codes is not None:
        await db.execute(
            delete(UserRole).where(
                UserRole.tenant_id == principal.tenant_id,
                UserRole.user_id == target.id,
                UserRole.delegated_to_user_id.is_(None),
            )
        )
        for seat_code in body.seat_codes:
            role_obj = await db.scalar(
                select(Role).where(Role.tenant_id == principal.tenant_id, Role.code == seat_code)
            )
            if role_obj:
                db.add(
                    UserRole(tenant_id=principal.tenant_id, user_id=target.id, role_id=role_obj.id)
                )
                updated_seats.append(seat_code)
    else:
        seat_rows = (
            await db.execute(
                select(Role.code)
                .join(UserRole, UserRole.role_id == Role.id)
                .where(UserRole.user_id == target.id)
            )
        ).scalars().all()
        updated_seats = [s for s in seat_rows if s]

    action_name = f"user_{transition}"
    db.add(
        Notification(
            tenant_id=principal.tenant_id,
            recipient_user_id=target.id,
            seat_code=updated_seats[0] if updated_seats else "H10",
            channel="in_app",
            title=f"Role {transition.replace('_', ' ').title()}: {target.full_name} ({old_role} -> {new_role})",
            body=f"Authorized by {principal.full_name} ({actor_eff.upper()}). Dept: {new_dept}. Reason: {body.reason}",
        )
    )
    db.add(
        AuditLog(
            tenant_id=principal.tenant_id,
            actor_type="user",
            actor_id=principal.user_id,
            action=action_name,
            resource_type="user",
            resource_id=target.id,
            metadata_json={
                "target_username": target.username,
                "target_name": target.full_name,
                "transition": transition,
                "old_role": old_role,
                "new_role": new_role,
                "old_department": old_dept,
                "new_department": new_dept,
                "new_job_title": target.job_title,
                "seats": updated_seats,
                "reason": body.reason,
                "actor_effective_role": actor_eff,
                "actor_name": principal.full_name,
            },
        )
    )
    await db.commit()
    return {
        "status": transition,
        "old_role": old_role,
        "new_role": new_role,
        "employee": _serialize_user_profile(target, updated_seats),
    }


@router.post("/users/{user_id}/reset-password")
async def admin_reset_user_password(
    user_id: str,
    body: AdminResetUserPasswordRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
):
    """Admin/VP/HR assigns a temporary password reset for an employee."""
    target = await db.scalar(
        select(User).where(
            User.tenant_id == principal.tenant_id,
            User.id == user_id,
            User.deleted_at.is_(None),
        )
    )
    if not target:
        raise HTTPException(status_code=404, detail="Target user not found")

    try:
        actor_eff = assert_can_manage_target_role(
            actor_user_id=principal.user_id,
            actor_is_founder=principal.is_founder,
            actor_org_role=principal.org_role,
            actor_seats=principal.seats,
            target_user_id=target.id,
            target_is_founder=target.is_founder,
            target_current_role=target.org_role,
            new_org_role=normalize_org_role(target.org_role, is_founder=target.is_founder),
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    target.password_hash = hash_password(body.temporary_password)
    target.must_reset_password = body.require_reset_on_login
    target.password_changed_at = datetime.now(timezone.utc)
    db.add(
        AuditLog(
            tenant_id=principal.tenant_id,
            actor_type="user",
            actor_id=principal.user_id,
            action="admin_password_reset",
            resource_type="user",
            resource_id=target.id,
            metadata_json={
                "target_username": target.username,
                "require_reset_on_login": body.require_reset_on_login,
                "actor_effective_role": actor_eff,
            },
        )
    )
    await db.commit()
    return {
        "status": "temporary_password_set",
        "user_id": target.id,
        "username": target.username,
        "must_reset_password": target.must_reset_password,
    }


@router.post("/users/{user_id}/status")
async def toggle_user_active_status(
    user_id: str,
    body: ToggleUserActiveRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("users:manage")),
    db: AsyncSession = Depends(get_db),
):
    """Activate or deactivate an employee login (Admin/VP/HR hierarchy enforced)."""
    target = await db.scalar(
        select(User).where(
            User.tenant_id == principal.tenant_id,
            User.id == user_id,
            User.deleted_at.is_(None),
        )
    )
    if not target:
        raise HTTPException(status_code=404, detail="Target user not found")

    try:
        assert_can_manage_target_role(
            actor_user_id=principal.user_id,
            actor_is_founder=principal.is_founder,
            actor_org_role=principal.org_role,
            actor_seats=principal.seats,
            target_user_id=target.id,
            target_is_founder=target.is_founder,
            target_current_role=target.org_role,
            new_org_role=normalize_org_role(target.org_role, is_founder=target.is_founder),
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

    target.is_active = body.is_active
    db.add(
        AuditLog(
            tenant_id=principal.tenant_id,
            actor_type="user",
            actor_id=principal.user_id,
            action="user_status_changed",
            resource_type="user",
            resource_id=target.id,
            metadata_json={"is_active": body.is_active, "reason": body.reason},
        )
    )
    await db.commit()
    return {"status": "updated", "user_id": target.id, "is_active": target.is_active}


@router.get("/role-history")
async def get_role_history(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    """Return promotion, demotion, onboarding, and password-reset audit events."""
    logs = (
        await db.scalars(
            select(AuditLog)
            .where(
                AuditLog.tenant_id == principal.tenant_id,
                AuditLog.action.in_(
                    [
                        "employee_created",
                        "user_promotion",
                        "user_demotion",
                        "user_role_update",
                        "seat_assigned",
                        "seat_delegated",
                        "user_password_reset",
                        "admin_password_reset",
                        "user_profile_updated",
                        "user_status_changed",
                    ]
                ),
            )
            .order_by(AuditLog.created_at.desc())
            .limit(60)
        )
    ).all()
    return {
        "events": [
            {
                "id": l.id,
                "action": l.action,
                "actor_id": l.actor_id,
                "resource_id": l.resource_id,
                "metadata": l.metadata_json,
                "created_at": l.created_at.isoformat() if l.created_at else None,
            }
            for l in logs
        ]
    }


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
    try:
        assert_can_manage_target_role(
            actor_user_id=principal.user_id,
            actor_is_founder=principal.is_founder,
            actor_org_role=principal.org_role,
            actor_seats=principal.seats,
            target_user_id=user.id,
            target_is_founder=user.is_founder,
            target_current_role=user.org_role,
            new_org_role=normalize_org_role(user.org_role, is_founder=user.is_founder),
            target_seats=[body.seat_code],
        )
    except PermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc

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
