"""Idempotent database seeder for 10 seats, 10 departments, 100 agents, providers, and workflows."""

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.agents.enterprise_seed import seed_enterprise_extensions
from backend.agents.seed_data import (
    DEPARTMENTS,
    HUMAN_SEATS,
    INTEGRATIONS_SEED,
    MODEL_PROVIDERS_SEED,
    PERMISSIONS_CATALOG,
    SEAT_PERMISSION_MAP,
    build_agent_definitions,
)
from backend.core.config import get_settings
from backend.orchestration.mcp_registry import DEFAULT_MCP_SERVERS
from backend.models.admin_hr import AdmGstReminder, AdmTaskRegistry
from backend.models.commercial import (
    CorporateComplianceItem,
    Product,
    RateCard,
    ServiceCatalogItem,
)
from backend.models.governance import BudgetPolicy, Integration, ModelProvider
from backend.models.identity import (
    Department,
    Permission,
    Role,
    RolePermission,
    SystemSetting,
    User,
    UserRole,
)
from backend.models.orchestration import WorkflowDefinition
from backend.models.workforce import (
    Agent,
    AgentPermission,
    AgentSchedule,
    AgentTool,
    AgentVersion,
)
from backend.security.auth import hash_password

DEFAULT_WORKFLOWS: list[dict[str, Any]] = [
    {"code": "WF01", "name": "Lead Discovery", "department_code": "SAL", "engine_type": "n8n_langgraph"},
    {"code": "WF02", "name": "Lead Qualification & Research", "department_code": "SAL", "engine_type": "langgraph"},
    {"code": "WF03", "name": "CRM Registration", "department_code": "SAL", "engine_type": "n8n_langgraph"},
    {"code": "WF04", "name": "Email Outreach Approval", "department_code": "SAL", "engine_type": "langgraph"},
    {"code": "WF05", "name": "Sales Follow-up", "department_code": "SAL", "engine_type": "n8n_langgraph"},
    {"code": "WF06", "name": "Meeting Scheduling", "department_code": "SAL", "engine_type": "n8n_langgraph"},
    {"code": "WF07", "name": "Proposal Generation", "department_code": "SAL", "engine_type": "langgraph"},
    {"code": "WF08", "name": "Quotation Generation", "department_code": "SAL", "engine_type": "langgraph"},
    {"code": "WF09", "name": "Client Onboarding", "department_code": "SUP", "engine_type": "n8n_langgraph"},
    {"code": "WF10", "name": "Project Management & Delivery", "department_code": "DEV", "engine_type": "langgraph"},
    {"code": "WF11", "name": "Invoice Preparation (HITL)", "department_code": "FIN", "engine_type": "langgraph"},
    {"code": "WF12", "name": "Payment Follow-up", "department_code": "FIN", "engine_type": "n8n_langgraph"},
    {"code": "WF13", "name": "Customer Support Resolution", "department_code": "SUP", "engine_type": "langgraph"},
    {"code": "WF14", "name": "Marketing Content & Media Studio", "department_code": "MKT", "engine_type": "n8n_langgraph"},
    {"code": "WF15", "name": "Management Executive Reporting", "department_code": "MGT", "engine_type": "langgraph"},
]

