"""Declarative Agentic OS Kernel (Routing Matrix, Cost Policy & Slash Command Presets)."""

from __future__ import annotations

from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.budgeting.service import get_budget_status
from backend.models.enterprise import SkillDefinition
from backend.models.governance import ModelProvider
from backend.models.workforce import Agent
from backend.orchestration.mcp_registry import list_mcp_servers
from backend.orchestration.mission_engine import launch_mission
from backend.orchestration.seo_auditor import audit_seo_zero_cost
from backend.workflows.department_workflows import (
    run_daily_executive_digest,
    run_marketing_content_workflow,
)

KERNEL_SLASH_PRESETS: list[dict[str, str]] = [
    {
        "command": "/marketing-aeo",
        "label": "Marketing AI-SEO Sprint (SKL-MKT-AI-SEO)",
        "lead_agent": "MKT-004",
        "skill_code": "SKL-MKT-AI-SEO",
        "description": "Draft an AI Overviews & Microsoft Fabric AEO campaign queued for HITL approval.",
    },
    {
        "command": "/seo-audit",
        "label": "₹0 Site SEO & Schema Audit (rksglobal.co.in)",
        "lead_agent": "MKT-004",
        "skill_code": "SKL-MKT-AI-SEO",
        "description": "Run SSRF-guarded ₹0 deterministic SEO/AEO inspection and store issues to L3 Memory.",
    },
    {
        "command": "/sales-mission",
        "label": "AI CEO Sales Pipeline Mission (MGT-001 -> SAL)",
        "lead_agent": "MGT-001",
        "skill_code": "SKL-CRM",
        "description": "Launch hierarchical CEO-to-specialist UK/USA/India enterprise prospecting mission.",
    },
    {
        "command": "/daily-digest",
        "label": "Daily Executive Briefing (WF15)",
        "lead_agent": "OPS-007",
        "skill_code": "SKL-REPORTING",
        "description": "Compile real database telemetry summary across workforce, revenue, and INR 50k cap.",
    },
]

KERNEL_ROUTING_MATRIX: list[dict[str, str]] = [
    {"intent": "SEO / Schema / AEO / AI Overviews", "dept": "MKT", "agents": "MKT-004, MKT-005", "skill": "SKL-MKT-AI-SEO"},
    {"intent": "Cold Email / Outbound Sequence", "dept": "SAL", "agents": "SAL-009, SAL-010", "skill": "SKL-MKT-COLD-EMAIL"},
    {"intent": "LinkedIn / Instagram / Media Studio Storyboard", "dept": "MKT", "agents": "MKT-006, MKT-008, MKT-009", "skill": "SKL-MKT-SOCIAL"},
    {"intent": "Competitor Alternatives / Battlecard", "dept": "MKT", "agents": "MKT-003, RND-004", "skill": "SKL-MKT-COMPETITOR"},
    {"intent": "Enterprise AI / Fabric / Quotation", "dept": "SAL", "agents": "SAL-002..011, DAT-004", "skill": "SKL-CRM"},
    {"intent": "Code / QA / Security / Playwright MCP", "dept": "DEV", "agents": "DEV-002, DEV-006, DEV-012", "skill": "SKL-CODING"},
]


async def get_agentic_kernel_overview(db: AsyncSession, tenant_id: str) -> dict[str, Any]:
    """Return declarative OS Kernel state grounded in live DB counts."""
    agent_count = await db.scalar(select(func.count(Agent.id)).where(Agent.tenant_id == tenant_id)) or 0
    skill_count = await db.scalar(select(func.count(SkillDefinition.id)).where(SkillDefinition.tenant_id == tenant_id)) or 0
    providers = (await db.scalars(select(ModelProvider).order_by(ModelProvider.code))).all()
    mcp_servers = await list_mcp_servers(db, tenant_id)
    budget = await get_budget_status(db, tenant_id)

    configured_providers = [p.code for p in providers if p.has_valid_credentials and p.is_enabled]
    return {
        "kernel_version": "rks-agentic-os-1.0",
        "lead_orchestrator": "MGT-001",
        "workforce_counts": {
            "agents": int(agent_count),
            "skills": int(skill_count),
            "mcp_servers": len(mcp_servers),
            "model_providers": len(providers),
            "configured_zero_cost_or_live_providers": configured_providers,
        },
        "model_cost_policy": {
            "free_and_zero_cost_first": ["deterministic (₹0)", "ollama (₹0)", "groq (Free/Fast)", "openrouter (:free)"],
            "standard_paid_order": ["gemini-2.5-flash", "deepseek-chat", "gpt-4.1-mini"],
            "specialist_token_cap": 550,
            "response_cache_ttl_sec": 900,
            "monthly_hard_cap_inr": budget.hard_limit_inr,
            "monthly_remaining_inr": budget.remaining_inr,
        },
        "slash_commands": KERNEL_SLASH_PRESETS,
        "routing_matrix": KERNEL_ROUTING_MATRIX,
    }


async def execute_kernel_command(
    db: AsyncSession,
    tenant_id: str,
    actor_user_id: str,
    owner_seat_code: str,
    command: str,
    argument: str = "",
) -> dict[str, Any]:
    """Execute a declarative Kernel slash command or delegate custom intent to MGT-001."""
    cmd = (command or "").strip().lower()
    arg = (argument or "").strip()

    if cmd == "/marketing-aeo":
        topic = arg or "Microsoft Fabric Lakehouse & Enterprise AI Consulting"
        res = await run_marketing_content_workflow(
            db, tenant_id, campaign_name=f"Kernel AEO: {topic[:50]}", channel="linkedin", topic=topic, skill_code="SKL-MKT-AI-SEO"
        )
        return {"command": cmd, "mode": "marketing_workflow", "result": res}

    if cmd == "/seo-audit":
        target_url = arg or "https://rksglobal.co.in"
        res = await audit_seo_zero_cost(db, tenant_id, actor_user_id, url=target_url, save_to_memory=True)
        return {"command": cmd, "mode": "seo_audit", "result": res}

    if cmd == "/daily-digest":
        res = await run_daily_executive_digest(db, tenant_id)
        return {"command": cmd, "mode": "executive_digest", "result": res}

    if cmd == "/sales-mission":
        objective = arg or "Research UK & India Microsoft Fabric enterprise prospects and prepare proposal package"
        res = await launch_mission(
            db, tenant_id, objective=objective, owner_seat_code=owner_seat_code, revenue_engine_code="ENG-01", budget_inr=40.0
        )
        return {"command": cmd, "mode": "mission_engine", "result": res}

    objective = arg or command
    res = await launch_mission(
        db, tenant_id, objective=objective, owner_seat_code=owner_seat_code, budget_inr=40.0
    )
    return {"command": cmd or "custom", "mode": "mission_engine", "result": res}
