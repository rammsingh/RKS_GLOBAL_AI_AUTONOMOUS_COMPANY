"""Sales CRM, Quotations, Rate Cards, Service Catalog, AI Products, and OPC Compliance APIs."""

from datetime import datetime, timezone
import uuid

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.schemas import CreateQuotationRequest
from backend.approvals.service import assert_approved_at_execution, create_approval_request
from backend.core.database import get_db
from backend.models.business import BusinessLead, Campaign, Customer, Project, Proposal
from backend.models.commercial import (
    CorporateComplianceItem,
    Product,
    Quotation,
    QuotationVersion,
    RateCard,
    ServiceCatalogItem,
)
from backend.models.governance import AuditLog
from backend.models.operations import Candidate, Invoice, JobOpening, SupportTicket
from backend.models.workforce import Agent
from backend.integrations.media_studio_adapter import MediaStudioAdapter
from backend.orchestration.document_extractor import MAX_UPLOAD_BYTES, extract_document_text
from backend.security.rbac import AuthenticatedPrincipal, require_permission, require_seats
from backend.services.quotation_pdf import render_quotation_pdf
from backend.workflows.department_workflows import (
    ingest_knowledge_document,
    run_client_onboarding_workflow,
    run_daily_executive_digest,
    run_invoice_gst_workflow,
    run_marketing_content_workflow,
    run_payment_followup_workflow,
    run_recruitment_screening_workflow,
    run_support_ticket_workflow,
    search_knowledge_chunks,
)
from backend.workflows.sales_to_quotation import (
    CURRENCY_TO_INR,
    REGION_COMMERCIAL_PROFILES,
    resolve_region_commercial_profile,
)

router = APIRouter(prefix="/api/v1", tags=["CRM, Quotations, Products & OPC Governance"])


