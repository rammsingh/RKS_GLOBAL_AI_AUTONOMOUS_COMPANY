"""Four-layer persistent company memory integrated with Knowledge Management & isolation."""

from datetime import datetime, timedelta, timezone
import hashlib
import re
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.business import Document, KnowledgeChunk
from backend.models.enterprise import MemoryEntry
from backend.models.governance import AuditLog
from backend.security.prompt_defense import detect_prompt_injection, isolate_untrusted_content
from backend.workflows.department_workflows import _deterministic_embed

_SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),
    re.compile(r"sk-[0-9A-Za-z]{20,}"),
    re.compile(r"ghp_[0-9A-Za-z]{20,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"Bearer\s+[A-Za-z0-9\-_\.]{20,}"),
    re.compile(r"-----BEGIN [A-Z ]+ PRIVATE KEY-----"),
]


def redact_sensitive_text(text: str) -> str:
    """Redact credential patterns before storing company memory."""
    cleaned = text or ""
    for pat in _SECRET_PATTERNS:
        cleaned = pat.sub("[REDACTED_SECRET]", cleaned)
    return cleaned


def _classify_memory(text: str, explicit_layer: str | None, explicit_partition: str | None) -> tuple[str, str]:
    lower = (text or "").lower()
    if explicit_layer and explicit_partition:
        return explicit_layer, explicit_partition
    if any(k in lower for k in ["founder instruction", "must approve", "preference", "hard cap", "always ", "never "]):
        layer = explicit_layer or "L4_PREFERENCE"
        part = explicit_partition or ("approval_rule" if "approve" in lower else "founder_preference")
        return layer, part
    if any(k in lower for k in ["completed mission", "archive", "historical", "outcome", "postmortem"]):
        return explicit_layer or "L2_ARCHIVE", explicit_partition or "execution_archive"
    if any(k in lower for k in ["architecture", "stack", "policy", "sop", "pricing", "offer", "customer", "lesson"]):
        layer = explicit_layer or "L3_KNOWLEDGE"
        if explicit_partition:
            return layer, explicit_partition
        if "tech" in lower or "stack" in lower or "fastapi" in lower:
            return layer, "tech_stack"
        if "customer" in lower or "client" in lower:
            return layer, "customer_knowledge"
        if "lesson" in lower:
            return layer, "learnings"
        return layer, "decisions"
    return explicit_layer or "L1_SESSION", explicit_partition or "mission_context"


def compress_summary(text: str, max_words: int = 55) -> str:
    words = (text or "").split()
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words]) + "..."


