"""50-Crore Revenue Command Center, Contracts, Delivery Milestones, Missions, Memory & Performance APIs."""

from datetime import datetime, timezone
from typing import Any
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.approvals.service import assert_approved_at_execution, create_approval_request
from backend.core.database import get_db
from backend.models.business import BusinessLead, Customer, Project, Proposal
from backend.models.commercial import Expense, Quotation, ServiceCatalogItem
from backend.models.enterprise import (
    ClientHealthRecord,
    DealModelAssumption,
    DeliveryMilestone,
    ExecutionRoadmapItem,
    MemoryEntry,
    Mission,
    MissionStep,
    RevenueContract,
    RevenueEngine,
    SkillDefinition,
)
from backend.models.governance import AuditLog, CostLedger
from backend.models.operations import Invoice
from backend.models.workforce import Agent
from backend.orchestration.agentic_kernel import execute_kernel_command, get_agentic_kernel_overview
from backend.orchestration.mcp_registry import list_mcp_servers, probe_mcp_server, register_mcp_server
from backend.orchestration.memory_service import (
    decide_memory_learning,
    purge_expired_memory,
    retrieve_mission_context,
    store_memory_entry,
)
from backend.orchestration.signal_prefilter import prefilter_signals_zero_cost
from backend.orchestration.seo_auditor import audit_seo_zero_cost
from backend.orchestration.skill_importer import import_skill_markdown
from backend.orchestration.mission_engine import (
    compute_agent_performance,
    decide_mission,
    launch_mission,
    recover_missions_after_restart,
)
from backend.orchestration.peer_training import (
    compute_dynamic_growth_plan,
    get_peer_training_status,
    run_peer_training_cycle,
)
from backend.orchestration.workforce_planner import (
    analyze_workforce_demand,
    build_rolling_15_day_plan,
    dispatch_hiring_update_and_training_pack,
    run_automated_staffing_cycle,
)
from backend.orchestration.market_research_engine import (
    decide_market_research_opportunity,
    get_market_research_dashboard,
    run_market_research,
)
from backend.security.rbac import AuthenticatedPrincipal, require_permission, require_seats

router = APIRouter(prefix="/api/v1", tags=["50-Crore Revenue, Missions, Memory & Delivery"])


# --- Schemas ---
class MissionCreateRequest(BaseModel):
    objective: str = Field(..., min_length=5)
    revenue_engine_code: str | None = None
    budget_inr: float = Field(default=50.0, ge=0.0, le=5000.0)
    priority: int = Field(default=3, ge=1, le=5)
    require_human_approval: bool = True
    customer_id: str | None = None
    project_id: str | None = None


class MissionDecideRequest(BaseModel):
    action: str = Field(..., pattern="^(approve|revise|override|cancel|suspend)$")
    notes: str = ""


class MemoryCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    raw_text: str = Field(..., min_length=5)
    layer: str | None = None
    partition: str | None = None
    access_scope: str = Field(default="internal", pattern="^(founder_only|internal|project_scoped)$")
    customer_id: str | None = None
    project_id: str | None = None
    retention_days: int | None = None
    confidence_score: float = Field(default=0.7, ge=0.0, le=1.0)


class MemoryLearningActionRequest(BaseModel):
    action: str = Field(..., pattern="^(boost|dismiss)$")


class SignalPrefilterItem(BaseModel):
    title: str = Field(..., min_length=2, max_length=240)
    summary: str = Field(default="", max_length=2000)
    url: str = Field(default="", max_length=500)


class SignalPrefilterRequest(BaseModel):
    signals: list[SignalPrefilterItem] = Field(..., min_length=1, max_length=50)
    min_score: float = Field(default=0.35, ge=0.0, le=1.0)
    store_qualified: bool = True


class SeoAuditRequest(BaseModel):
    url: str | None = Field(default=None, max_length=500)
    html_content: str | None = Field(default=None, max_length=250000)
    save_to_memory: bool = True


class McpServerUpsertRequest(BaseModel):
    code: str = Field(..., min_length=3, max_length=48)
    name: str = Field(..., min_length=3, max_length=140)
    transport: str = Field(default="stdio", pattern="^(stdio|http|sse)$")
    endpoint: str = Field(..., min_length=3, max_length=300)
    read_only: bool = True
    allowed_departments: list[str] = Field(default_factory=lambda: ["DEV"])
    purpose: str = Field(default="", max_length=300)


class KernelExecuteRequest(BaseModel):
    command: str = Field(..., min_length=2, max_length=120)
    argument: str = Field(default="", max_length=1000)


class EngineUpdateRequest(BaseModel):
    annual_target_inr: float = Field(..., ge=0.0)
    q1_target_inr: float | None = None
    q2_target_inr: float | None = None
    q3_target_inr: float | None = None
    q4_target_inr: float | None = None
    notes: str | None = None


class AssumptionUpdateRequest(BaseModel):
    target_deals: int = Field(..., ge=0)
    avg_deal_size_inr: float = Field(..., ge=0.0)
    win_rate_pct: float = Field(..., ge=0.0, le=100.0)
    lead_to_proposal_pct: float = Field(..., ge=0.0, le=100.0)
    avg_sales_cycle_days: int = Field(..., ge=1)
    expected_gross_margin_pct: float = Field(..., ge=0.0, le=100.0)
    notes: str | None = None


class ContractCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=220)
    revenue_engine_code: str = Field(default="ENG-01", pattern="^(ENG-01|ENG-02|ENG-03)$")
    department_code: str = "SAL"
    geography: str = Field(default="India", pattern="^(India|USA|UK|Middle East|Global)$")
    deal_owner_seat: str = "H03"
    contract_value_inr: float = Field(..., gt=0.0)
    term_months: int = Field(default=12, ge=1, le=60)
    delivery_cost_inr: float = Field(default=0.0, ge=0.0)
    is_recurring: bool = False
    lead_id: str | None = None
    customer_id: str | None = None
    quotation_id: str | None = None
    project_id: str | None = None
    notes: str = ""


class ContractExecutionUpdate(BaseModel):
    recognized_revenue_inr: float | None = Field(default=None, ge=0.0)
    cash_collected_inr: float | None = Field(default=None, ge=0.0)
    delivery_cost_inr: float | None = Field(default=None, ge=0.0)


class MilestoneCreateRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    milestone_type: str = Field(default="delivery", pattern="^(delivery|change_request)$")
    owner_seat_code: str = "H06"
    assigned_agent_code: str = "DEV-001"
    budget_inr: float = Field(default=0.0, ge=0.0)


class MilestoneQaAcceptRequest(BaseModel):
    qa_summary: str = Field(..., min_length=3)
    tests_passed: int = Field(default=1, ge=0)
    actual_cost_inr: float = Field(default=0.0, ge=0.0)
    customer_accepted: bool = True
    accepted_by: str = "Client Authorized Signatory"


class ClientSuccessUpsert(BaseModel):
    customer_id: str
    revenue_engine_code: str = "ENG-01"
    health_score: int = Field(default=85, ge=0, le=100)
    sla_status: str = Field(default="green", pattern="^(green|amber|red)$")
    csat_score: float | None = Field(default=None, ge=0.0, le=5.0)
    active_subscription_mrr_inr: float = Field(default=0.0, ge=0.0)
    upsell_notes: str = ""


class RoadmapUpdateRequest(BaseModel):
    status: str = Field(..., pattern="^(pending|in_progress|completed|blocked)$")
    evidence_summary: str = ""


class GrowthSimulationRequest(BaseModel):
    initial_freshers: int = Field(default=10, ge=1, le=50)
    initial_leads: int = Field(default=2, ge=1, le=20)
    monthly_fresher_adds: int = Field(default=10, ge=0, le=50)
    monthly_lead_adds: float = Field(default=1.5, ge=0.0, le=10.0)
    initial_ai_budget_inr: float = Field(default=75000.0, ge=25000.0, le=500000.0)
    reinvest_recurring_pct: float = Field(default=60.0, ge=0.0, le=100.0)
    target_final_leverage: int = Field(default=100, ge=5, le=100)


class MarketResearchRunRequest(BaseModel):
    run_global_radar: bool = False
    topic: str = Field(default="", max_length=240)
    product_type: str = Field(default="SaaS / AI Agent", max_length=80)
    target_budget_inr: float = Field(default=100000.0, ge=10000.0, le=50000000.0)
    target_market: str = Field(default="Global (India + USA + UK)", max_length=120)


class MarketResearchDecisionRequest(BaseModel):
    decision: str = Field(pattern="^(approve_mvp_track|hold_monitor|reject)$")
    comment: str = Field(default="", max_length=600)


class PeerTrainingRequest(BaseModel):
    mentor_agent_code: str = Field(default="MGT-001", min_length=3, max_length=32)
    target_department: str = Field(default="SAL", min_length=2, max_length=16)
    max_trainees: int = Field(default=15, ge=1, le=100)
    auto_upgrade_versions: bool = True


class GenerateOnboardingPackRequest(BaseModel):
    role_key: str = Field(..., min_length=4, max_length=48)
    candidate_name: str = Field(default="New Hire", min_length=2, max_length=120)
    headcount: int = Field(default=1, ge=1, le=20)
    create_jd_approval: bool = True


class SkillMarkdownImportRequest(BaseModel):
    markdown_content: str = Field(..., min_length=20, max_length=30000)
    code: str | None = Field(default=None, max_length=48)
    domain: str | None = Field(default=None, max_length=48)
    allowed_departments: list[str] | None = None
    requires_approval: bool | None = None


