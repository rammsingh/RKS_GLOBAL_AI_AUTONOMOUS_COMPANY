"""Self-hosted n8n REST & signed HMAC webhook adapter (WF01-WF15)."""

import hashlib
import hmac
import json
from typing import Any

import httpx

from backend.core.config import get_settings


class N8nAdapter:
    """Connects to existing self-hosted n8n safely without overwriting existing workflows."""

    def __init__(self) -> None:
        settings = get_settings()
        self.base_url = (settings.n8n_base_url or "").rstrip("/")
        self.api_key = settings.n8n_api_key or ""
        self.webhook_secret = settings.n8n_webhook_secret or ""

    @property
    def is_configured(self) -> bool:
        return bool(self.base_url and self.api_key)

    def sign_payload(self, payload: dict[str, Any]) -> str:
        raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
        return hmac.new(self.webhook_secret.encode("utf-8"), raw, hashlib.sha256).hexdigest()

    async def trigger_webhook(self, workflow_code: str, webhook_path: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.is_configured:
            return {
                "triggered": False,
                "workflow_code": workflow_code,
                "status": "unconfigured",
                "detail": "N8N_BASE_URL/N8N_API_KEY not configured; preserved local execution.",
            }
        headers = {
            "X-N8N-API-KEY": self.api_key,
            "X-RKS-Workflow-Code": workflow_code,
            "X-RKS-Signature": self.sign_payload(payload) if self.webhook_secret else "",
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"{self.base_url}/webhook/{webhook_path.lstrip('/')}",
                headers=headers,
                json=payload,
            )
            resp.raise_for_status()
            return {"triggered": True, "workflow_code": workflow_code, "response": resp.json()}
