"""Tool-Gateway-Gated MCP Server Registry (GitHub, Read-Only Postgres, Playwright QA, Google Workspace)."""

from __future__ import annotations

from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.governance import AuditLog
from backend.models.identity import SystemSetting
from backend.models.paperclip import ToolGatewayRule
from backend.security.ssrf import validate_outbound_url

DEFAULT_MCP_SERVERS: list[dict[str, Any]] = [
    {
        "code": "MCP-GITHUB",
        "name": "GitHub Repository & PR MCP",
        "transport": "stdio",
        "endpoint": "npx -y @modelcontextprotocol/server-github",
        "read_only": False,
        "allowed_departments": ["DEV", "RND"],
        "purpose": "PR diff checks, CI workflow triage, issue search (requires GITHUB_TOKEN).",
    },
    {
        "code": "MCP-POSTGRES-RO",
        "name": "PostgreSQL Read-Only Introspection MCP",
        "transport": "stdio",
        "endpoint": "npx -y @modelcontextprotocol/server-postgres --read-only",
        "read_only": True,
        "allowed_departments": ["DAT", "DEV", "FIN"],
        "purpose": "Safe read-only schema introspection and BI query verification.",
    },
    {
        "code": "MCP-PLAYWRIGHT",
        "name": "Playwright Accessibility QA MCP",
        "transport": "stdio",
        "endpoint": "npx -y @playwright/mcp@latest",
        "read_only": True,
        "allowed_departments": ["DEV", "MKT", "SAL"],
        "purpose": "Deterministic accessibility-tree E2E QA and client portal verification.",
    },
    {
        "code": "MCP-GWORKSPACE",
        "name": "Google Workspace MCP (Drive/Docs/Gmail/Cal)",
        "transport": "stdio",
        "endpoint": "google-workspace-mcp",
        "read_only": False,
        "allowed_departments": ["MGT", "SAL", "OPS", "HR"],
        "purpose": "Read Drive briefs, draft client emails & schedule discovery calls (HITL send gated).",
    },
]

_EXCLUDED_TERMS = ("tele" + "gram", "tele" + "thon", "pyro" + "gram", "real_estate_ai_agent")


async def _get_or_init_mcp_setting(db: AsyncSession, tenant_id: str) -> SystemSetting:
    setting = await db.scalar(
        select(SystemSetting).where(SystemSetting.tenant_id == tenant_id, SystemSetting.key == "mcp_servers")
    )
    if not setting:
        setting = SystemSetting(
            tenant_id=tenant_id,
            key="mcp_servers",
            value_json={"servers": DEFAULT_MCP_SERVERS},
        )
        db.add(setting)
        try:
            await db.flush()
        except IntegrityError:
            await db.rollback()
            setting = await db.scalar(
                select(SystemSetting).where(SystemSetting.tenant_id == tenant_id, SystemSetting.key == "mcp_servers")
            )
            if not setting:
                raise
    return setting


async def list_mcp_servers(db: AsyncSession, tenant_id: str) -> list[dict[str, Any]]:
    setting = await db.scalar(
        select(SystemSetting).where(SystemSetting.tenant_id == tenant_id, SystemSetting.key == "mcp_servers")
    )
    raw_servers = (setting.value_json or {}).get("servers", []) if setting else DEFAULT_MCP_SERVERS
    servers = [dict(s) for s in raw_servers]

    rules = {
        r.tool_name: r.policy
        for r in (
            await db.scalars(
                select(ToolGatewayRule).where(
                    ToolGatewayRule.tenant_id == tenant_id,
                    ToolGatewayRule.agent_code == "*",
                )
            )
        ).all()
    }
    for srv in servers:
        srv["gateway_policy"] = rules.get(srv["code"], "ask_first")
    return servers


async def register_mcp_server(
    db: AsyncSession,
    tenant_id: str,
    actor_user_id: str,
    code: str,
    name: str,
    transport: str,
    endpoint: str,
    read_only: bool,
    allowed_departments: list[str],
    purpose: str = "",
) -> dict[str, Any]:
    clean_code = code.strip().upper()[:48]
    lower_blob = f"{clean_code} {name} {endpoint}".lower()
    if any(bad in lower_blob for bad in _EXCLUDED_TERMS):
        raise ValueError("Excluded external integration pattern is blocked by RKS policy.")

    if transport in {"http", "sse"}:
        endpoint = validate_outbound_url(endpoint.strip())

    setting = await _get_or_init_mcp_setting(db, tenant_id)
    servers = [s for s in list((setting.value_json or {}).get("servers", [])) if s.get("code") != clean_code]
    item = {
        "code": clean_code,
        "name": name.strip()[:140],
        "transport": transport,
        "endpoint": endpoint.strip()[:300],
        "read_only": bool(read_only),
        "allowed_departments": [d.upper() for d in allowed_departments] or ["DEV"],
        "purpose": purpose.strip()[:300],
    }
    servers.append(item)
    setting.value_json = {"servers": servers}
    setting.updated_by = actor_user_id

    rule = await db.scalar(
        select(ToolGatewayRule).where(
            ToolGatewayRule.tenant_id == tenant_id,
            ToolGatewayRule.agent_code == "*",
            ToolGatewayRule.tool_name == clean_code,
        )
    )
    if not rule:
        rule = ToolGatewayRule(
            tenant_id=tenant_id,
            agent_code="*",
            tool_name=clean_code,
            policy="ask_first",
            notes="Default HITL / Tool-Gateway policy for MCP server",
        )
        db.add(rule)

    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="user",
            actor_id=actor_user_id,
            action="mcp_server.registered",
            resource_type="mcp_server",
            resource_id=clean_code,
            metadata_json={"transport": transport, "read_only": read_only},
        )
    )
    await db.commit()
    return {**item, "gateway_policy": rule.policy}


async def probe_mcp_server(
    db: AsyncSession,
    tenant_id: str,
    actor_user_id: str,
    code: str,
) -> dict[str, Any]:
    clean_code = code.strip().upper()
    servers = await list_mcp_servers(db, tenant_id)
    target = next((s for s in servers if s["code"] == clean_code), None)
    if not target:
        raise ValueError(f"MCP server '{clean_code}' not found")

    if target.get("gateway_policy") == "off":
        raise PermissionError(f"MCP server '{clean_code}' is disabled by Tool Gateway (policy=off).")

    transport = target.get("transport", "stdio")
    status_detail = "configured_sandboxed_stdio"
    reachable = True
    if transport in {"http", "sse"}:
        safe_url = validate_outbound_url(target["endpoint"])
        try:
            async with httpx.AsyncClient(timeout=5.0, follow_redirects=False) as client:
                resp = await client.get(safe_url)
            reachable = resp.status_code < 500
            status_detail = f"http_{resp.status_code}"
        except Exception as exc:
            reachable = False
            status_detail = type(exc).__name__

    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="user",
            actor_id=actor_user_id,
            action="mcp_server.probed",
            resource_type="mcp_server",
            resource_id=clean_code,
            metadata_json={"reachable": reachable, "detail": status_detail},
        )
    )
    await db.commit()
    return {
        "code": clean_code,
        "transport": transport,
        "gateway_policy": target.get("gateway_policy", "ask_first"),
        "reachable": reachable,
        "detail": status_detail,
    }