# --- 1. Revenue Command Center (₹50 Crore Business Mission) ---
@router.get("/revenue/command-center")
async def get_revenue_command_center(
    engine: str | None = Query(default=None),
    department: str | None = Query(default=None),
    geography: str | None = Query(default=None),
    billing_month: str | None = Query(default=None),
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    """Real DB-backed Revenue Command Center keeping Pipeline, Contracts, Booked Sales, Recognized Revenue, Cash Collected, and AR strictly separate."""
    tid = principal.tenant_id

    engines = (
        await db.scalars(select(RevenueEngine).where(RevenueEngine.tenant_id == tid).order_by(RevenueEngine.code))
    ).all()
    assumptions = (
        await db.scalars(select(DealModelAssumption).where(DealModelAssumption.tenant_id == tid))
    ).all()

    lead_stmt = select(BusinessLead).where(BusinessLead.tenant_id == tid, BusinessLead.deleted_at.is_(None))
    if geography:
        lead_stmt = lead_stmt.where(BusinessLead.country == geography)
    leads = (await db.scalars(lead_stmt)).all()

    prop_stmt = select(Proposal).where(Proposal.tenant_id == tid, Proposal.deleted_at.is_(None))
    proposals = (await db.scalars(prop_stmt)).all()

    quote_stmt = select(Quotation).where(Quotation.tenant_id == tid, Quotation.deleted_at.is_(None))
    quotes = (await db.scalars(quote_stmt)).all()

    contract_stmt = select(RevenueContract).where(
        RevenueContract.tenant_id == tid, RevenueContract.deleted_at.is_(None)
    )
    if engine:
        contract_stmt = contract_stmt.where(RevenueContract.revenue_engine_code == engine)
    if department:
        contract_stmt = contract_stmt.where(RevenueContract.department_code == department)
    if geography:
        contract_stmt = contract_stmt.where(RevenueContract.geography == geography)
    if billing_month:
        contract_stmt = contract_stmt.where(RevenueContract.billing_month == billing_month)
    contracts = (await db.scalars(contract_stmt)).all()

    invoices = (
        await db.scalars(select(Invoice).where(Invoice.tenant_id == tid, Invoice.deleted_at.is_(None)))
    ).all()
    health_rows = (await db.scalars(select(ClientHealthRecord).where(ClientHealthRecord.tenant_id == tid))).all()
    expenses = await db.scalar(
        select(func.coalesce(func.sum(Expense.amount_inr), 0.0)).where(Expense.tenant_id == tid, Expense.deleted_at.is_(None))
    ) or 0.0
    ai_spend = await db.scalar(
        select(func.coalesce(func.sum(CostLedger.settled_inr), 0.0)).where(CostLedger.tenant_id == tid)
    ) or 0.0

    # Strict 6-bucket accounting separation (actual persisted records only)
    open_leads_value = sum(l.estimated_value_inr for l in leads if l.qualification_status not in {"won", "disqualified"})
    open_quotes_value = sum(q.total_inr for q in quotes if q.status in {"draft", "pending_approval", "sent"})
    pipeline_value = round(max(open_leads_value, open_quotes_value), 2)
    weighted_pipeline = round(
        sum(l.estimated_value_inr * (min(l.icp_score, 100) / 100.0) * 0.5 for l in leads if l.qualification_status not in {"won", "disqualified"}),
        2,
    )
    proposal_value = round(sum(p.amount_inr for p in proposals), 2)

    signed_contracts = [c for c in contracts if c.status in {"signed", "active_delivery", "completed", "renewed"}]
    signed_contract_tcv = round(sum(c.contract_value_inr for c in signed_contracts), 2)
    booked_sales = round(sum(c.first_year_recognized_cap_inr for c in signed_contracts), 2)
    recognized_revenue = round(sum(c.recognized_revenue_inr for c in signed_contracts), 2)
    cash_from_contracts = sum(c.cash_collected_inr for c in signed_contracts)
    cash_from_paid_invoices = sum(i.total_inr for i in invoices if i.status == "paid")
    cash_collected = round(cash_from_contracts + cash_from_paid_invoices, 2)
    outstanding_receivables = round(
        sum(i.total_inr for i in invoices if i.status in {"issued", "overdue", "pending_human_verification"}),
        2,
    )

    delivery_cost = round(sum(c.delivery_cost_inr for c in contracts) + float(expenses) + float(ai_spend), 2)
    gross_margin_pct = round(((recognized_revenue - delivery_cost) / recognized_revenue) * 100.0, 2) if recognized_revenue > 0 else 0.0
    recurring_mrr = round(sum(h.active_subscription_mrr_inr for h in health_rows), 2)
    won_leads = sum(1 for l in leads if l.qualification_status == "won") + len(signed_contracts)
    conversion_rate_pct = round((won_leads / len(leads)) * 100.0, 2) if leads else 0.0

    committed_engines = [e for e in engines if not e.is_incubated]
    annual_ambition_inr = round(sum(e.annual_target_inr for e in committed_engines), 2)

    return {
        "ambition_label": "Strategic Ambition (Planning Target — Not Guaranteed Forecast)",
        "annual_target_inr": annual_ambition_inr,
        "monthly_target_inr": round(annual_ambition_inr / 12.0, 2),
        "quarterly_targets_inr": {
            "Q1": round(sum(e.q1_target_inr for e in committed_engines), 2),
            "Q2": round(sum(e.q2_target_inr for e in committed_engines), 2),
            "Q3": round(sum(e.q3_target_inr for e in committed_engines), 2),
            "Q4": round(sum(e.q4_target_inr for e in committed_engines), 2),
        },
        "year1_operating_plan": compute_dynamic_growth_plan(),
        "actuals": {
            "pipeline_value_inr": pipeline_value,
            "weighted_pipeline_inr": weighted_pipeline,
            "proposal_value_inr": proposal_value,
            "signed_contract_tcv_inr": signed_contract_tcv,
            "booked_sales_fy1_inr": booked_sales,
            "recognized_revenue_inr": recognized_revenue,
            "cash_collected_inr": cash_collected,
            "outstanding_receivables_inr": outstanding_receivables,
            "delivery_and_ops_cost_inr": delivery_cost,
            "gross_margin_pct": gross_margin_pct,
            "recurring_mrr_inr": recurring_mrr,
            "recurring_arr_inr": round(recurring_mrr * 12.0, 2),
            "sales_conversion_rate_pct": conversion_rate_pct,
            "actual_vs_target_pct": round((recognized_revenue / annual_ambition_inr) * 100.0, 4) if annual_ambition_inr else 0.0,
        },
        "engines": [
            {
                "code": e.code,
                "name": e.name,
                "annual_target_inr": e.annual_target_inr,
                "monthly_target_inr": e.monthly_target_inr,
                "q1_target_inr": e.q1_target_inr,
                "q2_target_inr": e.q2_target_inr,
                "q3_target_inr": e.q3_target_inr,
                "q4_target_inr": e.q4_target_inr,
                "planned_deals_count": e.planned_deals_count,
                "planned_avg_deal_inr": e.planned_avg_deal_inr,
                "target_markets": e.target_markets_json,
                "departments": e.department_overlay_json,
                "is_incubated": e.is_incubated,
                "actual_signed_tcv_inr": round(
                    sum(c.contract_value_inr for c in signed_contracts if c.revenue_engine_code == e.code), 2
                ),
                "actual_recognized_inr": round(
                    sum(c.recognized_revenue_inr for c in signed_contracts if c.revenue_engine_code == e.code), 2
                ),
                "notes": e.notes,
            }
            for e in engines
        ],
        "planning_assumptions_separate": [
            {
                "engine_code": a.engine_code,
                "target_deals": a.target_deals,
                "avg_deal_size_inr": a.avg_deal_size_inr,
                "win_rate_pct": a.win_rate_pct,
                "lead_to_proposal_pct": a.lead_to_proposal_pct,
                "avg_sales_cycle_days": a.avg_sales_cycle_days,
                "expected_gross_margin_pct": a.expected_gross_margin_pct,
                "required_pipeline_coverage_inr": round((a.target_deals * a.avg_deal_size_inr) / max(0.01, a.win_rate_pct / 100.0), 2),
                "label": "PLANNING_MODEL_NOT_BOOKINGS",
                "notes": a.notes,
            }
            for a in assumptions
        ],
    }


@router.put("/revenue/engines/{code}")
async def update_revenue_engine_target(
    code: str,
    body: EngineUpdateRequest,
    principal: AuthenticatedPrincipal = Depends(require_seats(["H01"])),
    db: AsyncSession = Depends(get_db),
):
    eng = await db.scalar(select(RevenueEngine).where(RevenueEngine.tenant_id == principal.tenant_id, RevenueEngine.code == code.upper()))
    if not eng:
        raise HTTPException(status_code=404, detail="Revenue engine not found")
    eng.annual_target_inr = body.annual_target_inr
    eng.monthly_target_inr = round(body.annual_target_inr / 12.0, 2)
    eng.q1_target_inr = body.q1_target_inr if body.q1_target_inr is not None else round(body.annual_target_inr * 0.15, 2)
    eng.q2_target_inr = body.q2_target_inr if body.q2_target_inr is not None else round(body.annual_target_inr * 0.23, 2)
    eng.q3_target_inr = body.q3_target_inr if body.q3_target_inr is not None else round(body.annual_target_inr * 0.30, 2)
    eng.q4_target_inr = body.q4_target_inr if body.q4_target_inr is not None else round(body.annual_target_inr * 0.32, 2)
    if body.notes is not None:
        eng.notes = body.notes
    eng.updated_by_user_id = principal.user_id
    db.add(AuditLog(tenant_id=principal.tenant_id, actor_type="user", actor_id=principal.user_id, action="revenue_engine_updated", resource_type="revenue_engine", resource_id=eng.id, metadata_json={"code": eng.code, "annual_target_inr": eng.annual_target_inr}))
    await db.commit()
    return {"code": eng.code, "annual_target_inr": eng.annual_target_inr}


@router.put("/revenue/assumptions/{engine_code}")
async def update_deal_assumptions(
    engine_code: str,
    body: AssumptionUpdateRequest,
    principal: AuthenticatedPrincipal = Depends(require_seats(["H01", "H03"])),
    db: AsyncSession = Depends(get_db),
):
    asp = await db.scalar(select(DealModelAssumption).where(DealModelAssumption.tenant_id == principal.tenant_id, DealModelAssumption.engine_code == engine_code.upper()))
    if not asp:
        raise HTTPException(status_code=404, detail="Assumptions record not found")
    asp.target_deals = body.target_deals
    asp.avg_deal_size_inr = body.avg_deal_size_inr
    asp.win_rate_pct = body.win_rate_pct
    asp.lead_to_proposal_pct = body.lead_to_proposal_pct
    asp.avg_sales_cycle_days = body.avg_sales_cycle_days
    asp.expected_gross_margin_pct = body.expected_gross_margin_pct
    if body.notes is not None:
        asp.notes = body.notes
    await db.commit()
    return {"engine_code": asp.engine_code, "target_deals": asp.target_deals, "avg_deal_size_inr": asp.avg_deal_size_inr}


# --- 2. Sales-to-Delivery Contracts (Strict Multi-Year Cap + HITL Execution Gate) ---
@router.get("/revenue/contracts")
async def list_contracts(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(RevenueContract)
            .where(RevenueContract.tenant_id == principal.tenant_id, RevenueContract.deleted_at.is_(None))
            .order_by(RevenueContract.created_at.desc())
        )
    ).all()
    return {
        "contracts": [
            {
                "id": c.id,
                "contract_number": c.contract_number,
                "title": c.title,
                "revenue_engine_code": c.revenue_engine_code,
                "geography": c.geography,
                "contract_value_inr": c.contract_value_inr,
                "term_months": c.term_months,
                "first_year_recognized_cap_inr": c.first_year_recognized_cap_inr,
                "recognized_revenue_inr": c.recognized_revenue_inr,
                "cash_collected_inr": c.cash_collected_inr,
                "delivery_cost_inr": c.delivery_cost_inr,
                "status": c.status,
                "approval_id": c.approval_id,
            }
            for c in rows
        ]
    }


