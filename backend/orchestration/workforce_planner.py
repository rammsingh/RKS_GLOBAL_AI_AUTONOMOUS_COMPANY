"""Automated Workforce Demand Analyzer, 10-15 Day Hiring Requisition Dispatcher & 15-Day Role Training Doc Generator."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.approvals.service import create_approval_request
from backend.models.business import BusinessLead, Campaign, Project
from backend.models.enterprise import MemoryEntry
from backend.models.governance import Approval, AuditLog, Notification
from backend.models.identity import User
from backend.models.operations import Invoice, JobOpening, SupportTicket
from backend.models.workforce import Agent
from backend.orchestration.memory_service import store_memory_entry

# Role blueprints spanning Fresher (0-1y), 2-Year Specialists, and 5-10 Year Pod Leads
ROLE_BLUEPRINTS: dict[str, dict[str, Any]] = {
    "LEAD-DAT-5Y": {
        "role_title": "Data, Microsoft Fabric & AI Pod Lead",
        "department_code": "DAT",
        "experience_band": "5-10 yr (Lead)",
        "recommended_seat": "H07",
        "default_headcount": 1,
        "agents_supervised": ["DAT-001", "DAT-002", "DAT-003", "DAT-004", "DAT-005", "DAT-006", "DAT-007", "DAT-008", "DAT-009", "DAT-010"],
        "agent_leverage_target": "1 Lead + 5 Freshers -> 25-30 Agents",
        "required_skills": [
            "Microsoft Fabric (Lakehouse, OneLake, Data Factory, Spark)",
            "Power BI Semantic Models, DAX & SSRS/SSIS Migration",
            "SQL Performance Tuning, Medallion Architecture & Data Governance",
            "RKS Command Center H07 Seat Approvals & QA Gate Reviews",
        ],
        "where_utilized": "Leads Pod A client delivery on ENG-01 Enterprise Data/Fabric contracts; reviews DAT-001..010 agent outputs & mentors 5 Freshers.",
    },
    "LEAD-DEV-5Y": {
        "role_title": "Engineering & AI Systems Pod Lead",
        "department_code": "DEV",
        "experience_band": "5-10 yr (Lead)",
        "recommended_seat": "H06",
        "default_headcount": 1,
        "agents_supervised": ["DEV-001", "DEV-002", "DEV-005", "DEV-006", "DEV-010", "DEV-011", "DEV-012", "DEV-013", "DEV-014", "DEV-015"],
        "agent_leverage_target": "1 Lead + 5 Freshers -> 25-30 Agents",
        "required_skills": [
            "Python (FastAPI, SQLAlchemy), Next.js / React / TypeScript",
            "PostgreSQL + pgvector, Redis, Docker, AWS EC2 & GitHub CI",
            "LangGraph Multi-Agent Orchestration, MCP Servers & Security Audits",
            "RKS CliHarnessJob Worktree Merges & AgentEvalSuite Governance",
        ],
        "where_utilized": "Leads Pod B client engineering & internal RKS product (ENG-02) builds; owns DEV-001..015 code quality & deployment approvals.",
    },
    "MID-SAL-2Y": {
        "role_title": "B2B Pre-Sales, Proposal & CRM Specialist",
        "department_code": "SAL",
        "experience_band": "2 yr",
        "recommended_seat": "H03",
        "default_headcount": 2,
        "agents_supervised": ["SAL-002", "SAL-003", "SAL-004", "SAL-006", "SAL-007", "SAL-008", "SAL-009", "SAL-011", "SAL-012", "SAL-014"],
        "agent_leverage_target": "1 Specialist -> 10 Sales AI Agents",
        "required_skills": [
            "B2B IT/AI Prospecting (India, USA, UK, Middle East ICP)",
            "RFP/Document Extraction, Multi-Currency Quotations (INR/USD/GBP) & GST",
            "Sales-to-Quotation Workflow (WF01-WF08) & Proposal PDF Review",
            "Claim-Verified Outbound Email Sequences (SKL-MKT-COLD-EMAIL)",
        ],
        "where_utilized": "Handles qualified leads, RFP uploads, Proposal & Quotation drafts for Founder sign-off so Ramakant only joins high-value closing calls.",
    },
    "MID-DEV-2Y": {
        "role_title": "Full-Stack Python / Next.js & MCP Engineer",
        "department_code": "DEV",
        "experience_band": "2 yr",
        "recommended_seat": "H06",
        "default_headcount": 2,
        "agents_supervised": ["DEV-005", "DEV-006", "DEV-007", "DEV-009", "DEV-010", "DEV-012"],
        "agent_leverage_target": "1 Engineer -> 10 Dev AI Agents",
        "required_skills": [
            "FastAPI REST APIs, Pydantic, Async SQLAlchemy & Alembic",
            "Next.js / Tailwind CSS / TypeScript Dashboards",
            "n8n Webhooks, MCP Integration & Automated Pytest QA",
        ],
        "where_utilized": "Builds client API/portal features and SaaS adapters under Pod Lead H06 using isolated Git worktrees.",
    },
    "MID-DAT-2Y": {
        "role_title": "Data Engineering & Power BI Specialist",
        "department_code": "DAT",
        "experience_band": "2 yr",
        "recommended_seat": "H07",
        "default_headcount": 2,
        "agents_supervised": ["DAT-002", "DAT-003", "DAT-005", "DAT-007", "DAT-009", "DAT-010"],
        "agent_leverage_target": "1 Specialist -> 10 Data AI Agents",
        "required_skills": [
            "SQL, ETL/ELT Pipelines, Python Pandas/PySpark",
            "Power BI Dashboards, DAX & SSRS Report Migration",
            "Data Quality Assertions & Fabric Lakehouse Ingestion",
        ],
        "where_utilized": "Delivers Data/BI client milestones under Fabric Lead H07 alongside junior fresher analysts.",
    },
    "FRESH-SAL-0Y": {
        "role_title": "Junior AI Sales & Lead Research Operator",
        "department_code": "SAL",
        "experience_band": "0-1 yr (Fresher)",
        "recommended_seat": "H03",
        "default_headcount": 4,
        "agents_supervised": ["SAL-002", "SAL-003", "SAL-004", "SAL-005", "SAL-007"],
        "agent_leverage_target": "M1: 1:5 Agents -> M3: 1:10 Agents",
        "required_skills": [
            "Operating RKS Sales CRM & ₹0 Market Signal Pre-Filter",
            "Validating Company & Decision-Maker Data (Zero Hallucinations)",
            "Uploading Client RFPs into Knowledge Base & Preparing Draft Quotes",
        ],
        "where_utilized": "Runs daily lead discovery, ICP scoring, and CRM hygiene supervised by SAL Lead / Founder.",
    },
    "FRESH-MKT-0Y": {
        "role_title": "Junior AI Marketing, SEO & Media Studio Operator",
        "department_code": "MKT",
        "experience_band": "0-1 yr (Fresher)",
        "recommended_seat": "H04",
        "default_headcount": 3,
        "agents_supervised": ["MKT-004", "MKT-005", "MKT-006", "MKT-007", "MKT-008"],
        "agent_leverage_target": "M1: 1:5 Agents -> M3: 1:10 Agents",
        "required_skills": [
            "Running RKS ₹0 SEO/AEO Auditor (JSON-LD Schema, Meta, Canonical)",
            "Managing SKL-MKT-* Playbooks (AI-SEO, LinkedIn, Social Content)",
            "Preparing 4-Scene Storyboard Briefs for RKS AI Media Studio 2.0",
        ],
        "where_utilized": "Executes daily inbound LinkedIn/Blog/Reels drafts & Claim-Ledger checks queued for HITL Approval.",
    },
    "FRESH-DEV-0Y": {
        "role_title": "Junior AI Software, Data QA & Support Operator",
        "department_code": "DEV",
        "experience_band": "0-1 yr (Fresher)",
        "recommended_seat": "H06",
        "default_headcount": 3,
        "agents_supervised": ["DEV-012", "DEV-015", "DAT-007", "SUP-002", "SUP-005"],
        "agent_leverage_target": "M1: 1:5 Agents -> M3: 1:10 Agents",
        "required_skills": [
            "Basic Python / SQL / GitHub PR & Pytest Execution",
            "Playwright MCP UI Smoke Verification & Bug Reproduction",
            "Ticket Triage (WF13) & L3 Knowledge Base Curation",
        ],
        "where_utilized": "Supports Pod A/B QA, documentation, data validation, and L1 customer support drafts.",
    },
}


def render_role_training_document(
    role_key: str,
    candidate_name: str = "New Hire",
    headcount: int = 1,
) -> dict[str, Any]:
    """Generate a structured 15-Day Role Onboarding & AI Agent Supervision Training Manual."""
    bp = ROLE_BLUEPRINTS.get(role_key)
    if not bp:
        raise ValueError(f"Unknown role_key '{role_key}'. Valid: {sorted(ROLE_BLUEPRINTS.keys())}")

    skills_md = "\n".join(f"- {s}" for s in bp["required_skills"])
    agents_csv = ", ".join(bp["agents_supervised"])
    exp = bp["experience_band"]
    dept = bp["department_code"]
    title = bp["role_title"]

    focus_days_6_10 = (
        "- Lead architecture sign-off, shadow Founder client calls, audit security/margins, and coach 5 Freshers to reach 1:10 agent ratio."
        if "Lead" in exp
        else (
            "- Own end-to-end client deliverables cleanly inside Git worktrees / BI pipelines / CRM proposals with < 5% human rejection rate."
            if "2 yr" in exp
            else "- Practice operating 3 to 5 assigned AI agents daily using verified L3 Playbooks, Claim Ledger, and strict HITL queues."
        )
    )

    doc_md = f"""# RKS Global AI Consulting Pvt. Ltd. — 15-Day Onboarding & Role Training Manual