SERVICE_CATALOG_SEED: list[dict[str, Any]] = [
    {"code": "SVC-DATA-ENG", "vertical": "Data Engineering", "name": "SQL, SSIS & Medallion ETL/ELT Pipeline Implementation", "delivery_model": "fixed_price", "base_price_inr": 250000.0},
    {"code": "SVC-MS-FABRIC", "vertical": "Microsoft Fabric", "name": "Microsoft Fabric Lakehouse, Warehouse & OneLake Migration", "delivery_model": "fixed_price", "base_price_inr": 450000.0},
    {"code": "SVC-POWERBI-SSRS", "vertical": "Business Intelligence", "name": "Power BI Semantic Modeling & SSRS Migration", "delivery_model": "fixed_price", "base_price_inr": 200000.0},
    {"code": "SVC-ENTERPRISE-AI", "vertical": "Enterprise AI", "name": "Private RAG & Enterprise Document Intelligence Platform", "delivery_model": "fixed_price", "base_price_inr": 400000.0},
    {"code": "SVC-AI-AUTO", "vertical": "AI Automation", "name": "Multi-Agent & Self-Hosted n8n Business Workflow Automation", "delivery_model": "retainer", "base_price_inr": 150000.0},
    {"code": "SVC-SW-DEV", "vertical": "Software Development", "name": "Full-Stack Enterprise Web Application (Next.js + FastAPI)", "delivery_model": "fixed_price", "base_price_inr": 350000.0},
    {"code": "SVC-AI-CONSULT", "vertical": "AI Consulting", "name": "Enterprise AI Architecture & Strategy Advisory", "delivery_model": "retainer", "base_price_inr": 120000.0},
    {"code": "SVC-DATA-MIGRATION", "vertical": "Data Engineering", "name": "Azure Data Factory, Databricks/PySpark & ERP/CRM/HRMS Migration", "delivery_model": "fixed_price", "base_price_inr": 320000.0},
    {"code": "SVC-SAAS-PLATFORM", "vertical": "Software Development", "name": "Multi-Tenant Enterprise SaaS & AI Management Portals", "delivery_model": "fixed_price", "base_price_inr": 500000.0},
    {"code": "SVC-AI-TRAINING", "vertical": "AI Training & Consulting", "name": "Generative AI & Agentic AI Hands-On Training + Implementation Sprint", "delivery_model": "fixed_price", "base_price_inr": 180000.0},
]

RATE_CARDS_SEED: list[dict[str, Any]] = [
    {"code": "RC-ARCH", "role_title": "Principal AI / Fabric Architect", "vertical": "Architecture", "hourly_rate_inr": 4500.0, "hourly_rate_usd": 60.0, "monthly_retainer_inr": 280000.0},
    {"code": "RC-DATA-ENG", "role_title": "Senior Data & Fabric Engineer", "vertical": "Data Engineering", "hourly_rate_inr": 3000.0, "hourly_rate_usd": 42.0, "monthly_retainer_inr": 190000.0},
    {"code": "RC-AI-DEV", "role_title": "AI & Full-Stack Engineer", "vertical": "Enterprise AI", "hourly_rate_inr": 3200.0, "hourly_rate_usd": 45.0, "monthly_retainer_inr": 210000.0},
    {"code": "RC-BI-DEV", "role_title": "Power BI / SSRS Specialist", "vertical": "Business Intelligence", "hourly_rate_inr": 2400.0, "hourly_rate_usd": 34.0, "monthly_retainer_inr": 150000.0},
    {"code": "RC-SAAS-LEAD", "role_title": "Principal SaaS & Enterprise Portal Architect", "vertical": "Software & SaaS", "hourly_rate_inr": 3800.0, "hourly_rate_usd": 52.0, "monthly_retainer_inr": 240000.0},
    {"code": "RC-AI-TRAINER", "role_title": "GenAI & Agentic AI Corporate Trainer / Implementation Lead", "vertical": "AI Training & Enablement", "hourly_rate_inr": 4000.0, "hourly_rate_usd": 55.0, "monthly_retainer_inr": 250000.0},
]