async def store_memory_entry(
    db: AsyncSession,
    tenant_id: str,
    title: str,
    raw_text: str,
    layer: str | None = None,
    partition: str | None = None,
    mission_id: str | None = None,
    project_id: str | None = None,
    customer_id: str | None = None,
    access_scope: str = "internal",
    provenance: dict[str, Any] | None = None,
    retention_days: int | None = None,
    sync_to_knowledge_base: bool = True,
    confidence_score: float = 0.7,
    tags: list[str] | None = None,
) -> dict[str, Any]:
    """Store a versioned, deduplicated, access-scoped entry across L1-L4 company memory."""
    safe_raw = redact_sensitive_text(raw_text)
    injections = detect_prompt_injection(safe_raw)
    if injections and access_scope != "founder_only":
        safe_raw = isolate_untrusted_content(safe_raw, source="memory_ingest")

    resolved_layer, resolved_partition = _classify_memory(safe_raw, layer, partition)
    summary = compress_summary(safe_raw)
    content_hash = hashlib.sha256(f"{resolved_layer}:{resolved_partition}:{safe_raw}".encode("utf-8")).hexdigest()

    # Deduplication check for identical active entry in same tenant/layer/partition
    dup = await db.scalar(
        select(MemoryEntry).where(
            MemoryEntry.tenant_id == tenant_id,
            MemoryEntry.layer == resolved_layer,
            MemoryEntry.partition == resolved_partition,
            MemoryEntry.content_hash == content_hash,
            MemoryEntry.is_active.is_(True),
            MemoryEntry.deleted_at.is_(None),
        )
    )
    if dup:
        return {"id": dup.id, "deduplicated": True, "layer": dup.layer, "partition": dup.partition, "version": dup.version}

    # Contradiction / version handling: supersede prior active memory sharing same title + layer + partition + scope
    prior = await db.scalar(
        select(MemoryEntry)
        .where(
            MemoryEntry.tenant_id == tenant_id,
            MemoryEntry.layer == resolved_layer,
            MemoryEntry.partition == resolved_partition,
            MemoryEntry.title == title,
            MemoryEntry.customer_id == customer_id,
            MemoryEntry.project_id == project_id,
            MemoryEntry.is_active.is_(True),
            MemoryEntry.deleted_at.is_(None),
        )
        .order_by(MemoryEntry.version.desc())
    )
    next_version = 1
    supersedes_id = None
    if prior:
        prior.is_active = False
        next_version = prior.version + 1
        supersedes_id = prior.id

    retention_until = None
    if retention_days is not None and retention_days > 0:
        retention_until = datetime.now(timezone.utc) + timedelta(days=retention_days)
    elif resolved_layer == "L1_SESSION":
        retention_until = datetime.now(timezone.utc) + timedelta(days=14)

    entry = MemoryEntry(
        tenant_id=tenant_id,
        layer=resolved_layer,
        partition=resolved_partition,
        title=title[:200],
        summary_text=summary,
        raw_text=safe_raw,
        content_hash=content_hash,
        version=next_version,
        supersedes_id=supersedes_id,
        is_active=True,
        mission_id=mission_id,
        project_id=project_id,
        customer_id=customer_id,
        access_scope=access_scope,
        provenance_json={
            **(provenance or {}),
            "injection_signals": injections,
            "confidence_score": round(max(0.0, min(1.0, float(confidence_score))), 3),
            "ceo_boosted": False,
            "usage_count": 0,
            "tags": tags or [],
        },
        token_estimate=max(1, len(summary.split())),
        retention_until=retention_until,
    )
    db.add(entry)
    await db.flush()

    if sync_to_knowledge_base and resolved_layer in {"L2_ARCHIVE", "L3_KNOWLEDGE"} and not customer_id and not project_id:
        doc = Document(
            tenant_id=tenant_id,
            title=f"[{resolved_layer}] {title}",
            source_type=f"memory_{resolved_layer.lower()}",
            sha256_hash=content_hash,
            trust_level="verified_internal" if not injections else "untrusted_external",
            classification=access_scope,
            retention_until=retention_until,
        )
        db.add(doc)
        await db.flush()
        db.add(
            KnowledgeChunk(
                tenant_id=tenant_id,
                document_id=doc.id,
                chunk_index=0,
                content=summary,
                embedding=_deterministic_embed(summary),
                metadata_json={"memory_id": entry.id, "layer": resolved_layer, "partition": resolved_partition},
            )
        )

    await db.flush()
    return {
        "id": entry.id,
        "deduplicated": False,
        "layer": entry.layer,
        "partition": entry.partition,
        "version": entry.version,
        "supersedes_id": entry.supersedes_id,
        "token_estimate": entry.token_estimate,
    }