**Role:** {title} (`{role_key}`)  
**Experience Tier:** {exp}  
**Department & Pod Seat:** `{dept}` (Supervisory Seat `{bp['recommended_seat']}`)  
**Onboarding Cohort:** {candidate_name} (Planned Cohort Size: {headcount} • Target Readiness: **10–15 Days**)  
**Assigned AI Agents to Supervise:** `{agents_csv}` ({bp['agent_leverage_target']})

---

## 1. Where You Will Be Utilized in RKS
{bp['where_utilized']}

---

## 2. Mandatory Skills & Tools Checklist
{skills_md}

---

## 3. Structured 15-Day Training & Onboarding Curriculum

### Phase 1 (Days 1–2): RKS AI Automation OS & Governance Foundations
- Complete login setup inside **RKS Command Center** (`{bp['recommended_seat']}` permissions only).
- Read **Official Training Manual** (`Division 9 -> Official Training Manual`).
- Learn RKS Non-Negotiable Rules:
  1. **Zero Unauthorized External Actions:** Emails, WhatsApp, Social Posts, Proposals, Quotations, JDs, Offers, GST Filings, and Prod Deploys require HITL approval.
  2. **INR 50,000 Monthly Cost Discipline:** Prefer `free_first` / `deterministic` / cache / ₹0 pre-filters before paid LLM calls.
  3. **Strict Isolation:** Never access or modify excluded repositories/channels.