@router.post("/revenue/contracts", status_code=status.HTTP_201_CREATED)
async def create_contract_draft(
    body: ContractCreateRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    """Create contract draft enforcing multi-year FY1 recognition cap & mandatory H01 HITL approval before signing."""
    sal013 = await db.scalar(select(Agent).where(Agent.tenant_id == principal.tenant_id, Agent.agent_code == "SAL-013"))
    if not sal013:
        raise HTTPException(status_code=500, detail="SAL-013 agent missing")

    # Enforce multi-year accounting rule: multi-year TCV is prorated so first-year cap <= (12 / term_months) * TCV
    fy1_cap = round(body.contract_value_inr * min(1.0, 12.0 / float(body.term_months)), 2)
    contract_num = f"CTR-{datetime.now(timezone.utc).strftime('%Y%m')}-{uuid.uuid4().hex[:5].upper()}"

    contract = RevenueContract(
        tenant_id=principal.tenant_id,
        contract_number=contract_num,
        title=body.title,
        revenue_engine_code=body.revenue_engine_code,
        department_code=body.department_code,
        geography=body.geography,
        deal_owner_seat=body.deal_owner_seat,
        lead_id=body.lead_id,
        customer_id=body.customer_id,
        quotation_id=body.quotation_id,
        project_id=body.project_id,
        contract_value_inr=body.contract_value_inr,
        term_months=body.term_months,
        first_year_recognized_cap_inr=fy1_cap,
        recognized_revenue_inr=0.0,
        cash_collected_inr=0.0,
        delivery_cost_inr=body.delivery_cost_inr,
        is_recurring=body.is_recurring,
        billing_month=datetime.now(timezone.utc).strftime("%Y-%m"),
        status="pending_approval",
        notes=body.notes,
    )
    db.add(contract)
    await db.flush()

    app = await create_approval_request(
        db=db,
        tenant_id=principal.tenant_id,
        requesting_agent=sal013,
        requested_action=f"Sign Client Contract {contract_num} ({body.geography}): TCV INR {body.contract_value_inr:,.2f} (FY1 Cap {fy1_cap:,.2f})",
        action_category="contract",
        business_reason="Binding commercial contract requires explicit Founder (H01) execution approval.",
        supporting_data={"contract_id": contract.id, "tcv": body.contract_value_inr, "term_months": body.term_months, "fy1_cap": fy1_cap},
    )
    contract.approval_id = app.id
    await db.commit()
    return {
        "id": contract.id,
        "contract_number": contract.contract_number,
        "first_year_recognized_cap_inr": fy1_cap,
        "status": contract.status,
        "approval_id": app.id,
    }


@router.post("/revenue/contracts/{contract_id}/execute-sign")
async def execute_signed_contract(
    contract_id: str,
    approval_id: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("approvals:decide")),
    db: AsyncSession = Depends(get_db),
):
    contract = await db.scalar(
        select(RevenueContract).where(RevenueContract.tenant_id == principal.tenant_id, RevenueContract.id == contract_id)
    )
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    try:
        app = await assert_approved_at_execution(db, approval_id)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    if app.tenant_id != principal.tenant_id or app.action_category != "contract" or (contract.approval_id and app.id != contract.approval_id):
        raise HTTPException(status_code=403, detail="Approval record does not authorize this contract")
    contract.status = "signed"
    app.status = "executed"
    db.add(AuditLog(tenant_id=principal.tenant_id, actor_type="user", actor_id=principal.user_id, action="contract_signed_after_hitl", resource_type="revenue_contract", resource_id=contract.id))
    await db.commit()
    return {"id": contract.id, "contract_number": contract.contract_number, "status": contract.status}