async def retrieve_mission_context(
    db: AsyncSession,
    tenant_id: str,
    query: str,
    is_founder: bool = False,
    customer_id: str | None = None,
    project_id: str | None = None,
    token_budget: int = 400,
) -> dict[str, Any]:
    """Token-optimized retrieval across L4 Preferences, L3 Company Knowledge, L2 Archive & L1 Session."""
    stmt = (
        select(MemoryEntry)
        .where(
            MemoryEntry.tenant_id == tenant_id,
            MemoryEntry.is_active.is_(True),
            MemoryEntry.deleted_at.is_(None),
        )
        .order_by(MemoryEntry.updated_at.desc())
        .limit(120)
    )
    if not is_founder:
        stmt = stmt.where(MemoryEntry.access_scope != "founder_only")
    if customer_id:
        stmt = stmt.where(or_(MemoryEntry.customer_id.is_(None), MemoryEntry.customer_id == customer_id))
    else:
        stmt = stmt.where(MemoryEntry.customer_id.is_(None))
    if project_id:
        stmt = stmt.where(or_(MemoryEntry.project_id.is_(None), MemoryEntry.project_id == project_id))
    else:
        stmt = stmt.where(MemoryEntry.project_id.is_(None))

    rows = (await db.scalars(stmt)).all()
    q_words = set((query or "").lower().split())

    def _score(m: MemoryEntry) -> tuple[float, int]:
        layer_weight = {"L4_PREFERENCE": 4.0, "L3_KNOWLEDGE": 3.0, "L1_SESSION": 2.0, "L2_ARCHIVE": 1.0}.get(m.layer, 0.0)
        text_words = set(f"{m.title} {m.summary_text}".lower().split())
        overlap = len(q_words & text_words)
        prov = m.provenance_json or {}
        conf = float(prov.get("confidence_score", 0.7))
        boost_bonus = 2.0 if prov.get("ceo_boosted") else 0.0
        return (layer_weight * 2.0 + overlap + conf * 2.0 + boost_bonus, m.version)

    rows = [m for m in rows if float((m.provenance_json or {}).get("confidence_score", 0.7)) > 0.05]
    rows.sort(key=_score, reverse=True)
    selected: list[dict[str, Any]] = []
    tokens_used = 0
    for m in rows:
        est = max(1, m.token_estimate)
        prov = m.provenance_json or {}
        if m.layer == "L4_PREFERENCE" or (tokens_used + est <= token_budget):
            selected.append(
                {
                    "id": m.id,
                    "layer": m.layer,
                    "partition": m.partition,
                    "title": m.title,
                    "summary": m.summary_text,
                    "version": m.version,
                    "token_estimate": est,
                    "confidence_score": float(prov.get("confidence_score", 0.7)),
                    "ceo_boosted": bool(prov.get("ceo_boosted", False)),
                }
            )
            tokens_used += est
            if tokens_used >= token_budget and m.layer != "L4_PREFERENCE":
                break

    return {"tokens_used": tokens_used, "token_budget": token_budget, "entries": selected}


async def decide_memory_learning(
    db: AsyncSession,
    tenant_id: str,
    actor_user_id: str,
    memory_id: str,
    action: str,
) -> dict[str, Any]:
    """Founder/Manager boost (+0.2 confidence) or dismiss (archive low-value learning)."""
    entry = await db.scalar(
        select(MemoryEntry).where(
            MemoryEntry.tenant_id == tenant_id,
            MemoryEntry.id == memory_id,
            MemoryEntry.deleted_at.is_(None),
        )
    )
    if not entry:
        raise ValueError("Memory entry not found")

    prov = dict(entry.provenance_json or {})
    old_conf = float(prov.get("confidence_score", 0.7))
    if action == "boost":
        new_conf = round(min(0.99, old_conf + 0.2), 3)
        prov["confidence_score"] = new_conf
        prov["ceo_boosted"] = True
        entry.is_active = True
    elif action == "dismiss":
        new_conf = 0.0
        prov["confidence_score"] = 0.0
        prov["ceo_boosted"] = False
        entry.is_active = False
    else:
        raise ValueError("Unsupported learning action")

    entry.provenance_json = prov
    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="user",
            actor_id=actor_user_id,
            action=f"memory_learning.{action}",
            resource_type="memory_entry",
            resource_id=entry.id,
            metadata_json={"old_confidence": old_conf, "new_confidence": new_conf},
        )
    )
    await db.commit()
    return {
        "id": entry.id,
        "action": action,
        "confidence_score": new_conf,
        "ceo_boosted": bool(prov.get("ceo_boosted", False)),
        "is_active": entry.is_active,
    }


async def purge_expired_memory(db: AsyncSession, tenant_id: str) -> int:
    """Soft-delete expired memory entries honoring retention rules."""
    now = datetime.now(timezone.utc)
    rows = (
        await db.scalars(
            select(MemoryEntry).where(
                MemoryEntry.tenant_id == tenant_id,
                MemoryEntry.deleted_at.is_(None),
                MemoryEntry.retention_until.is_not(None),
                MemoryEntry.retention_until < now,
            )
        )
    ).all()
    for row in rows:
        row.is_active = False
        row.deleted_at = now
    if rows:
        db.add(
            AuditLog(
                tenant_id=tenant_id,
                actor_type="system",
                actor_id="memory_retention",
                action="memory_entries_purged",
                resource_type="memory_entry",
                resource_id="batch",
                metadata_json={"purged_count": len(rows)},
            )
        )
        await db.flush()
    return len(rows)
