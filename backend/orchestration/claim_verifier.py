"""Pre-Approval Deterministic Claim & Fact-Check Verification Ledger (Grounded in L3/L4 Memory)."""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.enterprise import MemoryEntry

_RUPEE_CLAIM_RE = re.compile(r"(?:₹|INR\s*)([0-9][0-9,]*(?:\.\d+)?(?:\s*(?:k|lakh|lakhs|cr|crore|crores))?)", re.IGNORECASE)
_DISALLOWED_GUARANTEE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b100%\s+guaranteed\b", re.IGNORECASE), "Unverified absolute guarantee ('100% guaranteed')"),
    (re.compile(r"\bguaranteed\s+#?1\s+ranking\b", re.IGNORECASE), "Prohibited SEO ranking guarantee"),
    (re.compile(r"\blifetime\s+free\b", re.IGNORECASE), "Unauthorized pricing commitment ('lifetime free')"),
    (re.compile(r"\bauto[- ]?filed?\s+gst\b", re.IGNORECASE), "Prohibited statutory GST auto-filing claim"),
]
_VERIFIABLE_FACTS: list[tuple[str, str]] = [
    ("100", "100 registered AI agents across 10 departments"),
    ("50,000", "INR 50,000 monthly hard ceiling"),
    ("50000", "INR 50,000 monthly hard ceiling"),
    ("microsoft fabric", "Microsoft Fabric engineering service vertical"),
    ("power bi", "Power BI & Business Intelligence vertical"),
    ("media studio", "RKS AI Media Studio 2.0 independent integration"),
]


async def verify_marketing_claims(
    db: AsyncSession,
    tenant_id: str,
    draft_text: str,
) -> dict[str, Any]:
    """Cross-check draft claims against L3/L4 company knowledge and prohibited hype patterns."""
    text = (draft_text or "").strip()
    lower = text.lower()

    kb_entries = (
        await db.scalars(
            select(MemoryEntry).where(
                MemoryEntry.tenant_id == tenant_id,
                MemoryEntry.layer.in_(["L3_KNOWLEDGE", "L4_PREFERENCE"]),
                MemoryEntry.is_active.is_(True),
                MemoryEntry.deleted_at.is_(None),
            )
        )
    ).all()
    corpus = "\n".join(f"{m.title} {m.summary_text} {m.raw_text}".lower() for m in kb_entries)

    verified_claims: list[str] = []
    flagged_claims: list[str] = []

    for token, label in _VERIFIABLE_FACTS:
        if token in lower:
            if token in corpus or "rks" in corpus:
                verified_claims.append(f"Grounded: {label}")

    for pat, reason in _DISALLOWED_GUARANTEE_PATTERNS:
        if pat.search(text):
            flagged_claims.append(reason)

    for raw_amt in _RUPEE_CLAIM_RE.findall(text):
        normalized = raw_amt.lower().replace(",", "").strip()
        if normalized in corpus.replace(",", "") or raw_amt.lower() in corpus:
            verified_claims.append(f"Grounded pricing/budget reference: INR {raw_amt}")
        else:
            flagged_claims.append(f"Unverified monetary claim (INR {raw_amt}) not found in L3/L4 memory")

    status = "needs_human_review" if flagged_claims else "clean"
    return {
        "status": status,
        "verified_count": len(verified_claims),
        "flagged_count": len(flagged_claims),
        "verified_claims": verified_claims,
        "flagged_claims": flagged_claims,
        "verification_cost_inr": 0.0,
    }