@router.post("/revenue/contracts/{contract_id}/record-financials")
async def record_contract_financials(
    contract_id: str,
    body: ContractExecutionUpdate,
    principal: AuthenticatedPrincipal = Depends(require_seats(["H01", "H08"])),
    db: AsyncSession = Depends(get_db),
):
    contract = await db.scalar(
        select(RevenueContract).where(RevenueContract.tenant_id == principal.tenant_id, RevenueContract.id == contract_id)
    )
    if not contract:
        raise HTTPException(status_code=404, detail="Contract not found")
    if contract.status not in {"signed", "active_delivery", "completed", "renewed"}:
        raise HTTPException(status_code=403, detail="Cannot recognize revenue or collect cash before contract approval & signing")
    if body.recognized_revenue_inr is not None:
        if body.recognized_revenue_inr > contract.first_year_recognized_cap_inr:
            raise HTTPException(
                status_code=422,
                detail=f"Recognized revenue cannot exceed first-year prorated cap ({contract.first_year_recognized_cap_inr})",
            )
        contract.recognized_revenue_inr = body.recognized_revenue_inr
    if body.cash_collected_inr is not None:
        contract.cash_collected_inr = body.cash_collected_inr
    if body.delivery_cost_inr is not None:
        contract.delivery_cost_inr = body.delivery_cost_inr
    await db.commit()
    return {"id": contract.id, "recognized_revenue_inr": contract.recognized_revenue_inr, "cash_collected_inr": contract.cash_collected_inr}


# --- 3. Productized 5 Enterprise Offers Catalog ---
@router.get("/revenue/offers")
async def list_productized_offers(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(ServiceCatalogItem)
            .where(ServiceCatalogItem.tenant_id == principal.tenant_id)
            .order_by(ServiceCatalogItem.code)
        )
    ).all()
    return {
        "offers": [
            {
                "code": s.code,
                "vertical": s.vertical,
                "name": s.name,
                "description": s.description,
                "delivery_model": s.delivery_model,
                "base_price_inr": s.base_price_inr,
                "metadata": s.metadata_json,
            }
            for s in rows
        ]
    }


# --- 4. Delivery Milestones, QA Evidence & Customer Acceptance + Customer Success ---
@router.get("/enterprise/projects/{project_id}/milestones")
async def list_project_milestones(
    project_id: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(DeliveryMilestone).where(
                DeliveryMilestone.tenant_id == principal.tenant_id, DeliveryMilestone.project_id == project_id
            )
        )
    ).all()
    return {
        "milestones": [
            {
                "id": m.id,
                "project_id": m.project_id,
                "title": m.title,
                "milestone_type": m.milestone_type,
                "status": m.status,
                "budget_inr": m.budget_inr,
                "actual_cost_inr": m.actual_cost_inr,
                "customer_accepted": m.customer_accepted,
                "qa_evidence": m.qa_evidence_json,
            }
            for m in rows
        ]
    }