### Phase 2 (Days 3–5): Hands-On AI Agent & Skill Playbook Training
- Master your assigned agents: `{agents_csv}`.
- Study active `L3_KNOWLEDGE` playbooks & `SKL-*` frameworks for `{dept}` (`GET /api/v1/enterprise/skills`).
- Practice **Agent-to-Agent Peer Training**: review peer-trained `AgentVersion` diffs and `AgentEvalSuite` results without modifying permissions.

### Phase 3 (Days 6–10): Guided Production Shadowing & Sprint Execution
{focus_days_6_10}
- Verify all deliverables via Claim Verification Ledger, SEO/QA checks, or Git worktree tests before submitting to Approval Inbox.

### Phase 4 (Days 11–15): Live KPI Certification & Graduation
- **Target Output SLA:** Handle `{bp['agent_leverage_target']}` cleanly with audit trail compliance.
- **Quality Benchmark:** Zero secret leaks, zero unverified pricing/GST claims, and `< 5%` approval rejection rate.
- Sign-off by Pod Lead & Founder (`H01`) -> transition into live client billing Pod!
"""
    return {
        "role_key": role_key,
        "role_title": title,
        "department_code": dept,
        "experience_band": exp,
        "recommended_seat": bp["recommended_seat"],
        "agents_supervised": bp["agents_supervised"],
        "markdown": doc_md,
    }


async def analyze_workforce_demand(db: AsyncSession, tenant_id: str) -> dict[str, Any]:
    """Inspect real DB workload & team telemetry to recommend exact 10-15 day hiring needs by Experience & Dept."""
    active_humans = await db.scalar(
        select(func.count(User.id)).where(User.tenant_id == tenant_id, User.is_active.is_(True), User.deleted_at.is_(None))
    ) or 0
    open_leads = await db.scalar(
        select(func.count(BusinessLead.id)).where(BusinessLead.tenant_id == tenant_id, BusinessLead.deleted_at.is_(None))
    ) or 0
    dat_projects = await db.scalar(
        select(func.count(Project.id)).where(Project.tenant_id == tenant_id, Project.department_code == "DAT", Project.deleted_at.is_(None))
    ) or 0
    dev_projects = await db.scalar(
        select(func.count(Project.id)).where(Project.tenant_id == tenant_id, Project.department_code == "DEV", Project.deleted_at.is_(None))
    ) or 0
    campaigns = await db.scalar(
        select(func.count(Campaign.id)).where(Campaign.tenant_id == tenant_id, Campaign.deleted_at.is_(None))
    ) or 0
    open_tickets = await db.scalar(
        select(func.count(SupportTicket.id)).where(SupportTicket.tenant_id == tenant_id, SupportTicket.deleted_at.is_(None))
    ) or 0
    invoices = await db.scalar(
        select(func.count(Invoice.id)).where(Invoice.tenant_id == tenant_id, Invoice.deleted_at.is_(None))
    ) or 0
    total_agents = await db.scalar(select(func.count(Agent.id)).where(Agent.tenant_id == tenant_id)) or 100

    recommendations: list[dict[str, Any]] = []

    def _add_rec(key: str, count: int, priority: str, reason: str) -> None:
        bp = ROLE_BLUEPRINTS[key]
        recommendations.append(
            {
                "role_key": key,
                "role_title": bp["role_title"],
                "department_code": bp["department_code"],
                "experience_band": bp["experience_band"],
                "recommended_seat": bp["recommended_seat"],
                "headcount_needed": count,
                "hire_window": "10-15 Days",
                "priority": priority,
                "trigger_reason": reason,
                "where_utilized": bp["where_utilized"],
                "required_skills": bp["required_skills"],
                "agents_supervised": bp["agents_supervised"],
                "agent_leverage_target": bp["agent_leverage_target"],
            }
        )

    # Core January Pod Launch baseline + live telemetry escalation
    if int(active_humans) < 13:
        _add_rec("LEAD-DAT-5Y", 1, "P0_IMMEDIATE", f"Only {active_humans} human active; Pod A needs 1 Fabric/Data Lead (5-10y) to supervise DAT-001..010 & 5 Freshers.")
        _add_rec("LEAD-DEV-5Y", 1, "P0_IMMEDIATE", f"Only {active_humans} human active; Pod B needs 1 Engineering/AI Lead (5-10y) to supervise DEV-001..015 & 5 Freshers.")
        _add_rec("FRESH-SAL-0Y", 4, "P0_IMMEDIATE", "January 10-Fresher Cohort: 4 Sales/Lead AI Operators needed within 10-15 days to feed CRM pipeline (1:5 -> 1:10 ratio).")
        _add_rec("FRESH-MKT-0Y", 3, "P0_IMMEDIATE", "January 10-Fresher Cohort: 3 Marketing/SEO/Media Studio Operators needed to run daily AEO & social drafts.")
        _add_rec("FRESH-DEV-0Y", 3, "P0_IMMEDIATE", f"January 10-Fresher Cohort: 3 Junior Engineering/Data QA/Support Operators (tickets={open_tickets}).")

    if int(open_leads) >= 3 or int(active_humans) >= 13:
        _add_rec("MID-SAL-2Y", 2, "P1_SCALE", f"Pipeline workload ({open_leads} live leads) justifies 2-Year Pre-Sales/Proposal Specialists for faster quote turnarounds.")
    if int(dat_projects) >= 1 or int(active_humans) >= 13:
        _add_rec("MID-DAT-2Y", 2, "P1_SCALE", f"Active Data/Fabric delivery ({dat_projects} projects) requires 2-Year Power BI / ETL Specialists.")
    if int(dev_projects) >= 1 or int(active_humans) >= 13:
        _add_rec("MID-DEV-2Y", 2, "P1_SCALE", f"Active Software/AI delivery ({dev_projects} projects) requires 2-Year FastAPI/Next.js Engineers.")

    # Existing onboarding training docs + notifications
    training_docs = (
        await db.scalars(
            select(MemoryEntry)
            .where(
                MemoryEntry.tenant_id == tenant_id,
                MemoryEntry.partition == "onboarding_training",
                MemoryEntry.is_active.is_(True),
                MemoryEntry.deleted_at.is_(None),
            )
            .order_by(MemoryEntry.updated_at.desc())
            .limit(25)
        )
    ).all()

    hiring_alerts = (
        await db.scalars(
            select(Notification)
            .where(Notification.tenant_id == tenant_id, Notification.seat_code == "H01")
            .order_by(Notification.created_at.desc())
            .limit(15)
        )
    ).all()

    by_exp = {"0-1 yr (Fresher)": 0, "2 yr": 0, "5-10 yr (Lead)": 0}
    for r in recommendations:
        by_exp[r["experience_band"]] = by_exp.get(r["experience_band"], 0) + r["headcount_needed"]

    return {
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "live_telemetry": {
            "active_humans": int(active_humans),
            "total_agents": int(total_agents),
            "open_leads": int(open_leads),
            "dat_projects": int(dat_projects),
            "dev_projects": int(dev_projects),
            "campaigns": int(campaigns),
            "open_tickets": int(open_tickets),
            "invoices": int(invoices),
        },
        "headcount_needed_summary": {
            "total_needed": sum(by_exp.values()),
            "by_experience": by_exp,
            "target_onboarding_sla": "10-15 Days",
        },
        "recommendations": recommendations,
        "available_roles": [
            {"role_key": k, "role_title": v["role_title"], "department_code": v["department_code"], "experience_band": v["experience_band"]}
            for k, v in ROLE_BLUEPRINTS.items()
        ],
        "generated_training_docs": [
            {
                "id": d.id,
                "title": d.title,
                "summary": d.summary_text,
                "created_at": d.created_at.isoformat() if d.created_at else None,
            }
            for d in training_docs
        ],
        "founder_hiring_alerts": [
            {
                "id": n.id,
                "title": n.title,
                "body": n.body,
                "created_at": n.created_at.isoformat(),
            }
            for n in hiring_alerts
        ],
    }


async def dispatch_hiring_update_and_training_pack(
    db: AsyncSession,
    tenant_id: str,
    actor_user_id: str,
    role_key: str,
    candidate_name: str = "New Hire",
    headcount: int = 1,
    create_jd_approval: bool = True,
) -> dict[str, Any]:
    """Notify Founder H01 of 10-15 day hiring need, draft JD+Approval (if enabled), and generate 15-Day Training Doc."""
    doc_info = render_role_training_document(role_key=role_key, candidate_name=candidate_name, headcount=headcount)
    bp = ROLE_BLUEPRINTS[role_key]

    # 1. Store complete 15-Day Training Document inside L3_KNOWLEDGE
    mem_res = await store_memory_entry(
        db=db,
        tenant_id=tenant_id,
        title=f"15-Day Training Manual: {doc_info['role_title']} ({candidate_name})",
        raw_text=doc_info["markdown"],
        layer="L3_KNOWLEDGE",
        partition="onboarding_training",
        access_scope="internal",
        provenance={"source_type": "workforce_planner", "role_key": role_key, "user_id": actor_user_id},
        confidence_score=0.92,
        sync_to_knowledge_base=True,
    )

    # 2. Dispatch automated in-app Notification update to Founder (H01) for 10-15 day hiring action
    notif = Notification(
        tenant_id=tenant_id,
        seat_code="H01",
        channel="in_app",
        title=f"10-15 Day Hiring & Training Ready: {headcount}x {doc_info['role_title']} [{doc_info['experience_band']}]",
        body=(
            f"Department: {doc_info['department_code']} | Seat: {doc_info['recommended_seat']} | "
            f"Utilization: {bp['where_utilized']} | Skills: {'; '.join(bp['required_skills'][:2])} | "
            f"15-Day Training Doc ID: {mem_res['id']}"
        ),
    )
    db.add(notif)
    await db.flush()

    job_opening_id = None
    approval_id = None
    if create_jd_approval:
        hr002 = await db.scalar(select(Agent).where(Agent.tenant_id == tenant_id, Agent.agent_code == "HR-002"))
        job = JobOpening(
            tenant_id=tenant_id,
            title=f"{doc_info['role_title']} ({doc_info['experience_band']})",
            department_code=doc_info["department_code"],
            jd_markdown=doc_info["markdown"],
            status="pending_hr_approval",
        )
        db.add(job)
        await db.flush()
        job_opening_id = job.id
        if hr002:
            app_req = await create_approval_request(
                db=db,
                tenant_id=tenant_id,
                requesting_agent=hr002,
                requested_action=f"Approve 10-15 Day Hiring Requisition ({headcount}x {doc_info['role_title']})",
                action_category="jd_publish",
                business_reason="Automated Workforce Demand Analyzer triggered a 10-15 day hiring & onboarding package.",
                supporting_data={
                    "role_key": role_key,
                    "experience_band": doc_info["experience_band"],
                    "headcount": headcount,
                    "department_code": doc_info["department_code"],
                    "job_opening_id": job_opening_id,
                    "training_doc_memory_id": mem_res["id"],
                },
            )
            approval_id = app_req.id

    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="user",
            actor_id=actor_user_id,
            action="workforce_plan.hiring_and_training_dispatched",
            resource_type="memory_entry",
            resource_id=str(mem_res["id"]),
            metadata_json={
                "role_key": role_key,
                "experience_band": doc_info["experience_band"],
                "headcount": headcount,
                "job_opening_id": job_opening_id,
                "approval_id": approval_id,
            },
        )
    )
    await db.commit()

    return {
        "status": "dispatched_for_10_to_15_day_hiring",
        "role_key": role_key,
        "role_title": doc_info["role_title"],
        "experience_band": doc_info["experience_band"],
        "department_code": doc_info["department_code"],
        "headcount": headcount,
        "notification_id": notif.id,
        "job_opening_id": job_opening_id,
        "approval_id": approval_id,
        "training_doc_memory_id": mem_res["id"],
        "training_markdown": doc_info["markdown"],
    }


async def run_automated_staffing_cycle(
    db: AsyncSession,
    tenant_id: str,
    actor_user_id: str,
) -> dict[str, Any]:
    """Automatically analyze live company demand, pick top P0/P1 experience gap, notify Founder H01 & prepare training pack."""
    demand = await analyze_workforce_demand(db, tenant_id)
    recs = demand["recommendations"]
    if not recs:
        return {"triggered": False, "detail": "No immediate hiring gap detected.", "demand": demand}

    top_rec = recs[0]
    pack = await dispatch_hiring_update_and_training_pack(
        db=db,
        tenant_id=tenant_id,
        actor_user_id=actor_user_id,
        role_key=top_rec["role_key"],
        candidate_name="Priority 10-15 Day Hire Cohort",
        headcount=top_rec["headcount_needed"],
        create_jd_approval=True,
    )
    return {
        "triggered": True,
        "selected_gap": top_rec,
        "dispatched_pack": pack,
        "total_needed": demand["headcount_needed_summary"]["total_needed"],
    }


async def build_rolling_15_day_plan(db: AsyncSession, tenant_id: str) -> dict[str, Any]:
    """Always generate an up-to-date next 15-day execution blueprint anchored from tomorrow through Day +15."""
    today = datetime.now(timezone.utc).date()
    start_day = today + timedelta(days=1)
    end_day = today + timedelta(days=15)

    pending_approvals = int(
        await db.scalar(
            select(func.count(Approval.id)).where(
                Approval.tenant_id == tenant_id, Approval.status == "pending"
            )
        )
        or 0
    )
    open_leads = int(
        await db.scalar(
            select(func.count(BusinessLead.id)).where(
                BusinessLead.tenant_id == tenant_id, BusinessLead.deleted_at.is_(None)
            )
        )
        or 0
    )
    active_projects = int(
        await db.scalar(
            select(func.count(Project.id)).where(
                Project.tenant_id == tenant_id, Project.deleted_at.is_(None)
            )
        )
        or 0
    )
    open_invoices = int(
        await db.scalar(
            select(func.count(Invoice.id)).where(
                Invoice.tenant_id == tenant_id, Invoice.deleted_at.is_(None)
            )
        )
        or 0
    )
    active_users = int(
        await db.scalar(
            select(func.count(User.id)).where(
                User.tenant_id == tenant_id, User.is_active.is_(True), User.deleted_at.is_(None)
            )
        )
        or 0
    )
    research_briefs = int(
        await db.scalar(
            select(func.count(MemoryEntry.id)).where(
                MemoryEntry.tenant_id == tenant_id,
                MemoryEntry.partition == "market_product_research",
                MemoryEntry.deleted_at.is_(None),
            )
        )
        or 0
    )
    demand = await analyze_workforce_demand(db, tenant_id)
    hires_needed = demand["headcount_needed_summary"]["total_needed"]
    top_hire = demand["recommendations"][0] if demand["recommendations"] else None

    def _span(d_from: int, d_to: int) -> str:
        s = today + timedelta(days=d_from)
        e = today + timedelta(days=d_to)
        return f"Days {d_from}-{d_to} ({s.strftime('%d %b')} - {e.strftime('%d %b %Y')})"

    blocks = [
        {
            "window": _span(1, 3),
            "phase": "Foundation, Logins, Approvals & Peer-Training Calibration",
            "owner": "Admin (H01) • VP • HR (H10)",
            "target_module": "settings",
            "steps": [
                f"Verify active team logins ({active_users} registered): assign User IDs & temporary passwords to VP, HR & Pod Leads in Division 8 -> Settings (or Division 6 -> HR Tab 5), forcing first-login password reset & profile completion.",
                f"Review and clear {pending_approvals} pending request(s) in Division 1 -> Approval Inbox so autonomous drafts move cleanly.",
                "Trigger MGT-001 -> Peer-Training Cycle (`Division 1 -> Dynamic Startup Model`) so Wave-1 SAL/MGT/DEV agents calibrate verified L3/L4 playbooks at ₹0.00 AI cost.",
            ],
        },
        {
            "window": _span(4, 6),
            "phase": "Demand Gen (Marketing First) & Global Lead Pipeline (WF01-WF08)",
            "owner": "MKT-001 • SAL-001 • Seat H03/H04",
            "target_module": "marketing",
            "steps": [
                "Run ₹0 Deterministic SEO/AEO Site Audit (`Division 2 -> Marketing`) on rksglobal.co.in and draft 2 LinkedIn / Media Studio Reel storyboards gated by H04/H01 HITL.",
                f"Grow CRM pipeline (currently {open_leads} persisted lead(s)): run Sales-to-Quotation Pipeline (`Division 2 -> Sales CRM`) for India, USA & UK AI/Fabric/Power BI targets.",
                "Export INR/USD/GBP Commercial Quotation PDFs (`Division 2 -> Quotations`) and approve outreach drafts in Approval Inbox.",
            ],
        },
        {
            "window": _span(7, 9),
            "phase": "Advance 10-15 Day Hiring Trigger & Auto-Generated Role Training Packs",
            "owner": "HR (H10) • VP • Founder (H01)",
            "target_module": "hr",
            "steps": [
                f"Run Automated Staffing Demand Check (`Division 6 -> Talent, JDs & Offers -> Tab 1`): system currently identifies {hires_needed} hire(s) needed ({top_hire['role_title'] if top_hire else 'balanced pod'}).",
                "Approve HR-002 Hiring Requisitions & auto-generated 15-Day Role Training Manuals (`.md`), giving recruiters 10-15 days to onboard the upcoming cohort.",
                "Review/update department Job Descriptions & restricted H01/H10 Offer Letters for incoming freshers (0-1y), 2-yr specialists & 5-10y Leads.",
            ],
        },
        {
            "window": _span(10, 12),
            "phase": "Client Delivery (WF09-WF10) & RND-008 Global Product Radar Review",
            "owner": "DEV/DAT Leads (H06/H07) • RND-008 -> H01",
            "target_module": "research",
            "steps": [
                f"Track Software & Fabric/BI execution across {active_projects} project(s) (`Division 3 -> Delivery & Engineering`), accepting QA-verified delivery milestones cleanly.",
                f"Open `Division 7 -> Market Research, R&D & OPC` ({research_briefs} saved brief(s)): instruct RND-008 to scan Voice AI, Fabric BI Copilot, WhatsApp CRM, Astro AI or custom SaaS opportunities with investment/revenue/growth models.",
                "Founder / Executive Director (H01) decides GO / HOLD / REJECT on top budget-fit SaaS MVP tracks (creating HITL `product_launch_investment` approval before spending build capital).",
            ],
        },
        {
            "window": _span(13, 15),
            "phase": "Finance, GST Compliance, ₹50K FinOps Audit & Next 15-Day Rollover",
            "owner": "Finance (H08) • MGT-008 • Admin (H01)",
            "target_module": "finance",
            "steps": [
                f"Prepare milestone GST Invoices & trigger WF12 AR Payment Follow-ups (`Division 5 -> Invoicing, AR & GST`; {open_invoices} invoice(s) recorded).",
                "Check GST Return Filing Calendar (`GSTR-1 / GSTR-3B / GSTR-9`), confirm ARN/doc references manually (`H08/H01`), and verify `₹50,000` monthly ceiling in Budget & FinOps.",
                "Run Backup/DR & Security Audit Log check (`Division 8`), then regenerate this Rolling 15-Day Plan (`Days 16-30`) in advance for the next fortnight.",
            ],
        },
    ]

    return {
        "generated_on": today.isoformat(),
        "window_start": start_day.isoformat(),
        "window_end": end_day.isoformat(),
        "always_in_advance_rule": "Dynamic rolling window anchored at Tomorrow (Day +1) through Day +15 from live DB telemetry.",
        "live_context": {
            "pending_approvals": pending_approvals,
            "open_leads": open_leads,
            "active_projects": active_projects,
            "open_invoices": open_invoices,
            "active_users": active_users,
            "staffing_headcount_needed": hires_needed,
            "research_briefs_count": research_briefs,
        },
        "blocks": blocks,
    }
