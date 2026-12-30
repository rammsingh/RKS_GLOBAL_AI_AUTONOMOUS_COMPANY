"""Zero-Cost Deterministic Market & Lead Signal Pre-Filter (Wakes Paid Agents Only for High-Signal Matches)."""

from __future__ import annotations

from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from backend.orchestration.memory_service import store_memory_entry
from backend.security.ssrf import validate_outbound_url

_RKS_SIGNAL_WEIGHTS: dict[str, float] = {
    "microsoft fabric": 0.35,
    "fabric": 0.22,
    "power bi": 0.28,
    "ssrs": 0.25,
    "ssis": 0.25,
    "lakehouse": 0.22,
    "enterprise ai": 0.32,
    "rag": 0.24,
    "ai agent": 0.28,
    "automation": 0.20,
    "n8n": 0.25,
    "data engineering": 0.28,
    "migration": 0.22,
    "rfp": 0.30,
    "consulting": 0.18,
    "video campaign": 0.20,
}


def score_signal_deterministic(title: str, summary: str = "", url: str = "") -> dict[str, Any]:
    """Score a public signal deterministically at INR 0.00 AI cost."""
    text = f"{title} {summary}".lower()
    matched = [kw for kw in _RKS_SIGNAL_WEIGHTS if kw in text]
    raw_score = sum(_RKS_SIGNAL_WEIGHTS[kw] for kw in matched)
    score = round(min(1.0, raw_score), 3)

    safe_url = ""
    url_blocked_reason = ""
    if url and url.strip():
        try:
            safe_url = validate_outbound_url(url.strip())
        except (ValueError, PermissionError) as exc:
            url_blocked_reason = str(exc)

    suggested_dept = "RND"
    if any(k in text for k in ("rfp", "migration", "consulting", "proposal")):
        suggested_dept = "SAL"
    elif any(k in text for k in ("fabric", "power bi", "ssrs", "ssis", "data engineering")):
        suggested_dept = "DAT"
    elif any(k in text for k in ("video campaign", "seo", "linkedin", "content")):
        suggested_dept = "MKT"

    return {
        "title": title[:200],
        "url": safe_url,
        "url_blocked_reason": url_blocked_reason,
        "score": score,
        "matched_keywords": matched,
        "suggested_department": suggested_dept,
    }


async def prefilter_signals_zero_cost(
    db: AsyncSession,
    tenant_id: str,
    actor_user_id: str,
    signals: list[dict[str, str]],
    min_score: float = 0.35,
    store_qualified: bool = True,
) -> dict[str, Any]:
    """Filter raw signals using INR 0 rules before dispatching paid LLM agents."""
    evaluated: list[dict[str, Any]] = []
    qualified: list[dict[str, Any]] = []

    for item in signals:
        scored = score_signal_deterministic(
            title=str(item.get("title", "")),
            summary=str(item.get("summary", "")),
            url=str(item.get("url", "")),
        )
        scored["qualified"] = scored["score"] >= min_score and not scored["url_blocked_reason"]
        evaluated.append(scored)
        if scored["qualified"]:
            qualified.append(scored)
            if store_qualified:
                await store_memory_entry(
                    db=db,
                    tenant_id=tenant_id,
                    title=f"Signal: {scored['title'][:140]}",
                    raw_text=(
                        f"Matched={scored['matched_keywords']} Score={scored['score']} "
                        f"Dept={scored['suggested_department']} URL={scored['url'] or 'N/A'}"
                    ),
                    layer="L1_SESSION",
                    partition="market_signal",
                    access_scope="internal",
                    provenance={"source_type": "signal_prefilter", "user_id": actor_user_id},
                    confidence_score=max(0.55, scored["score"]),
                    sync_to_knowledge_base=False,
                )

    if qualified and store_qualified:
        await db.commit()

    return {
        "total_scanned": len(signals),
        "qualified_count": len(qualified),
        "skipped_count": len(signals) - len(qualified),
        "llm_cost_inr": 0.0,
        "qualified": qualified,
        "evaluated": evaluated,
    }