@router.post("/enterprise/projects/{project_id}/milestones", status_code=status.HTTP_201_CREATED)
async def create_project_milestone(
    project_id: str,
    body: MilestoneCreateRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    proj = await db.scalar(select(Project).where(Project.tenant_id == principal.tenant_id, Project.id == project_id))
    if not proj:
        raise HTTPException(status_code=404, detail="Project not found")
    m = DeliveryMilestone(
        tenant_id=principal.tenant_id,
        project_id=project_id,
        title=body.title,
        milestone_type=body.milestone_type,
        owner_seat_code=body.owner_seat_code,
        assigned_agent_code=body.assigned_agent_code,
        budget_inr=body.budget_inr,
        status="in_progress",
    )
    db.add(m)
    await db.commit()
    return {"id": m.id, "title": m.title, "status": m.status}


@router.post("/enterprise/milestones/{milestone_id}/qa-accept")
async def record_milestone_qa_and_acceptance(
    milestone_id: str,
    body: MilestoneQaAcceptRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    m = await db.scalar(
        select(DeliveryMilestone).where(DeliveryMilestone.tenant_id == principal.tenant_id, DeliveryMilestone.id == milestone_id)
    )
    if not m:
        raise HTTPException(status_code=404, detail="Milestone not found")
    if body.tests_passed < 1:
        raise HTTPException(status_code=422, detail="At least 1 passing QA check is required before customer acceptance")
    m.qa_evidence_json = {"summary": body.qa_summary, "tests_passed": body.tests_passed, "verified_at": datetime.now(timezone.utc).isoformat()}
    m.actual_cost_inr = body.actual_cost_inr
    m.customer_accepted = body.customer_accepted
    m.accepted_by = body.accepted_by if body.customer_accepted else None
    m.accepted_at = datetime.now(timezone.utc) if body.customer_accepted else None
    m.status = "accepted" if body.customer_accepted else "qa_review"
    await db.commit()
    return {"id": m.id, "status": m.status, "customer_accepted": m.customer_accepted}


@router.get("/enterprise/customer-success")
async def list_customer_health(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (await db.scalars(select(ClientHealthRecord).where(ClientHealthRecord.tenant_id == principal.tenant_id))).all()
    return {
        "accounts": [
            {
                "id": r.id,
                "customer_id": r.customer_id,
                "revenue_engine_code": r.revenue_engine_code,
                "health_score": r.health_score,
                "sla_status": r.sla_status,
                "csat_score": r.csat_score,
                "active_subscription_mrr_inr": r.active_subscription_mrr_inr,
                "upsell_notes": r.upsell_notes,
            }
            for r in rows
        ]
    }


@router.post("/enterprise/customer-success", status_code=status.HTTP_201_CREATED)
async def upsert_customer_health(
    body: ClientSuccessUpsert,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    cust = await db.scalar(select(Customer).where(Customer.tenant_id == principal.tenant_id, Customer.id == body.customer_id))
    if not cust:
        raise HTTPException(status_code=404, detail="Customer not found")
    rec = await db.scalar(
        select(ClientHealthRecord).where(
            ClientHealthRecord.tenant_id == principal.tenant_id,
            ClientHealthRecord.customer_id == body.customer_id,
            ClientHealthRecord.revenue_engine_code == body.revenue_engine_code,
        )
    )
    if rec:
        rec.health_score = body.health_score
        rec.sla_status = body.sla_status
        rec.csat_score = body.csat_score
        rec.active_subscription_mrr_inr = body.active_subscription_mrr_inr
        rec.upsell_notes = body.upsell_notes
    else:
        rec = ClientHealthRecord(
            tenant_id=principal.tenant_id,
            customer_id=body.customer_id,
            revenue_engine_code=body.revenue_engine_code,
            health_score=body.health_score,
            sla_status=body.sla_status,
            csat_score=body.csat_score,
            active_subscription_mrr_inr=body.active_subscription_mrr_inr,
            upsell_notes=body.upsell_notes,
        )
        db.add(rec)
    await db.commit()
    return {"id": rec.id, "health_score": rec.health_score, "sla_status": rec.sla_status}


# --- 5. 30-Day Execution Control Tower ---
@router.get("/enterprise/execution-plan")
async def list_execution_roadmap(
    week: int | None = Query(default=None),
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(ExecutionRoadmapItem).where(ExecutionRoadmapItem.tenant_id == principal.tenant_id)
    if week is not None:
        stmt = stmt.where(ExecutionRoadmapItem.week_number == week)
    rows = (await db.scalars(stmt.order_by(ExecutionRoadmapItem.week_number, ExecutionRoadmapItem.code))).all()
    return {
        "items": [
            {
                "id": r.id,
                "week_number": r.week_number,
                "code": r.code,
                "workstream": r.workstream,
                "title": r.title,
                "owner_seat_code": r.owner_seat_code,
                "assigned_agent_code": r.assigned_agent_code,
                "due_date": r.due_date,
                "dependency_code": r.dependency_code,
                "status": r.status,
                "evidence_summary": r.evidence_summary,
            }
            for r in rows
        ]
    }


@router.patch("/enterprise/execution-plan/{item_id}")
async def update_execution_roadmap_item(
    item_id: str,
    body: RoadmapUpdateRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    item = await db.scalar(
        select(ExecutionRoadmapItem).where(ExecutionRoadmapItem.tenant_id == principal.tenant_id, ExecutionRoadmapItem.id == item_id)
    )
    if not item:
        raise HTTPException(status_code=404, detail="Roadmap item not found")
    item.status = body.status
    if body.evidence_summary:
        item.evidence_summary = body.evidence_summary
    if body.status == "completed":
        item.completed_at = datetime.now(timezone.utc)
    await db.commit()
    return {"id": item.id, "code": item.code, "status": item.status}


# --- 6. Missions, Hierarchical Delegation, 4-Layer Memory, Skills & Agent Performance ---
@router.get("/enterprise/missions")
async def list_missions(
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:read")),
    db: AsyncSession = Depends(get_db),
):
    rows = (
        await db.scalars(
            select(Mission)
            .where(Mission.tenant_id == principal.tenant_id, Mission.deleted_at.is_(None))
            .order_by(Mission.created_at.desc())
            .limit(40)
        )
    ).all()
    mission_ids = [m.id for m in rows]
    steps_by_mission: dict[str, list[MissionStep]] = {mid: [] for mid in mission_ids}
    if mission_ids:
        all_steps = (
            await db.scalars(
                select(MissionStep)
                .where(MissionStep.mission_id.in_(mission_ids))
                .order_by(MissionStep.mission_id, MissionStep.step_index)
            )
        ).all()
        for s in all_steps:
            steps_by_mission.setdefault(s.mission_id, []).append(s)

    out = [
        {
            "id": m.id,
            "mission_code": m.mission_code,
            "objective": m.objective,
            "status": m.status,
            "lead_department_code": m.lead_department_code,
            "revenue_engine_code": m.revenue_engine_code,
            "assigned_agents": m.assigned_agents_json,
            "budget_inr": m.budget_inr,
            "spent_inr": m.spent_inr,
            "approval_id": m.approval_id,
            "revision_count": m.revision_count,
            "steps": [
                {"step_index": s.step_index, "tier": s.delegation_tier, "agent_code": s.agent_code, "status": s.status, "tao_trace": s.tao_trace_json}
                for s in steps_by_mission.get(m.id, [])
            ],
        }
        for m in rows
    ]
    return {"missions": out}


@router.post("/enterprise/missions", status_code=status.HTTP_201_CREATED)
async def create_and_run_mission(
    body: MissionCreateRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await launch_mission(
            db=db,
            tenant_id=principal.tenant_id,
            objective=body.objective,
            owner_seat_code=principal.seats[0] if principal.seats else "H01",
            revenue_engine_code=body.revenue_engine_code,
            budget_inr=body.budget_inr,
            priority=body.priority,
            require_human_approval=body.require_human_approval,
            customer_id=body.customer_id,
            project_id=body.project_id,
        )
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/enterprise/missions/{mission_id}/decide")
async def decide_mission_state(
    mission_id: str,
    body: MissionDecideRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("approvals:decide")),
    db: AsyncSession = Depends(get_db),
):
    try:
        m = await decide_mission(db, principal.tenant_id, mission_id, body.action, body.notes)
        return {"id": m.id, "mission_code": m.mission_code, "status": m.status, "revision_count": m.revision_count}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/enterprise/missions/recover")
async def recover_missions_endpoint(
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:manage")),
    db: AsyncSession = Depends(get_db),
):
    count = await recover_missions_after_restart(db, principal.tenant_id)
    return {"recovered_missions": count}


@router.get("/enterprise/memory")
async def list_company_memory(
    q: str = "",
    layer: str | None = None,
    customer_id: str | None = None,
    project_id: str | None = None,
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    if q.strip():
        return await retrieve_mission_context(
            db,
            principal.tenant_id,
            q,
            is_founder=principal.is_founder,
            customer_id=customer_id,
            project_id=project_id,
        )
    stmt = select(MemoryEntry).where(
        MemoryEntry.tenant_id == principal.tenant_id, MemoryEntry.is_active.is_(True), MemoryEntry.deleted_at.is_(None)
    )
    if not principal.is_founder:
        stmt = stmt.where(MemoryEntry.access_scope != "founder_only")
    if layer:
        stmt = stmt.where(MemoryEntry.layer == layer)
    if customer_id:
        stmt = stmt.where(MemoryEntry.customer_id == customer_id)
    rows = (await db.scalars(stmt.order_by(MemoryEntry.updated_at.desc()).limit(60))).all()
    return {
        "entries": [
            {
                "id": r.id,
                "layer": r.layer,
                "partition": r.partition,
                "title": r.title,
                "summary": r.summary_text,
                "version": r.version,
                "access_scope": r.access_scope,
                "customer_id": r.customer_id,
                "project_id": r.project_id,
                "token_estimate": r.token_estimate,
                "confidence_score": float((r.provenance_json or {}).get("confidence_score", 0.7)),
                "ceo_boosted": bool((r.provenance_json or {}).get("ceo_boosted", False)),
            }
            for r in rows
        ]
    }


@router.post("/enterprise/memory", status_code=status.HTTP_201_CREATED)
async def create_company_memory(
    body: MemoryCreateRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    if body.access_scope == "founder_only" and not principal.is_founder:
        raise HTTPException(status_code=403, detail="Only Founder (H01) can store founder_only memory")
    res = await store_memory_entry(
        db=db,
        tenant_id=principal.tenant_id,
        title=body.title,
        raw_text=body.raw_text,
        layer=body.layer,
        partition=body.partition,
        customer_id=body.customer_id,
        project_id=body.project_id,
        access_scope=body.access_scope,
        provenance={"user_id": principal.user_id},
        retention_days=body.retention_days,
        confidence_score=body.confidence_score,
    )
    await db.commit()
    return res


@router.post("/enterprise/memory/{memory_id}/learning")
async def decide_memory_learning_endpoint(
    memory_id: str,
    body: MemoryLearningActionRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("approvals:decide")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await decide_memory_learning(db, principal.tenant_id, principal.user_id, memory_id, body.action)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/enterprise/signals/prefilter")
async def prefilter_signals_endpoint(
    body: SignalPrefilterRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    return await prefilter_signals_zero_cost(
        db=db,
        tenant_id=principal.tenant_id,
        actor_user_id=principal.user_id,
        signals=[s.model_dump() for s in body.signals],
        min_score=body.min_score,
        store_qualified=body.store_qualified,
    )


@router.post("/enterprise/seo/audit")
async def seo_audit_endpoint(
    body: SeoAuditRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await audit_seo_zero_cost(
            db=db,
            tenant_id=principal.tenant_id,
            actor_user_id=principal.user_id,
            url=body.url,
            html_content=body.html_content,
            save_to_memory=body.save_to_memory,
        )
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"SEO fetch error: {exc}") from exc


@router.get("/enterprise/mcp-servers")
async def list_mcp_servers_endpoint(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    return {"servers": await list_mcp_servers(db, principal.tenant_id)}


@router.post("/enterprise/mcp-servers", status_code=status.HTTP_201_CREATED)
async def register_mcp_server_endpoint(
    body: McpServerUpsertRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:manage")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await register_mcp_server(
            db=db,
            tenant_id=principal.tenant_id,
            actor_user_id=principal.user_id,
            code=body.code,
            name=body.name,
            transport=body.transport,
            endpoint=body.endpoint,
            read_only=body.read_only,
            allowed_departments=body.allowed_departments,
            purpose=body.purpose,
        )
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/enterprise/mcp-servers/{code}/probe")
async def probe_mcp_server_endpoint(
    code: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:manage")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await probe_mcp_server(db, principal.tenant_id, principal.user_id, code)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.get("/enterprise/kernel")
async def get_kernel_endpoint(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    return await get_agentic_kernel_overview(db, principal.tenant_id)


@router.post("/enterprise/kernel/execute")
async def execute_kernel_endpoint(
    body: KernelExecuteRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await execute_kernel_command(
            db=db,
            tenant_id=principal.tenant_id,
            actor_user_id=principal.user_id,
            owner_seat_code=principal.seats[0] if principal.seats else "H01",
            command=body.command,
            argument=body.argument,
        )
    except (ValueError, PermissionError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/enterprise/memory/purge")
async def purge_memory_endpoint(
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:manage")),
    db: AsyncSession = Depends(get_db),
):
    purged = await purge_expired_memory(db, principal.tenant_id)
    await db.commit()
    return {"purged": purged}


@router.get("/enterprise/skills")
async def list_enterprise_skills(
    domain: str | None = Query(default=None),
    q: str | None = Query(default=None, max_length=120),
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:read")),
    db: AsyncSession = Depends(get_db),
):
    stmt = select(SkillDefinition).where(SkillDefinition.tenant_id == principal.tenant_id)
    if domain:
        stmt = stmt.where(SkillDefinition.domain == domain.lower())
    rows = (await db.scalars(stmt.order_by(SkillDefinition.domain, SkillDefinition.code))).all()
    if q and q.strip():
        needle = q.strip().lower()
        rows = [
            s
            for s in rows
            if needle in s.code.lower() or needle in s.name.lower() or needle in s.description.lower() or needle in s.domain.lower()
        ]
    return {
        "skills": [
            {
                "code": s.code,
                "name": s.name,
                "domain": s.domain,
                "description": s.description,
                "allowed_departments": s.allowed_departments_json,
                "required_permission_level": s.required_permission_level,
                "requires_approval": s.requires_approval,
                "risk_tier": s.risk_tier,
                "is_sandboxed": s.is_sandboxed,
                "handler_name": s.handler_name,
            }
            for s in rows
        ]
    }


@router.get("/enterprise/skills/{skill_code}/playbook")
async def get_enterprise_skill_playbook(
    skill_code: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:read")),
    db: AsyncSession = Depends(get_db),
):
    code = skill_code.upper()
    skill = await db.scalar(
        select(SkillDefinition).where(SkillDefinition.tenant_id == principal.tenant_id, SkillDefinition.code == code)
    )
    if not skill:
        raise HTTPException(status_code=404, detail=f"Skill '{code}' not found")
    mem = await db.scalar(
        select(MemoryEntry)
        .where(
            MemoryEntry.tenant_id == principal.tenant_id,
            MemoryEntry.title == f"SKILL:{code}",
            MemoryEntry.is_active.is_(True),
            MemoryEntry.deleted_at.is_(None),
        )
        .order_by(MemoryEntry.version.desc())
    )
    return {
        "code": skill.code,
        "name": skill.name,
        "domain": skill.domain,
        "description": skill.description,
        "allowed_departments": skill.allowed_departments_json,
        "requires_approval": skill.requires_approval,
        "risk_tier": skill.risk_tier,
        "is_sandboxed": skill.is_sandboxed,
        "playbook": (mem.raw_text or mem.summary_text) if mem else skill.description,
        "memory_entry_id": mem.id if mem else None,
    }


@router.post("/enterprise/skills/import-markdown", status_code=status.HTTP_201_CREATED)
async def import_skill_markdown_endpoint(
    body: SkillMarkdownImportRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:manage")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await import_skill_markdown(
            db=db,
            tenant_id=principal.tenant_id,
            actor_user_id=principal.user_id,
            markdown_text=body.markdown_content,
            code=body.code,
            domain=body.domain,
            allowed_departments=body.allowed_departments,
            requires_approval=body.requires_approval,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/enterprise/performance")
async def get_measured_agent_performance(
    limit: int = Query(default=30, ge=1, le=100),
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:read")),
    db: AsyncSession = Depends(get_db),
):
    metrics = await compute_agent_performance(db, principal.tenant_id, limit=limit)
    return {"agents": metrics}


@router.post("/enterprise/growth-model/simulate")
async def simulate_dynamic_growth_endpoint(
    body: GrowthSimulationRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
):
    return compute_dynamic_growth_plan(
        initial_freshers=body.initial_freshers,
        initial_leads=body.initial_leads,
        monthly_fresher_adds=body.monthly_fresher_adds,
        monthly_lead_adds=body.monthly_lead_adds,
        initial_ai_budget_inr=body.initial_ai_budget_inr,
        reinvest_recurring_pct=body.reinvest_recurring_pct,
        target_final_leverage=body.target_final_leverage,
    )


@router.get("/enterprise/peer-training/status")
async def peer_training_status_endpoint(
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:read")),
    db: AsyncSession = Depends(get_db),
):
    return await get_peer_training_status(db, principal.tenant_id)


@router.post("/enterprise/peer-training/run")
async def run_peer_training_endpoint(
    body: PeerTrainingRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("agents:manage")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await run_peer_training_cycle(
            db=db,
            tenant_id=principal.tenant_id,
            actor_user_id=principal.user_id,
            mentor_agent_code=body.mentor_agent_code,
            target_department=body.target_department,
            max_trainees=body.max_trainees,
            auto_upgrade_versions=body.auto_upgrade_versions,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/enterprise/workforce-plan")
async def get_workforce_demand_plan_endpoint(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    return await analyze_workforce_demand(db, principal.tenant_id)


@router.get("/enterprise/next-15-days-plan")
async def get_rolling_15_day_plan_endpoint(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    return await build_rolling_15_day_plan(db, principal.tenant_id)


@router.post("/enterprise/workforce-plan/generate-onboarding", status_code=status.HTTP_201_CREATED)
async def generate_onboarding_pack_endpoint(
    body: GenerateOnboardingPackRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await dispatch_hiring_update_and_training_pack(
            db=db,
            tenant_id=principal.tenant_id,
            actor_user_id=principal.user_id,
            role_key=body.role_key,
            candidate_name=body.candidate_name,
            headcount=body.headcount,
            create_jd_approval=body.create_jd_approval,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/enterprise/workforce-plan/auto-cycle")
async def run_automated_staffing_cycle_endpoint(
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    return await run_automated_staffing_cycle(db, principal.tenant_id, principal.user_id)


@router.get("/enterprise/workforce-plan/training-doc/{memory_id}/download")
async def download_role_training_doc_endpoint(
    memory_id: str,
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    entry = await db.scalar(
        select(MemoryEntry).where(
            MemoryEntry.tenant_id == principal.tenant_id,
            MemoryEntry.id == memory_id,
            MemoryEntry.partition == "onboarding_training",
            MemoryEntry.deleted_at.is_(None),
        )
    )
    if not entry:
        raise HTTPException(status_code=404, detail="Onboarding training document not found")
    safe_name = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in entry.title[:48]).strip("_")
    return Response(
        content=entry.raw_text,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{safe_name or "RKS_Role_Training"}.md"'},
    )


@router.get("/enterprise/market-research")
async def get_market_research_endpoint(
    principal: AuthenticatedPrincipal = Depends(require_permission("dashboard:read")),
    db: AsyncSession = Depends(get_db),
):
    return await get_market_research_dashboard(db, principal.tenant_id)


@router.post("/enterprise/market-research/run", status_code=status.HTTP_201_CREATED)
async def run_market_research_endpoint(
    body: MarketResearchRunRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("tasks:create")),
    db: AsyncSession = Depends(get_db),
):
    return await run_market_research(
        db,
        tenant_id=principal.tenant_id,
        actor_user_id=principal.user_id,
        run_global_radar=body.run_global_radar,
        topic=body.topic,
        product_type=body.product_type,
        target_budget_inr=body.target_budget_inr,
        target_market=body.target_market,
    )


@router.post("/enterprise/market-research/{report_id}/decide")
async def decide_market_research_endpoint(
    report_id: str,
    body: MarketResearchDecisionRequest,
    principal: AuthenticatedPrincipal = Depends(require_permission("approvals:decide")),
    db: AsyncSession = Depends(get_db),
):
    if not (
        principal.is_founder
        or "H01" in principal.seats
        or principal.org_role in {"admin", "vp"}
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only Founder / Executive Director (H01 / Admin / VP) can authorize new product tracks.",
        )
    try:
        return await decide_market_research_opportunity(
            db,
            tenant_id=principal.tenant_id,
            report_id=report_id,
            decision=body.decision,
            comment=body.comment,
            decided_by_name=principal.full_name,
            decided_by_user_id=principal.user_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