@router.get("/crm/leads")
async def list_leads(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    leads = (
        await db.scalars(
            select(BusinessLead)
            .where(BusinessLead.tenant_id == principal.tenant_id, BusinessLead.deleted_at.is_(None))
            .order_by(BusinessLead.created_at.desc())
            .limit(100)
        )
    ).all()
    return {
        "total": len(leads),
        "leads": [
            {
                "id": l.id,
                "company_name": l.company_name,
                "industry": l.industry,
                "country": l.country,
                "contact_name": l.contact_name,
                "contact_email": l.contact_email,
                "icp_score": l.icp_score,
                "qualification_status": l.qualification_status,
                "estimated_value_inr": l.estimated_value_inr,
                "owner_agent_code": l.owner_agent_code,
            }
            for l in leads
        ],
    }


@router.get("/proposals")
async def list_proposals(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    props = (
        await db.scalars(
            select(Proposal)
            .where(Proposal.tenant_id == principal.tenant_id, Proposal.deleted_at.is_(None))
            .order_by(Proposal.created_at.desc())
            .limit(100)
        )
    ).all()
    return {
        "total": len(props),
        "proposals": [
            {
                "id": p.id,
                "title": p.title,
                "amount_inr": p.amount_inr,
                "currency": p.currency,
                "status": p.status,
                "approval_id": p.approval_id,
            }
            for p in props
        ],
    }


@router.get("/quotations")
async def list_quotations(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    quotes = (
        await db.scalars(
            select(Quotation)
            .where(Quotation.tenant_id == principal.tenant_id, Quotation.deleted_at.is_(None))
            .order_by(Quotation.created_at.desc())
            .limit(100)
        )
    ).all()
    return {
        "total": len(quotes),
        "quotations": [
            {
                "id": q.id,
                "quote_number": q.quote_number,
                "title": q.title,
                "currency": q.currency,
                "estimated_hours": q.estimated_hours,
                "one_time_fee_inr": q.one_time_fee_inr,
                "monthly_recurring_inr": q.monthly_recurring_inr,
                "discount_pct": q.discount_pct,
                "tax_amount_inr": q.tax_amount_inr,
                "total_inr": q.total_inr,
                "status": q.status,
                "approval_id": q.approval_id,
                "current_version": q.current_version,
            }
            for q in quotes
        ],
    }


@router.post("/quotations", status_code=status.HTTP_201_CREATED)
async def create_quotation(
    body: CreateQuotationRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    fx = CURRENCY_TO_INR.get(body.currency, 1.0)
    region_profile = resolve_region_commercial_profile(
        country=REGION_COMMERCIAL_PROFILES.get(body.region_code or "IN", {}).get("country_name", "India"),
        region_code=body.region_code,
        currency=body.currency,
        tax_id_ref=body.tax_id_ref,
    ) if body.region_code else None
    effective_tax_rate = region_profile["tax_rate_pct"] if region_profile else body.tax_rate_pct
    one_time = round(body.estimated_hours * body.hourly_rate_inr * fx, 2)
    mrc_inr = round(body.monthly_recurring_inr * fx, 2)
    subtotal = (one_time + mrc_inr) * (1.0 - body.discount_pct / 100.0)
    tax = round(subtotal * (effective_tax_rate / 100.0), 2)
    total = round(subtotal + tax, 2)
    quote_number = f"RKS-Q-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:5].upper()}"

    line_items = [
        {"item": body.title, "hours": body.estimated_hours, "hourly_rate_inr": body.hourly_rate_inr * fx, "amount_inr": one_time},
        {"item": "Monthly Recurring Support", "hours": 0, "amount_inr": mrc_inr},
    ]
    if region_profile:
        line_items.append({"region_profile": region_profile})

    quotation = Quotation(
        tenant_id=principal.tenant_id,
        quote_number=quote_number,
        lead_id=body.lead_id,
        customer_id=body.customer_id,
        title=body.title,
        currency=body.currency,
        estimated_hours=body.estimated_hours,
        one_time_fee_inr=one_time,
        monthly_recurring_inr=mrc_inr,
        discount_pct=body.discount_pct,
        tax_rate_pct=effective_tax_rate,
        tax_amount_inr=tax,
        total_inr=total,
        status="pending_approval" if body.submit_for_approval else "draft",
        current_version=1,
        line_items_json=line_items,
    )
    db.add(quotation)
    await db.flush()
    db.add(
        QuotationVersion(
            quotation_id=quotation.id,
            version=1,
            snapshot_json={"quote_number": quote_number, "total_inr": total, "tax_inr": tax},
            created_by=principal.user_id,
        )
    )
    if body.submit_for_approval:
        sal011 = await db.scalar(
            select(Agent).where(Agent.tenant_id == principal.tenant_id, Agent.agent_code == "SAL-011")
        )
        if sal011:
            app = await create_approval_request(
                db=db,
                tenant_id=principal.tenant_id,
                requesting_agent=sal011,
                requested_action=f"Approve Quotation {quote_number} (₹{total:,.2f})",
                action_category="discount_approval" if body.discount_pct > 0 else "quotation_commitment",
                business_reason="Commercial quotation pricing & commitment approval.",
                supporting_data={"quotation_id": quotation.id, "quote_number": quote_number, "total_inr": total},
            )
            quotation.approval_id = app.id
    await db.commit()
    return {
        "id": quotation.id,
        "quote_number": quote_number,
        "total_inr": total,
        "status": quotation.status,
        "approval_id": quotation.approval_id,
    }


@router.get("/quotations/{quotation_id}/versions")
async def list_quotation_versions(
    quotation_id: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    quotation = await db.get(Quotation, quotation_id)
    if not quotation or quotation.tenant_id != principal.tenant_id:
        raise HTTPException(status_code=404, detail="Quotation not found")
    versions = (
        await db.scalars(
            select(QuotationVersion)
            .where(QuotationVersion.quotation_id == quotation_id)
            .order_by(QuotationVersion.version.desc())
        )
    ).all()
    return {
        "quotation_id": quotation_id,
        "versions": [
            {
                "version": v.version,
                "snapshot": v.snapshot_json,
                "created_by": v.created_by,
                "created_at": v.created_at.isoformat(),
            }
            for v in versions
        ],
    }


@router.post("/quotations/{quotation_id}/revise")
async def revise_quotation(
    quotation_id: str,
    discount_pct: float = 0.0,
    estimated_hours: int | None = None,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    quotation = await db.get(Quotation, quotation_id)
    if not quotation or quotation.tenant_id != principal.tenant_id:
        raise HTTPException(status_code=404, detail="Quotation not found")
    if estimated_hours is not None and estimated_hours > 0:
        ratio = estimated_hours / max(1, quotation.estimated_hours)
        quotation.one_time_fee_inr = round(quotation.one_time_fee_inr * ratio, 2)
        quotation.estimated_hours = estimated_hours
    quotation.discount_pct = max(0.0, min(discount_pct, 50.0))
    subtotal = (quotation.one_time_fee_inr + quotation.monthly_recurring_inr) * (
        1.0 - quotation.discount_pct / 100.0
    )
    quotation.tax_amount_inr = round(subtotal * (quotation.tax_rate_pct / 100.0), 2)
    quotation.total_inr = round(subtotal + quotation.tax_amount_inr, 2)
    quotation.current_version += 1
    quotation.status = "pending_approval"

    sal011 = await db.scalar(
        select(Agent).where(Agent.tenant_id == principal.tenant_id, Agent.agent_code == "SAL-011")
    )
    if sal011:
        app = await create_approval_request(
            db=db,
            tenant_id=principal.tenant_id,
            requesting_agent=sal011,
            requested_action=f"Approve Revised Quotation {quotation.quote_number} v{quotation.current_version} (₹{quotation.total_inr:,.2f})",
            action_category="discount_approval" if quotation.discount_pct > 0 else "quotation_commitment",
            business_reason="Quotation revision requires fresh human sign-off.",
            supporting_data={"quotation_id": quotation.id, "version": quotation.current_version, "total_inr": quotation.total_inr},
        )
        quotation.approval_id = app.id

    db.add(
        QuotationVersion(
            quotation_id=quotation.id,
            version=quotation.current_version,
            snapshot_json={
                "quote_number": quotation.quote_number,
                "total_inr": quotation.total_inr,
                "tax_inr": quotation.tax_amount_inr,
                "discount_pct": quotation.discount_pct,
            },
            created_by=principal.user_id,
        )
    )
    await db.commit()
    return {
        "id": quotation.id,
        "current_version": quotation.current_version,
        "total_inr": quotation.total_inr,
        "approval_id": quotation.approval_id,
    }


@router.get("/quotations/{quotation_id}/pdf")
async def download_quotation_pdf(
    quotation_id: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    quotation = await db.get(Quotation, quotation_id)
    if not quotation or quotation.tenant_id != principal.tenant_id:
        raise HTTPException(status_code=404, detail="Quotation not found")
    pdf_bytes = render_quotation_pdf(
        {
            "quote_number": quotation.quote_number,
            "current_version": quotation.current_version,
            "title": quotation.title,
            "status": quotation.status,
            "currency": quotation.currency,
            "estimated_hours": quotation.estimated_hours,
            "one_time_fee_inr": quotation.one_time_fee_inr,
            "monthly_recurring_inr": quotation.monthly_recurring_inr,
            "discount_pct": quotation.discount_pct,
            "tax_rate_pct": quotation.tax_rate_pct,
            "tax_amount_inr": quotation.tax_amount_inr,
            "total_inr": quotation.total_inr,
            "line_items": quotation.line_items_json,
        }
    )
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{quotation.quote_number}_v{quotation.current_version}.pdf"'
        },
    )


@router.get("/catalog")
async def list_service_catalog(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    services = (
        await db.scalars(
            select(ServiceCatalogItem).where(ServiceCatalogItem.tenant_id == principal.tenant_id)
        )
    ).all()
    rates = (
        await db.scalars(select(RateCard).where(RateCard.tenant_id == principal.tenant_id))
    ).all()
    return {
        "services": [
            {
                "code": s.code,
                "vertical": s.vertical,
                "name": s.name,
                "delivery_model": s.delivery_model,
                "base_price_inr": s.base_price_inr,
            }
            for s in services
        ],
        "rate_cards": [
            {
                "code": r.code,
                "role_title": r.role_title,
                "vertical": r.vertical,
                "hourly_rate_inr": r.hourly_rate_inr,
                "hourly_rate_usd": r.hourly_rate_usd,
                "monthly_retainer_inr": r.monthly_retainer_inr,
            }
            for r in rates
        ],
    }


@router.get("/catalog/region-profiles")
async def list_region_commercial_profiles(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import func as sa_func

    day_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    used_today = int(
        await db.scalar(
            select(sa_func.count(AuditLog.id)).where(
                AuditLog.tenant_id == principal.tenant_id,
                AuditLog.action == "approved_quotation_outreach_executed",
                AuditLog.created_at >= day_start,
            )
        )
        or 0
    )
    return {
        "fx_to_inr": CURRENCY_TO_INR,
        "outreach_executed_today": used_today,
        "profiles": list(REGION_COMMERCIAL_PROFILES.values()),
    }


@router.get("/products")
async def list_products(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    prods = (
        await db.scalars(select(Product).where(Product.tenant_id == principal.tenant_id))
    ).all()
    return {
        "products": [
            {
                "code": p.code,
                "name": p.name,
                "category": p.category,
                "integration_mode": p.integration_mode,
                "pricing_model": p.pricing_model,
                "status": p.status,
                "boundary_schema": p.boundary_schema,
            }
            for p in prods
        ]
    }


@router.get("/opc-compliance")
async def list_opc_compliance(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    items = (
        await db.scalars(
            select(CorporateComplianceItem)
            .where(CorporateComplianceItem.tenant_id == principal.tenant_id)
            .order_by(CorporateComplianceItem.code)
        )
    ).all()
    return {
        "items": [
            {
                "code": i.code,
                "workstream": i.workstream,
                "title": i.title,
                "authority": i.authority,
                "status": i.status,
                "requires_founder_signoff": i.requires_founder_signoff,
                "notes": i.notes,
            }
            for i in items
        ]
    }


@router.get("/support/tickets")
async def list_support_tickets(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(SupportTicket)
            .where(SupportTicket.tenant_id == principal.tenant_id, SupportTicket.deleted_at.is_(None))
            .order_by(SupportTicket.created_at.desc())
            .limit(100)
        )
    ).all()
    return {
        "tickets": [
            {
                "id": t.id,
                "channel": t.channel,
                "requester_name": t.requester_name,
                "subject": t.subject,
                "category": t.category,
                "priority": t.priority,
                "status": t.status,
                "assigned_agent_code": t.assigned_agent_code,
            }
            for t in rows
        ]
    }


@router.post("/support/tickets")
async def create_support_ticket(
    requester_name: str,
    requester_contact: str,
    channel: str,
    subject: str,
    description: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await run_support_ticket_workflow(
            db, principal.tenant_id, requester_name, requester_contact, channel, subject, description
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.get("/finance/invoices")
async def list_invoices(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(Invoice)
            .where(Invoice.tenant_id == principal.tenant_id, Invoice.deleted_at.is_(None))
            .order_by(Invoice.created_at.desc())
            .limit(100)
        )
    ).all()
    return {
        "invoices": [
            {
                "id": i.id,
                "invoice_number": i.invoice_number,
                "subtotal_inr": i.subtotal_inr,
                "gst_amount_inr": i.gst_amount_inr,
                "total_inr": i.total_inr,
                "status": i.status,
                "approval_id": i.approval_id,
            }
            for i in rows
        ]
    }


@router.post("/finance/invoices")
async def create_gst_invoice(
    subtotal_inr: float,
    gst_rate_pct: float = 18.0,
    quotation_id: str | None = None,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await run_invoice_gst_workflow(
            db, principal.tenant_id, subtotal_inr, gst_rate_pct, quotation_id=quotation_id
        )
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.post("/finance/invoices/{invoice_id}/verify-and-issue")
async def verify_and_issue_invoice(
    invoice_id: str,
    approval_id: str,
    principal: AuthenticatedPrincipal = Depends(require_seats(["H01", "H08"])),
    db: AsyncSession = Depends(get_db),
):
    """Verify GST/invoice calculation via HITL statutory_filing approval and mark invoice issued."""
    try:
        app = await assert_approved_at_execution(db, approval_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    invoice = await db.scalar(
        select(Invoice).where(Invoice.tenant_id == principal.tenant_id, Invoice.id == invoice_id, Invoice.deleted_at.is_(None))
    )
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if app.tenant_id != principal.tenant_id or app.action_category != "statutory_filing" or (invoice.approval_id and app.id != invoice.approval_id):
        raise HTTPException(status_code=403, detail="Approval record does not authorize this invoice")
    invoice.status = "issued"
    app.status = "executed"
    db.add(AuditLog(tenant_id=principal.tenant_id, actor_type="user", actor_id=principal.user_id, action="invoice_verified_and_issued", resource_type="invoice", resource_id=invoice.id, metadata_json={"invoice_number": invoice.invoice_number}))
    await db.commit()
    return {"id": invoice.id, "invoice_number": invoice.invoice_number, "status": invoice.status}


@router.post("/finance/invoices/{invoice_id}/record-payment")
async def record_invoice_payment(
    invoice_id: str,
    payment_ref: str = "NEFT-SETTLED",
    principal: AuthenticatedPrincipal = Depends(require_seats(["H01", "H08"])),
    db: AsyncSession = Depends(get_db),
):
    """Record cash collection against an issued/overdue GST invoice."""
    invoice = await db.scalar(
        select(Invoice).where(Invoice.tenant_id == principal.tenant_id, Invoice.id == invoice_id, Invoice.deleted_at.is_(None))
    )
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if invoice.status not in {"issued", "overdue"}:
        raise HTTPException(status_code=403, detail="Invoice must be verified and issued before recording payment")
    invoice.status = "paid"
    db.add(AuditLog(tenant_id=principal.tenant_id, actor_type="user", actor_id=principal.user_id, action="invoice_payment_recorded", resource_type="invoice", resource_id=invoice.id, metadata_json={"invoice_number": invoice.invoice_number, "payment_ref": payment_ref, "amount_inr": invoice.total_inr}))
    await db.commit()
    return {"id": invoice.id, "invoice_number": invoice.invoice_number, "status": invoice.status, "paid_amount_inr": invoice.total_inr}


@router.post("/finance/invoices/{invoice_id}/follow-up")
async def trigger_invoice_followup(
    invoice_id: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await run_payment_followup_workflow(db, principal.tenant_id, invoice_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/hr/overview")
async def hr_overview(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    jobs = (
        await db.scalars(
            select(JobOpening).where(JobOpening.tenant_id == principal.tenant_id, JobOpening.deleted_at.is_(None))
        )
    ).all()
    cands = (
        await db.scalars(
            select(Candidate).where(Candidate.tenant_id == principal.tenant_id, Candidate.deleted_at.is_(None))
        )
    ).all()
    return {
        "job_openings": [{"id": j.id, "title": j.title, "department_code": j.department_code, "status": j.status} for j in jobs],
        "candidates": [{"id": c.id, "full_name": c.full_name, "score": c.score, "stage": c.stage} for c in cands],
    }


@router.post("/knowledge/ingest")
async def ingest_kb(
    title: str,
    content: str,
    trust_level: str = "verified_internal",
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    if len(content.encode("utf-8")) > 2 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Document payload exceeds 2 MB limit")
    if trust_level not in {"verified_internal", "untrusted_external"}:
        raise HTTPException(status_code=400, detail="Invalid trust_level")
    return await ingest_knowledge_document(db, principal.tenant_id, title, content, trust_level=trust_level)


@router.post("/knowledge/upload")
async def upload_kb_document(
    file: UploadFile = File(...),
    title: str = Form(default=""),
    trust_level: str = Form(default="untrusted_external"),
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    if trust_level not in {"verified_internal", "untrusted_external"}:
        raise HTTPException(status_code=400, detail="Invalid trust_level")
    raw_bytes = await file.read(MAX_UPLOAD_BYTES + 1)
    filename = file.filename or "document.txt"
    try:
        extracted = extract_document_text(filename=filename, raw_bytes=raw_bytes, trust_level=trust_level)
    except OverflowError as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    doc_title = title.strip() or filename
    res = await ingest_knowledge_document(
        db=db,
        tenant_id=principal.tenant_id,
        title=doc_title,
        content=extracted["text"],
        source_type=f"file_upload_{extracted['extension'].lstrip('.')}",
        trust_level=trust_level,
    )
    return {
        **res,
        "filename": filename,
        "extracted_chars": extracted["extracted_chars"],
        "extractor_used": extracted["extractor_used"],
    }


@router.get("/knowledge/search")
async def search_kb(
    q: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    return {"results": await search_knowledge_chunks(db, principal.tenant_id, q)}


@router.get("/reports/executive-digest")
async def executive_digest(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    return await run_daily_executive_digest(db, principal.tenant_id)


@router.get("/integrations/media-studio/status")
async def media_studio_status(
    _principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
):
    adapter = MediaStudioAdapter()
    return await adapter.get_status()


@router.get("/customers")
async def list_customers(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(Customer).where(Customer.tenant_id == principal.tenant_id, Customer.deleted_at.is_(None))
        )
    ).all()
    return {
        "customers": [
            {
                "id": c.id,
                "company_name": c.company_name,
                "primary_contact": c.primary_contact,
                "billing_email": c.billing_email,
                "country": c.country,
                "status": c.status,
            }
            for c in rows
        ]
    }


@router.post("/workflows/client-onboarding")
async def trigger_client_onboarding(
    company_name: str,
    primary_contact: str,
    billing_email: str,
    country: str = "India",
    project_name: str = "AI & Data Implementation",
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    return await run_client_onboarding_workflow(
        db, principal.tenant_id, company_name, primary_contact, billing_email, country, project_name
    )


@router.get("/projects")
async def list_projects(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(Project).where(Project.tenant_id == principal.tenant_id, Project.deleted_at.is_(None))
        )
    ).all()
    return {
        "projects": [
            {
                "id": p.id,
                "name": p.name,
                "department_code": p.department_code,
                "status": p.status,
                "progress_pct": p.progress_pct,
                "scope_summary": p.scope_summary,
            }
            for p in rows
        ]
    }


@router.post("/projects")
async def create_project(
    name: str,
    department_code: str = "DEV",
    scope_summary: str = "",
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    proj = Project(
        tenant_id=principal.tenant_id,
        name=name,
        department_code=department_code.upper(),
        scope_summary=scope_summary,
        status="active",
        progress_pct=0,
    )
    db.add(proj)
    await db.commit()
    return {"id": proj.id, "name": proj.name, "department_code": proj.department_code}


@router.get("/campaigns")
async def list_campaigns(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(Campaign).where(Campaign.tenant_id == principal.tenant_id, Campaign.deleted_at.is_(None))
        )
    ).all()
    return {
        "campaigns": [
            {
                "id": c.id,
                "name": c.name,
                "channel": c.channel,
                "status": c.status,
                "content_draft": c.content_draft,
            }
            for c in rows
        ]
    }


@router.post("/workflows/marketing-content")
async def trigger_marketing_content(
    campaign_name: str = Query(..., min_length=2, max_length=200),
    channel: str = Query(..., min_length=2, max_length=60),
    topic: str = Query(..., min_length=2, max_length=500),
    skill_code: str = "SKL-MARKETING",
    region_code: str = Query(default="IN", pattern=r"^(IN|AE|US)$"),
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    if not campaign_name.strip() or not topic.strip():
        raise HTTPException(status_code=422, detail="Campaign name and topic must not be blank")
    try:
        return await run_marketing_content_workflow(
            db,
            principal.tenant_id,
            campaign_name.strip(),
            channel.strip(),
            topic.strip(),
            skill_code=skill_code,
            region_code=region_code,
        )
    except PermissionError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=403 if "disabled" in str(exc).lower() else 400, detail=str(exc)) from exc


@router.post("/workflows/media-storyboard")
async def generate_media_storyboard(
    topic: str = Query(..., min_length=2, max_length=300),
    channel: str = Query(default="instagram_reels", min_length=2, max_length=60),
    duration_seconds: int = Query(default=30, ge=15, le=180),
    offer_code: str = Query(default="OFFER-05", max_length=32),
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    """Prepare shot-by-shot storyboard brief for independent RKS AI Media Studio 2.0 + HITL gate."""
    mkt009 = await db.scalar(
        select(Agent).where(Agent.tenant_id == principal.tenant_id, Agent.agent_code == "MKT-009")
    )
    if not mkt009:
        raise HTTPException(status_code=404, detail="MKT-009 Video Production Coordinator not seeded")

    storyboard = MediaStudioAdapter.build_multi_shot_storyboard(
        topic=topic.strip(), channel=channel.strip(), duration_seconds=duration_seconds, offer_code=offer_code
    )
    approval = await create_approval_request(
        db=db,
        tenant_id=principal.tenant_id,
        requesting_agent=mkt009,
        requested_action=f"Render Video Storyboard in RKS Media Studio 2.0: {storyboard['topic'][:80]}",
        action_category="social_publish",
        business_reason="Video storyboard generation & external Media Studio render dispatch require HITL approval.",
        supporting_data=storyboard,
    )
    await db.commit()
    return {"storyboard": storyboard, "approval_id": approval.id, "status": "pending_approval"}


@router.post("/workflows/recruitment")
async def trigger_recruitment_workflow(
    job_title: str,
    department_code: str,
    candidate_name: str,
    candidate_email: str,
    resume_text: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    return await run_recruitment_screening_workflow(
        db, principal.tenant_id, job_title, department_code, candidate_name, candidate_email, resume_text
    )
