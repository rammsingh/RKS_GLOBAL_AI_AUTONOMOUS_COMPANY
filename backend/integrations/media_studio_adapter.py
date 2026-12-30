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

    @staticmethod
    def build_multi_shot_storyboard(
        topic: str,
        channel: str = "instagram_reels",
        duration_seconds: int = 30,
        offer_code: str = "OFFER-05",
    ) -> dict[str, Any]:
        """Generate structured multi-scene shot briefs ready for independent RKS AI Media Studio 2.0 (₹0 render duplication)."""
        clean_topic = (topic or "Enterprise AI & Microsoft Fabric").strip()[:160]
        scenes = [
            {
                "scene": 1,
                "time_window": "0s-4s",
                "beat": "Scroll-Stopping Hook",
                "visual_prompt": f"High-contrast clean enterprise motion graphic: 'Stop paying 10x for manual {clean_topic}'",
                "voiceover": f"Most teams spend lakhs every month on manual workflows before seeing how {clean_topic} scales.",
            },
            {
                "scene": 2,
                "time_window": "4s-14s",
                "beat": "Architecture & Problem",
                "visual_prompt": "Split-screen diagram comparing legacy bottlenecks vs RKS 100-agent HITL pipeline",
                "voiceover": "With RKS AI Automation OS, specialized AI agents execute routine tasks under your human approvals.",
            },
            {
                "scene": 3,
                "time_window": f"14s-{max(22, duration_seconds - 5)}s",
                "beat": "Proof & Control",
                "visual_prompt": "Command Center dashboard card showing INR 50,000 hard spend guardrails and audit logs",
                "voiceover": f"Every action stays cost-capped and audit-logged across {offer_code}, ready for global enterprise delivery.",
            },
            {
                "scene": 4,
                "time_window": f"{max(22, duration_seconds - 5)}s-{duration_seconds}s",
                "beat": "Action CTA",
                "visual_prompt": "RKS Global AI brand card — rksglobal.co.in — Book 15-min Architecture Review",
                "voiceover": "Book a 15-minute architecture walkthrough with RKS Global AI today.",
            },
        ]
        return {
            "topic": clean_topic,
            "channel": channel,
            "duration_seconds": duration_seconds,
            "target_renderer": "RKS AI Media Studio 2.0 (Independent External REST App)",
            "scenes": scenes,
            "requires_human_approval": True,
        }
