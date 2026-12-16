"""Modular external integration adapters with honest health checks (no fake connected states)."""

from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import get_settings
from backend.models.governance import Integration


async def check_integration_health(
    db: AsyncSession, tenant_id: str, code: str
) -> dict[str, Any]:
    settings = get_settings()
    row = await db.scalar(
        select(Integration).where(Integration.tenant_id == tenant_id, Integration.code == code)
    )
    if not row:
        raise ValueError(f"Unknown integration: {code}")

    now = datetime.now(timezone.utc)
    status = "unconfigured"
    detail = "Credentials/endpoint not configured."

    if code == "rks_media_studio":
        if settings.rks_media_studio_base_url:
            try:
                async with httpx.AsyncClient(timeout=3.0) as client:
                    resp = await client.get(f"{settings.rks_media_studio_base_url.rstrip('/')}/docs")
                if resp.status_code < 500:
                    status = "healthy"
                    detail = f"Reachable at {settings.rks_media_studio_base_url}"
                else:
                    status = "degraded"
                    detail = f"HTTP {resp.status_code}"
            except Exception as exc:
                status = "unreachable"
                detail = f"Not reachable locally: {type(exc).__name__}"
    elif code == "n8n":
        if settings.n8n_base_url and settings.n8n_api_key:
            try:
                async with httpx.AsyncClient(timeout=4.0) as client:
                    resp = await client.get(
                        f"{settings.n8n_base_url.rstrip('/')}/healthz",
                        headers={"X-N8N-API-KEY": settings.n8n_api_key},
                    )
                status = "healthy" if resp.status_code == 200 else "degraded"
                detail = f"n8n HTTP {resp.status_code}"
            except Exception as exc:
                status = "unreachable"
                detail = f"n8n probe failed: {type(exc).__name__}"
    else:
        configured_map = {
            "whatsapp_business": bool(settings.whatsapp_api_url and settings.whatsapp_access_token),
            "email_smtp": bool(settings.smtp_host and settings.smtp_username),
            "google_workspace": bool(settings.google_workspace_credentials_path),
            "github": bool(settings.github_token),
            "aws_s3": bool(settings.aws_s3_bucket),
            "linkedin": bool(settings.linkedin_access_token),
            "instagram": bool(settings.instagram_access_token),
            "accounting_crm": bool(settings.n8n_webhook_secret),
        }
        if configured_map.get(code):
            status = "configured_ready"
            detail = "Credentials configured in environment; live probe not invoked."

    row.health_status = status
    row.last_error = None if status in {"healthy", "configured_ready"} else detail
    row.last_checked_at = now
    await db.commit()
    return {"code": code, "health_status": status, "detail": detail, "checked_at": now.isoformat()}