PRODUCTS_SEED: list[dict[str, Any]] = [
    {"code": "PROD-AUTO-OS", "name": "RKS AI Automation OS", "category": "Operating System", "integration_mode": "core_platform", "pricing_model": "internal_first_saas", "roadmap_summary": "100-agent autonomous enterprise platform"},
    {"code": "PROD-MEDIA-STUDIO", "name": "RKS AI Media Studio 2.0", "category": "Media & Content", "integration_mode": "independent_rest_api", "pricing_model": "internal_and_saas", "roadmap_summary": "Independent FFmpeg storytelling & vertical reels studio"},
    {"code": "PROD-RAG-ENT", "name": "RKS RAG / Enterprise AI", "category": "Document Intelligence", "integration_mode": "shared_core_isolated_data", "pricing_model": "enterprise_license", "roadmap_summary": "pgvector enterprise RAG with citation & untrusted input isolation"},
    {"code": "PROD-WF-SOL", "name": "RKS Workflow Solutions", "category": "n8n Automation", "integration_mode": "n8n_template_pack", "pricing_model": "fixed_plus_retainer", "roadmap_summary": "Productized WF01-WF15 business automation templates"},
    {"code": "PROD-AGENT-SOL", "name": "AI Agent Solutions", "category": "Vertical Agents", "integration_mode": "agent_runtime_pack", "pricing_model": "saas_subscription", "roadmap_summary": "Reusable industry-neutral agent workflows"},
]

OPC_COMPLIANCE_SEED: list[dict[str, Any]] = [
    {"code": "OPC-01-ELIGIBILITY", "title": "Review current Pvt. Ltd. shareholding & OPC eligibility", "authority": "MCA / CS", "notes": "Read-only assessment; no entity change without Founder sign-off."},
    {"code": "OPC-02-TAX-CONTINUITY", "title": "Assess GST, PAN, bank accounts & DPIIT Startup continuity impact", "authority": "CA / Tax", "notes": "Verify statutory continuity prior to any filing."},
    {"code": "OPC-03-BOARD-FILINGS", "title": "Prepare MCA board resolution & statutory documentation checklist", "authority": "MCA / Legal", "notes": "Requires formal legal approval and Founder authorization."},
]

ADM_TASKS_SEED: list[dict[str, Any]] = [
    {"code": "ADM-01-COMPANY-INTRO", "title": "Company Introduction Writer", "category": "corporate_docs", "assigned_agent_code": "OPS-004", "status": "active", "description": "Generate and export verified RKS Global AI company profiles (short, detailed, proposal, email, website, presentation)."},
    {"code": "ADM-02-GST-REMINDER", "title": "GST Return Filing Reminder", "category": "finance_compliance", "assigned_agent_code": "FIN-006", "status": "active", "description": "Maintain GSTR-1/GSTR-3B/GSTR-9 calendars, alerts, and escalations without auto-filing."},
    {"code": "ADM-03-WHATSAPP-WRITER", "title": "WhatsApp Response Writer", "category": "communications", "assigned_agent_code": "SUP-003", "status": "active", "description": "Generate English/Hindi WhatsApp responses with tone presets and HITL approval gate."},
    {"code": "ADM-04-INTERN-JD", "title": "Sales Intern Job Description", "category": "hr_recruitment", "assigned_agent_code": "HR-002", "status": "active", "description": "Create and update hiring JDs with HR/Founder approval before publishing."},
    {"code": "ADM-05-OFFER-LETTER", "title": "Offer Letter Management", "category": "hr_onboarding", "assigned_agent_code": "HR-007", "status": "active", "description": "Create, version, approve, and issue employee offer letters under HITL control."},
    {"code": "ADM-06-SHOW-MORE-DISCOVERY", "title": "Additional Show-More Admin/HR Tasks (Pending Discovery)", "category": "extensible_registry", "assigned_agent_code": "HR-001", "status": "pending_discovery", "description": "Placeholder slot for remaining tasks from 'RKS Global AI - Admin HR Account' Show More menu once source files/screenshots are supplied."},
]

_PRIVILEGED_TOOLS = {
    "email_send_approved",
    "proposal_draft",
    "linkedin_publish_approved",
    "ig_publish_approved",
    "media_studio_render",
    "migration_draft",
    "deploy_plan",
    "invoice_draft",
    "gst_workpaper_draft",
    "po_draft",
    "invite_draft",
    "reminder_draft",
}


