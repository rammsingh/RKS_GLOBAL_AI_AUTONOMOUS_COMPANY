"""End-to-end Hiring -> Interview Scorecard -> Human Panel Decision -> Versioned Offer -> Onboarding pipeline."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.approvals.service import assert_approved_at_execution, create_approval_request
from backend.models.admin_hr import AdmOfferLetter, AdmOfferLetterVersion
from backend.models.governance import AuditLog, Notification
from backend.models.identity import Role, User, UserRole
from backend.models.operations import Candidate, JobOpening
from backend.models.workforce import Agent
from backend.security.auth import hash_password
from backend.security.org_hierarchy import (
    ALL_DEPARTMENT_CODES,
    ORG_ROLE_HIERARCHY,
    assert_can_manage_target_role,
    normalize_org_role,
    resolve_profile_modules,
    sanitize_username,
)


async def submit_interview_scorecard(
    db: AsyncSession,
    *,
    tenant_id: str,
    candidate_id: str,
    submitted_by_user_id: str,
    submitted_by_name: str,
    technical_score: int,
    communication_score: int,
    ai_leverage_score: int,
    recommended_role: str,
    recommended_department: str,
    recommended_ctc_inr: float,
    interviewer_notes: str,
) -> dict[str, Any]:
    """Record structured interview scorecard and queue ONE human panel HITL approval (no duplicate AI sign-off)."""
    cand = await db.get(Candidate, candidate_id)
    if not cand or cand.tenant_id != tenant_id or cand.deleted_at is not None:
        raise ValueError("Candidate not found")

    hr005 = await db.scalar(
        select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == "HR-005")
    )
    if not hr005:
        raise RuntimeError("HR-005 agent not seeded")

    norm_role = normalize_org_role(recommended_role)
    dept = (recommended_department or "DEV").strip().upper()
    if dept not in ALL_DEPARTMENT_CODES:
        raise ValueError(f"Invalid recommended_department '{dept}'")

    weighted = round(technical_score * 0.5 + communication_score * 0.25 + ai_leverage_score * 0.25, 2)
    notes = dict(cand.screening_notes_json or {})
    cards = list(notes.get("interview_scorecards") or [])
    scorecard = {
        "round": len(cards) + 1,
        "interviewer_user_id": submitted_by_user_id,
        "interviewer_name": submitted_by_name,
        "technical_score": technical_score,
        "communication_score": communication_score,
        "ai_leverage_score": ai_leverage_score,
        "weighted_score": weighted,
        "recommended_role": norm_role,
        "recommended_department": dept,
        "recommended_ctc_inr": recommended_ctc_inr,
        "notes": interviewer_notes.strip(),
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }
    cards.append(scorecard)
    notes["interview_scorecards"] = cards
    cand.screening_notes_json = notes
    cand.score = int(round(weighted))
    cand.stage = "interview_evaluated"

    app = await create_approval_request(
        db=db,
        tenant_id=tenant_id,
        requesting_agent=hr005,
        requested_action=f"Panel Decision for {cand.full_name} ({norm_role} / {dept}, Weighted {weighted}/100)",
        action_category="hr_panel_decision",
        business_reason="Hiring decisions and compensation recommendations require Human Panel (H10/H01) approval.",
        supporting_data={
            "candidate_id": cand.id,
            "job_opening_id": cand.job_opening_id,
            "weighted_score": weighted,
            "recommended_role": norm_role,
            "recommended_department": dept,
            "recommended_ctc_inr": recommended_ctc_inr,
        },
        estimated_cost_inr=0.0,
    )
    notes["panel_approval_id"] = app.id
    cand.screening_notes_json = notes

    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="user",
            actor_id=submitted_by_user_id,
            action="hr_interview_scorecard_recorded",
            resource_type="candidate",
            resource_id=cand.id,
            metadata_json={"round": scorecard["round"], "weighted_score": weighted, "approval_id": app.id},
        )
    )
    await db.commit()
    return {
        "candidate_id": cand.id,
        "stage": cand.stage,
        "weighted_score": weighted,
        "scorecard": scorecard,
        "panel_approval_id": app.id,
    }


async def finalize_human_panel_decision(
    db: AsyncSession,
    *,
    tenant_id: str,
    candidate_id: str,
    approval_id: str,
    decision: str,
    decided_by_user_id: str,
    designation: str,
    annual_ctc_inr: float,
    joining_date: str,
    employment_terms: str,
) -> dict[str, Any]:
    """Execute Human Panel decision ONLY after backend verifies hr_panel_decision HITL approval."""
    app = await assert_approved_at_execution(db, approval_id)
    cand = await db.get(Candidate, candidate_id)
    if not cand or cand.tenant_id != tenant_id or cand.deleted_at is not None:
        raise ValueError("Candidate not found")

    sup_data = app.supporting_data_json or {}
    if (
        app.tenant_id != tenant_id
        or app.action_category != "hr_panel_decision"
        or (sup_data.get("candidate_id") and sup_data.get("candidate_id") != candidate_id)
    ):
        raise PermissionError("Approval record does not authorize this candidate panel decision.")

    offer_id = None
    offer_approval_id = None
    if decision == "hire":
        hr007 = await db.scalar(
            select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == "HR-007")
        )
        if not hr007:
            raise RuntimeError("HR-007 agent not seeded")
        cand.stage = "panel_approved_hire"
        letter_body = (
            f"RKS GLOBAL AI CONSULTING PVT. LTD. — OFFER OF EMPLOYMENT\n"
            f"Candidate: {cand.full_name} ({cand.email})\n"
            f"Designation: {designation}\n"
            f"Compensation (Annual CTC): INR {annual_ctc_inr:,.2f}\n"
            f"Joining Date: {joining_date}\n\n"
            f"Terms:\n{employment_terms}"
        )
        offer = AdmOfferLetter(
            tenant_id=tenant_id,
            candidate_id=cand.id,
            job_opening_id=cand.job_opening_id,
            candidate_name=cand.full_name,
            candidate_email=cand.email,
            designation=designation,
            annual_ctc_inr=annual_ctc_inr,
            joining_date=joining_date,
            employment_terms=employment_terms,
            letter_body=letter_body,
            version=1,
            status="pending_approval",
        )
        db.add(offer)
        await db.flush()
        db.add(
            AdmOfferLetterVersion(
                offer_letter_id=offer.id,
                version=1,
                snapshot_json={
                    "designation": designation,
                    "annual_ctc_inr": annual_ctc_inr,
                    "joining_date": joining_date,
                    "panel_approval_id": approval_id,
                },
                created_by=decided_by_user_id,
            )
        )
        offer_app = await create_approval_request(
            db=db,
            tenant_id=tenant_id,
            requesting_agent=hr007,
            requested_action=f"Issue Panel-Approved Offer to {cand.full_name} ({designation}, ₹{annual_ctc_inr:,.2f})",
            action_category="offer_letter_issue",
            business_reason="Human Panel approved hire; issuing offer requires HR/Founder approval.",
            supporting_data={"offer_letter_id": offer.id, "candidate_id": cand.id, "annual_ctc_inr": annual_ctc_inr},
        )
        offer.approval_id = offer_app.id
        offer_id = offer.id
        offer_approval_id = offer_app.id
    elif decision == "hold":
        cand.stage = "panel_hold"
    else:
        cand.stage = "panel_rejected"

    app.status = "executed"
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="user",
            actor_id=decided_by_user_id,
            action=f"hr_panel_decision_{decision}",
            resource_type="candidate",
            resource_id=cand.id,
            metadata_json={"approval_id": approval_id, "offer_letter_id": offer_id},
        )
    )
    await db.commit()
    return {
        "candidate_id": cand.id,
        "stage": cand.stage,
        "decision": decision,
        "offer_letter_id": offer_id,
        "offer_approval_id": offer_approval_id,
    }


async def onboard_issued_offer_to_user(
    db: AsyncSession,
    *,
    tenant_id: str,
    offer_id: str,
    actor_user_id: str,
    actor_is_founder: bool,
    actor_org_role: str,
    actor_seats: list[str],
    username: str | None,
    temporary_password: str,
    org_role: str,
    department_code: str,
    experience_band: str,
    seat_codes: list[str],
) -> dict[str, Any]:
    """Convert an ISSUED offer letter into an active multi-user login & onboarded candidate."""
    offer = await db.get(AdmOfferLetter, offer_id)
    if not offer or offer.tenant_id != tenant_id or offer.deleted_at is not None:
        raise ValueError("Offer letter not found")
    if offer.status != "issued":
        raise PermissionError(
            f"Offer letter status is '{offer.status}'; human HITL issuance ('issued') is required before onboarding."
        )

    clean_username = sanitize_username(username, offer.candidate_email)
    norm_role = normalize_org_role(org_role)
    dept = (department_code or "DEV").strip().upper()
    if dept not in ALL_DEPARTMENT_CODES:
        raise ValueError(f"Invalid department_code '{dept}'")

    assert_can_manage_target_role(
        actor_user_id=actor_user_id,
        actor_is_founder=actor_is_founder,
        actor_org_role=actor_org_role,
        actor_seats=actor_seats,
        target_user_id=None,
        target_is_founder=False,
        target_current_role=None,
        new_org_role=norm_role,
        target_seats=seat_codes,
    )

    exists_email = await db.scalar(
        select(User).where(
            User.tenant_id == tenant_id,
            func.lower(User.email) == offer.candidate_email.strip().lower(),
        )
    )
    if exists_email:
        raise ValueError("An employee user with this candidate email already exists.")
    exists_username = await db.scalar(
        select(User).where(
            User.tenant_id == tenant_id,
            func.lower(User.username) == clean_username.lower(),
        )
    )
    if exists_username:
        raise ValueError(f"User ID '{clean_username}' already exists.")

    resolved_mods, default_mod = resolve_profile_modules(norm_role, dept, [])
    new_user = User(
        tenant_id=tenant_id,
        username=clean_username,
        email=offer.candidate_email.strip().lower(),
        full_name=offer.candidate_name,
        password_hash=hash_password(temporary_password),
        is_active=True,
        is_founder=False,
        org_role=norm_role,
        job_title=offer.designation or ORG_ROLE_HIERARCHY[norm_role]["label"],
        department_code=dept,
        experience_band=experience_band or "2 yr",
        profile_summary=f"Onboarded via Offer Letter v{offer.version} ({offer.designation}).",
        skills_json=[],
        allowed_modules_json=resolved_mods,
        must_reset_password=True,
        reporting_to_user_id=actor_user_id,
    )
    db.add(new_user)
    await db.flush()

    for sc in seat_codes:
        role = await db.scalar(select(Role).where(Role.tenant_id == tenant_id, Role.code == sc))
        if role:
            db.add(UserRole(tenant_id=tenant_id, user_id=new_user.id, role_id=role.id))

    if offer.candidate_id:
        cand = await db.get(Candidate, offer.candidate_id)
        if cand and cand.tenant_id == tenant_id:
            cand.stage = "onboarded"

    db.add(
        Notification(
            tenant_id=tenant_id,
            recipient_user_id=new_user.id,
            seat_code="H10",
            channel="in_app",
            title=f"Employee Onboarded from Issued Offer: {offer.candidate_name} (@{clean_username})",
            body=f"Role: {norm_role} | Dept: {dept} | Designation: {offer.designation} | First-login reset required.",
        )
    )
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="user",
            actor_id=actor_user_id,
            action="hr_offer_onboarded_to_user",
            resource_type="adm_offer_letter",
            resource_id=offer.id,
            metadata_json={"new_user_id": new_user.id, "username": clean_username, "org_role": norm_role, "dept": dept},
        )
    )
    await db.commit()
    return {
        "status": "onboarded",
        "offer_id": offer.id,
        "candidate_id": offer.candidate_id,
        "user_id": new_user.id,
        "username": clean_username,
        "org_role": norm_role,
        "department_code": dept,
        "default_module": default_mod,
        "must_reset_password": True,
        "seats": seat_codes,
    }
