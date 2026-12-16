"""Independent REST adapter for RKS AI Media Studio 2.0 (no code duplication)."""

from typing import Any

import httpx

from backend.core.config import get_settings


class MediaStudioAdapter:
    """Client calling RKS AI Media Studio 2.0 REST APIs without modifying its codebase."""

    def __init__(self, base_url: str | None = None) -> None:
        self.base_url = (base_url or get_settings().rks_media_studio_base_url or "").rstrip("/")

    @property
    def is_configured(self) -> bool:
        return bool(self.base_url)

    async def get_status(self) -> dict[str, Any]:
        if not self.is_configured:
            return {"configured": False, "reachable": False, "detail": "RKS_MEDIA_STUDIO_BASE_URL not set"}
        try:
            async with httpx.AsyncClient(timeout=3.0) as client:
                resp = await client.get(f"{self.base_url}/docs")
            return {"configured": True, "reachable": resp.status_code < 500, "http_status": resp.status_code}
        except Exception as exc:
            return {"configured": True, "reachable": False, "detail": type(exc).__name__}

    async def list_projects(self) -> dict[str, Any]:
        if not self.is_configured:
            return {"configured": False, "projects": []}
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self.base_url}/api/projects")
                resp.raise_for_status()
                return {"configured": True, "projects": resp.json()}
        except Exception as exc:
            return {"configured": True, "reachable": False, "error": type(exc).__name__, "projects": []}
