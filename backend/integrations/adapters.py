"""Modular external integration adapters with honest degraded/standby states and fail-closed dispatch guards."""

from datetime import datetime, timezone
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import get_settings
from backend.models.governance import Integration


def get_integration_configured_map() -> dict[str, bool]:
    settings = get_settings()
    return {
        "rks_media_studio": bool(settings.rks_media_studio_base_url),
        "n8n": bool(settings.n8n_base_url and settings.n8n_api_key),
        "whatsapp_business": bool(
            settings.whatsapp_api_url
            and settings.whatsapp_access_token
            and settings.whatsapp_phone_number_id
        ),
        "email_smtp": bool(settings.smtp_host and settings.smtp_username and settings.smtp_password),
        "google_workspace": bool(settings.google_workspace_credentials_path),
        "github": bool(settings.github_token),
        "aws_s3": bool(settings.aws_s3_bucket),
        "linkedin": bool(settings.linkedin_access_token),
        "instagram": bool(settings.instagram_access_token),
        "accounting_crm": bool(settings.n8n_webhook_secret),
    }


def assert_external_channel_ready(code: str) -> None:
    """Fail-closed guard: unconfigured external channels never simulate external sends."""
    configured = get_integration_configured_map()
    if code not in configured:
        raise ValueError(f"Unknown integration channel: {code}")
    if not configured[code]:
        raise PermissionError(
            f"Integration '{code}' is unconfigured/standby; external dispatch blocked (never simulated)."
        )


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
    detail = "Credentials/endpoint not configured; external sends disabled (never simulated)."
    external_send_blocked = True

    if code == "rks_media_studio":
        if settings.rks_media_studio_base_url:
            try:
                async with httpx.AsyncClient(timeout=3.0) as client:
                    resp = await client.get(f"{settings.rks_media_studio_base_url.rstrip('/')}/docs")
                if resp.status_code < 500:
                    status = "healthy"
                    detail = f"Reachable at {settings.rks_media_studio_base_url}"
                    external_send_blocked = False
                else:
                    status = "degraded"
                    detail = f"HTTP {resp.status_code}"
            except Exception as exc:
                status = "degraded"
                detail = f"Adapter standby/unreachable locally: {type(exc).__name__}"
        else:
            status = "standby"
            detail = "RKS Media Studio base URL not configured; adapter stays on standby."
    elif code == "n8n":
        if settings.n8n_base_url and settings.n8n_api_key:
            try:
                async with httpx.AsyncClient(timeout=4.0) as client:
                    resp = await client.get(
                        f"{settings.n8n_base_url.rstrip('/')}/healthz",
                        headers={"X-N8N-API-KEY": settings.n8n_api_key},
                    )
                if resp.status_code == 200:
                    status = "healthy"
                    detail = f"n8n HTTP {resp.status_code}"
                    external_send_blocked = False
                else:
                    status = "degraded"
                    detail = f"n8n HTTP {resp.status_code}"
            except Exception as exc:
                status = "degraded"
                detail = f"n8n unreachable: {type(exc).__name__}"
        else:
            status = "standby"
            detail = "n8n endpoint/API key unconfigured; workflows remain local-only (never simulated)."
    else:
        if get_integration_configured_map().get(code):
            status = "configured_standby"
            detail = "Credentials present in environment; live endpoint probe not invoked yet."
            external_send_blocked = False

    row.health_status = status
    row.last_error = None if status in {"healthy", "configured_standby"} else detail
    row.last_checked_at = now
    await db.commit()
    return {
        "code": code,
        "health_status": status,
        "detail": detail,
        "external_send_blocked": external_send_blocked,
        "checked_at": now.isoformat(),
    }