async def seed_core_organization(db: AsyncSession, tenant_id: str | None = None) -> dict[str, int]:
    """Seed permissions, 10 human seats, 10 departments, 100 agents, providers, integrations, policies."""
    settings = get_settings()
    tid = tenant_id or settings.tenant_id

    # 1. Permissions
    perm_map: dict[str, Permission] = {}
    for code, resource, action, desc in PERMISSIONS_CATALOG:
        perm = await db.scalar(select(Permission).where(Permission.code == code))
        if not perm:
            perm = Permission(code=code, resource=resource, action=action, description=desc)
            db.add(perm)
            await db.flush()
        perm_map[code] = perm

    # 2. 10 Human Supervisory Seats (Roles)
    role_map: dict[str, Role] = {}
    for seat in HUMAN_SEATS:
        role = await db.scalar(
            select(Role).where(Role.tenant_id == tid, Role.code == seat["code"])
        )
        if not role:
            role = Role(
                tenant_id=tid,
                code=seat["code"],
                name=seat["name"],
                seat_number=seat["code"],
                description=seat["description"],
                is_supervisory_seat=True,
            )
            db.add(role)
            await db.flush()
        role_map[seat["code"]] = role

        allowed_perms = SEAT_PERMISSION_MAP.get(seat["code"], [])
        if "*" in allowed_perms:
            target_perms = list(perm_map.values())
        else:
            target_perms = [perm_map[p] for p in allowed_perms if p in perm_map]
        for perm in target_perms:
            exists = await db.scalar(
                select(RolePermission).where(
                    RolePermission.role_id == role.id, RolePermission.permission_id == perm.id
                )
            )
            if not exists:
                db.add(RolePermission(role_id=role.id, permission_id=perm.id))

    # 3. 10 Departments
    dept_map: dict[str, Department] = {}
    for dept_cfg in DEPARTMENTS:
        dept = await db.scalar(
            select(Department).where(Department.tenant_id == tid, Department.code == dept_cfg["code"])
        )
        if not dept:
            dept = Department(tenant_id=tid, **dept_cfg)
            db.add(dept)
            await db.flush()
        dept_map[dept_cfg["code"]] = dept

    # 4. Exactly 100 Specialized Agents
    agent_defs = build_agent_definitions()
    poc_only = settings.poc_allowlist_enabled
    poc_set = settings.poc_allowed_agent_set
    created_agents = 0
    for spec in agent_defs:
        dept = dept_map[spec["department_code"]]
        is_poc_paused = poc_only and (spec["agent_code"] not in poc_set)
        agent = await db.scalar(
            select(Agent).where(Agent.tenant_id == tid, Agent.agent_code == spec["agent_code"])
        )
        if not agent:
            agent = Agent(
                tenant_id=tid,
                agent_code=spec["agent_code"],
                name=spec["name"],
                department_id=dept.id,
                department_code=spec["department_code"],
                manager_agent_code=spec["manager_agent_code"],
                supervisor_seat_code=spec["supervisor_seat_code"],
                execution_type=spec["execution_type"],
                permission_level=spec["permission_level"],
                model_preference=spec["model_preference"],
                monthly_budget_inr=spec["monthly_budget_inr"],
                timeout_seconds=spec["timeout_seconds"],
                retry_policy_json=spec["retry_policy"],
                is_active=spec["is_active"],
                is_paused=is_poc_paused,
                status="paused" if is_poc_paused else "idle",
            )
            db.add(agent)
            await db.flush()
            created_agents += 1

            db.add(
                AgentVersion(
                    agent_id=agent.id,
                    version=1,
                    job_description=spec["job_description"],
                    system_instructions=spec["system_instructions"],
                    input_schema_json=spec["input_schema"],
                    output_schema_json=spec["output_schema"],
                    evaluation_criteria_json=spec["evaluation_criteria"],
                    is_current=True,
                    created_by="system_seed",
                )
            )
            for tool_name in spec["allowed_tools"]:
                requires_hitl = tool_name in _PRIVILEGED_TOOLS or spec["permission_level"] == "L4_PRIVILEGED_HITL"
                db.add(
                    AgentTool(
                        agent_id=agent.id,
                        tool_name=tool_name,
                        tool_category="privileged" if requires_hitl else "standard",
                        risk_tier="high" if requires_hitl else "low",
                        requires_approval=requires_hitl,
                        is_enabled=True,
                    )
                )
            db.add(
                AgentPermission(
                    agent_id=agent.id,
                    resource=f"dept:{spec['department_code'].lower()}",
                    action=spec["permission_level"].lower(),
                    scope_json={"department": spec["department_code"]},
                    effect="allow",
                )
            )
            if spec["execution_type"] == "scheduled":
                # Keep all 100 agents registered; enable Wave-1 (MGT/SAL) + RND-008, or strictly POC allowlist if enabled.
                sched_enabled = (
                    (spec["agent_code"] in poc_set)
                    if poc_only
                    else (spec["department_code"] in {"MGT", "SAL"} or spec["agent_code"] == "RND-008")
                )
                db.add(
                    AgentSchedule(
                        tenant_id=tid,
                        agent_id=agent.id,
                        cron_expr="0 9 * * *",
                        timezone="Asia/Kolkata",
                        payload_json={"objective": f"Run scheduled cycle for {spec['agent_code']}"},
                        is_enabled=sched_enabled,
                    )
                )
        else:
            if spec["agent_code"] == "RND-008":
                # Ensure dedicated Executive Market Research agent stays directly assigned to H01 & MGT-001
                agent.name = spec["name"]
                agent.supervisor_seat_code = "H01"
                agent.manager_agent_code = "MGT-001"
            if poc_only:
                agent.is_paused = is_poc_paused
                agent.status = "paused" if is_poc_paused else "idle"
            sched = await db.scalar(
                select(AgentSchedule).where(AgentSchedule.agent_id == agent.id)
            )
            if sched:
                if poc_only:
                    sched.is_enabled = spec["agent_code"] in poc_set
                elif spec["agent_code"] == "RND-008" and not sched.is_enabled:
                    sched.is_enabled = True

    # 5. Model Providers (credential flags strictly reflect actual env config)
    cred_flags = {
        "deterministic": True,
        "gemini": bool(settings.gemini_api_key),
        "openai": bool(settings.openai_api_key),
        "deepseek": bool(settings.deepseek_api_key),
        "groq": bool(settings.groq_api_key),
        "openrouter": bool(settings.openrouter_api_key),
        "ollama": bool(settings.ollama_base_url),
    }
    for p_cfg in MODEL_PROVIDERS_SEED:
        prov = await db.scalar(select(ModelProvider).where(ModelProvider.code == p_cfg["code"]))
        has_creds = cred_flags.get(p_cfg["code"], False)
        if not prov:
            db.add(
                ModelProvider(
                    code=p_cfg["code"],
                    display_name=p_cfg["display_name"],
                    is_enabled=p_cfg["is_enabled"],
                    has_valid_credentials=has_creds,
                    base_url=p_cfg["base_url"],
                    rate_limit_rpm=p_cfg["rate_limit_rpm"],
                    pricing_json=p_cfg["pricing_json"],
                )
            )
        else:
            prov.has_valid_credentials = has_creds

    # 6. Integrations (never claim connected unless configured)
    integ_configured = {
        "n8n": bool(settings.n8n_base_url and settings.n8n_api_key),
        "rks_media_studio": bool(settings.rks_media_studio_base_url),
        "whatsapp_business": bool(settings.whatsapp_api_url and settings.whatsapp_access_token),
        "email_smtp": bool(settings.smtp_host and settings.smtp_username),
        "google_workspace": bool(settings.google_workspace_credentials_path),
        "github": bool(settings.github_token),
        "aws_s3": bool(settings.aws_s3_bucket),
        "linkedin": bool(settings.linkedin_access_token),
        "instagram": bool(settings.instagram_access_token),
        "accounting_crm": bool(settings.n8n_webhook_secret),
    }
    for icfg in INTEGRATIONS_SEED:
        integ = await db.scalar(
            select(Integration).where(Integration.tenant_id == tid, Integration.code == icfg["code"])
        )
        configured = integ_configured.get(icfg["code"], False)
        if not integ:
            db.add(
                Integration(
                    tenant_id=tid,
                    code=icfg["code"],
                    name=icfg["name"],
                    auth_type=icfg["auth_type"],
                    secret_ref=icfg["secret_ref"],
                    is_enabled=configured,
                    health_status="configured_unchecked" if configured else "unconfigured",
                )
            )

    # 7. Current Month Budget Policy (synchronized with ENV/Secrets configuration on startup)
    billing_month = datetime.now(timezone.utc).strftime("%Y-%m")
    policy = await db.scalar(
        select(BudgetPolicy).where(
            BudgetPolicy.tenant_id == tid, BudgetPolicy.billing_month == billing_month
        )
    )
    if not policy:
        db.add(
            BudgetPolicy(
                tenant_id=tid,
                billing_month=billing_month,
                hard_limit_inr=settings.monthly_budget_hard_limit_inr,
                warning_inr=settings.budget_warning_inr,
                review_inr=settings.budget_review_inr,
                founder_approval_inr=settings.budget_founder_approval_inr,
                daily_limit_inr=settings.daily_budget_limit_inr,
                founder_override_active=False,
                emergency_stop_active=False,
            )
        )
    else:
        policy.hard_limit_inr = settings.monthly_budget_hard_limit_inr
        policy.warning_inr = settings.budget_warning_inr
        policy.review_inr = settings.budget_review_inr
        policy.founder_approval_inr = settings.budget_founder_approval_inr
        policy.daily_limit_inr = settings.daily_budget_limit_inr

    # 8. System Settings
    for key, val in [
        ("global_kill_switch", {"enabled": False, "reason": ""}),
        ("worker_concurrency", {"max_concurrent_tasks": settings.worker_concurrency}),
        ("retention_policy", {"agent_memory_days": 14, "audit_logs_years": 7}),
        ("mcp_servers", {"servers": DEFAULT_MCP_SERVERS}),
    ]:
        setting = await db.scalar(
            select(SystemSetting).where(SystemSetting.tenant_id == tid, SystemSetting.key == key)
        )
        if not setting:
            db.add(SystemSetting(tenant_id=tid, key=key, value_json=val, updated_by="system_seed"))

    # 9. Core Workflow Definitions (WF01-WF15)
    for wf in DEFAULT_WORKFLOWS:
        existing_wf = await db.scalar(
            select(WorkflowDefinition).where(
                WorkflowDefinition.tenant_id == tid, WorkflowDefinition.code == wf["code"]
            )
        )
        if not existing_wf:
            db.add(
                WorkflowDefinition(
                    tenant_id=tid,
                    code=wf["code"],
                    name=wf["name"],
                    department_code=wf["department_code"],
                    engine_type=wf["engine_type"],
                    definition_json={"steps": ["classify", "execute", "verify", "hitl_gate", "commit"]},
                    is_active=True,
                )
            )

    # 10. Service Catalog, Rate Cards, Products Ecosystem & OPC Checklist
    for item in SERVICE_CATALOG_SEED:
        if not await db.scalar(select(ServiceCatalogItem).where(ServiceCatalogItem.tenant_id == tid, ServiceCatalogItem.code == item["code"])):
            db.add(ServiceCatalogItem(tenant_id=tid, **item))
    for rc in RATE_CARDS_SEED:
        if not await db.scalar(select(RateCard).where(RateCard.tenant_id == tid, RateCard.code == rc["code"])):
            db.add(RateCard(tenant_id=tid, **rc))
    for prod in PRODUCTS_SEED:
        if not await db.scalar(select(Product).where(Product.tenant_id == tid, Product.code == prod["code"])):
            db.add(Product(tenant_id=tid, **prod))
    for opc in OPC_COMPLIANCE_SEED:
        if not await db.scalar(select(CorporateComplianceItem).where(CorporateComplianceItem.tenant_id == tid, CorporateComplianceItem.code == opc["code"])):
            db.add(CorporateComplianceItem(tenant_id=tid, **opc))
    for adm in ADM_TASKS_SEED:
        if not await db.scalar(select(AdmTaskRegistry).where(AdmTaskRegistry.tenant_id == tid, AdmTaskRegistry.code == adm["code"])):
            db.add(AdmTaskRegistry(tenant_id=tid, **adm))
    # Seed initial upcoming GST schedule entries cleanly (idempotent)
    now_dt = datetime.now(timezone.utc)
    month_key = now_dt.strftime("%Y-%m")
    for ret_type, due_day in [("GSTR-1", 11), ("GSTR-3B", 20)]:
        if not await db.scalar(select(AdmGstReminder).where(AdmGstReminder.tenant_id == tid, AdmGstReminder.return_type == ret_type, AdmGstReminder.filing_period == month_key)):
            due_dt = now_dt.replace(day=due_day, hour=18, minute=0, second=0, microsecond=0)
            status_val = "overdue" if due_dt < now_dt else "upcoming"
            db.add(AdmGstReminder(tenant_id=tid, return_type=ret_type, filing_period=month_key, due_date=due_dt, status=status_val, notes="Auto-seeded monthly GST return schedule (verification required by H08/H01)."))

    await seed_enterprise_extensions(db, tid)

    await db.commit()
    total_agents = await db.scalar(select(func.count(Agent.id)).where(Agent.tenant_id == tid)) or 0
    return {"created_agents": created_agents, "total_agents": int(total_agents)}


async def ensure_founder_account(
    db: AsyncSession,
    email: str,
    full_name: str,
    password: str,
    tenant_id: str | None = None,
) -> User:
    """Create or return the Founder (H01) account without fabricating extra employees."""
    settings = get_settings()
    tid = tenant_id or settings.tenant_id
    user = await db.scalar(select(User).where(User.tenant_id == tid, User.email == email))
    if not user:
        local_user_id = email.split("@", 1)[0].lower()
        user = User(
            tenant_id=tid,
            username=local_user_id,
            email=email,
            full_name=full_name,
            password_hash=hash_password(password),
            is_active=True,
            is_founder=True,
            org_role="admin",
            job_title="Founder & CEO",
            department_code="MGT",
            experience_band="20+ yr (Founder)",
            profile_summary="Founder & Chief Executive Officer — RKS Global AI Consulting Pvt. Ltd.",
            skills_json=["Enterprise AI Strategy", "Microsoft Fabric", "Data Architecture", "Governance"],
            allowed_modules_json=["*"],
            must_reset_password=False,
        )
        db.add(user)
        await db.flush()

        h01_role = await db.scalar(select(Role).where(Role.tenant_id == tid, Role.code == "H01"))
        if h01_role:
            db.add(UserRole(tenant_id=tid, user_id=user.id, role_id=h01_role.id))
        await db.commit()
    return user


def export_agent_definitions_json(target_path: Path | None = None) -> Path:
    """Write declarative 100-agent JSON catalog to agent_definitions/agents_100.json."""
    out = target_path or Path("agent_definitions/agents_100.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "company": "RKS Global AI Consulting Pvt. Ltd.",
        "total_agents": 100,
        "departments": DEPARTMENTS,
        "human_seats": HUMAN_SEATS,
        "agents": build_agent_definitions(),
    }
    out.write_text(json.dumps(data, indent=2), encoding="utf-8")
    return out
