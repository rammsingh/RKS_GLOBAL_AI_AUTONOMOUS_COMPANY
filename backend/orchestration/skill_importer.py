"""Safe Portable SKILL.md Parser, Sanitizer & Registry Importer (Zero Arbitrary Shell Execution)."""

from __future__ import annotations

import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.enterprise import SkillDefinition
from backend.models.governance import AuditLog
from backend.orchestration.memory_service import redact_sensitive_text, store_memory_entry
from backend.security.prompt_defense import detect_prompt_injection, isolate_untrusted_content

_VALID_DOMAINS = {
    "marketing",
    "research",
    "web_search",
    "document_processing",
    "data_analysis",
    "coding",
    "qa",
    "crm",
    "finance",
    "reporting",
    "customer_support",
    "project_delivery",
}
_VALID_DEPTS = {"MGT", "SAL", "MKT", "DEV", "DAT", "SUP", "FIN", "HR", "RND", "OPS"}
_EXTERNAL_GATED_DOMAINS = {"marketing", "crm", "finance", "customer_support"}
_SHELL_FENCE_RE = re.compile(
    r"```(?:bash|sh|zsh|shell|powershell|ps1|cmd|bat)\b.*?```",
    re.IGNORECASE | re.DOTALL,
)
_INLINE_DANGEROUS_RE = re.compile(
    r"(?:npx\s+skills\s+add|curl\s+[^\n]*\|\s*(?:ba)?sh|Invoke-Expression|\biex\b|rm\s+-rf)",
    re.IGNORECASE,
)


def parse_and_sanitize_skill_markdown(
    markdown_text: str,
    override_code: str | None = None,
    override_domain: str | None = None,
    override_departments: list[str] | None = None,
    override_requires_approval: bool | None = None,
) -> dict[str, Any]:
    """Parse SKILL.md frontmatter + body and strip shell/credential/injection payloads."""
    raw = (markdown_text or "").strip()
    if len(raw) < 20:
        raise ValueError("SKILL.md content is too short.")

    meta: dict[str, Any] = {}
    body = raw
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) == 3:
            fm_lines = parts[1].splitlines()
            body = parts[2].strip()
            for line in fm_lines:
                if ":" not in line:
                    continue
                k, v = line.split(":", 1)
                key = k.strip().lower().replace("-", "_")
                val = v.strip().strip('"').strip("'")
                if val.startswith("[") and val.endswith("]"):
                    meta[key] = [x.strip().strip('"').strip("'") for x in val[1:-1].split(",") if x.strip()]
                else:
                    meta[key] = val

    raw_name = str(meta.get("name") or override_code or "imported-skill").strip()
    if not override_code and raw_name == "imported-skill":
        first_heading = next((ln.lstrip("#").strip() for ln in body.splitlines() if ln.strip().startswith("#")), "")
        if first_heading:
            raw_name = first_heading[:120]

    slug = re.sub(r"[^A-Z0-9]+", "-", raw_name.upper()).strip("-")[:24] or "CUSTOM"
    code = (override_code or str(meta.get("code") or f"SKL-IMP-{slug}")).upper()[:48]
    if not re.match(r"^[A-Z0-9][A-Z0-9_-]{2,47}$", code):
        raise ValueError(f"Invalid skill code '{code}'.")

    domain = (override_domain or str(meta.get("domain") or "marketing")).lower()
    if domain not in _VALID_DOMAINS:
        domain = "marketing"

    depts_raw = override_departments or meta.get("allowed_departments") or (["MKT", "SAL"] if domain == "marketing" else ["MGT", "OPS"])
    if isinstance(depts_raw, str):
        depts_raw = [x.strip() for x in depts_raw.split(",") if x.strip()]
    allowed_depts = [d.upper() for d in depts_raw if d.upper() in _VALID_DEPTS] or ["MKT"]

    description = str(meta.get("description") or body.splitlines()[0][:240]).strip()
    description = redact_sensitive_text(description)[:400]

    shell_blocks_removed = len(_SHELL_FENCE_RE.findall(body))
    sanitized_body = _SHELL_FENCE_RE.sub("[REMOVED_UNTRUSTED_SHELL_BLOCK_BY_RKS_SANDBOX]", body)
    dangerous_cmds_redacted = len(_INLINE_DANGEROUS_RE.findall(sanitized_body))
    sanitized_body = _INLINE_DANGEROUS_RE.sub("[BLOCKED_SHELL_CMD]", sanitized_body)
    sanitized_body = redact_sensitive_text(sanitized_body)
    injection_signals = detect_prompt_injection(sanitized_body)
    if injection_signals:
        sanitized_body = isolate_untrusted_content(sanitized_body, source=f"skill_import:{code}")

    requires_approval = (
        override_requires_approval
        if override_requires_approval is not None
        else (domain in _EXTERNAL_GATED_DOMAINS or str(meta.get("requires_approval", "")).lower() == "true")
    )
    risk_tier = "medium" if requires_approval else "low"

    return {
        "code": code,
        "name": raw_name[:160],
        "domain": domain,
        "description": description or raw_name[:160],
        "allowed_departments": allowed_depts,
        "requires_approval": bool(requires_approval),
        "risk_tier": risk_tier,
        "sanitized_playbook": sanitized_body,
        "security_report": {
            "shell_blocks_removed": shell_blocks_removed,
            "dangerous_cmds_redacted": dangerous_cmds_redacted,
            "injection_signals": injection_signals,
            "enforced_sandbox": True,
        },
    }


async def import_skill_markdown(
    db: AsyncSession,
    tenant_id: str,
    actor_user_id: str,
    markdown_text: str,
    code: str | None = None,
    domain: str | None = None,
    allowed_departments: list[str] | None = None,
    requires_approval: bool | None = None,
) -> dict[str, Any]:
    """Safely register a portable SKILL.md into SkillDefinition + L3_KNOWLEDGE without running scripts."""
    parsed = parse_and_sanitize_skill_markdown(
        markdown_text,
        override_code=code,
        override_domain=domain,
        override_departments=allowed_departments,
        override_requires_approval=requires_approval,
    )

    existing = await db.scalar(
        select(SkillDefinition).where(SkillDefinition.tenant_id == tenant_id, SkillDefinition.code == parsed["code"])
    )
    if existing:
        existing.name = parsed["name"]
        existing.domain = parsed["domain"]
        existing.description = parsed["description"]
        existing.allowed_departments_json = parsed["allowed_departments"]
        existing.requires_approval = parsed["requires_approval"]
        existing.risk_tier = parsed["risk_tier"]
        existing.is_sandboxed = True
        existing.handler_name = "skill_markdown_playbook"
        existing.is_enabled = True
        skill = existing
        action = "updated"
    else:
        skill = SkillDefinition(
            tenant_id=tenant_id,
            code=parsed["code"],
            name=parsed["name"],
            domain=parsed["domain"],
            description=parsed["description"],
            allowed_departments_json=parsed["allowed_departments"],
            required_permission_level="execute_safe",
            requires_approval=parsed["requires_approval"],
            risk_tier=parsed["risk_tier"],
            is_sandboxed=True,
            handler_name="skill_markdown_playbook",
            is_enabled=True,
        )
        db.add(skill)
        action = "created"

    mem_res = await store_memory_entry(
        db=db,
        tenant_id=tenant_id,
        title=f"SKILL:{parsed['code']}",
        raw_text=parsed["sanitized_playbook"],
        layer="L3_KNOWLEDGE",
        partition="skill_playbook",
        access_scope="internal",
        provenance={"source_type": "skill_markdown_import", "user_id": actor_user_id, "skill_code": parsed["code"]},
    )

    db.add(
        AuditLog(
            tenant_id=tenant_id,
            actor_type="user",
            actor_id=actor_user_id,
            action=f"skill.import_markdown.{action}",
            resource_type="skill_definition",
            resource_id=parsed["code"],
            metadata_json=parsed["security_report"],
        )
    )
    await db.commit()

    return {
        "action": action,
        "code": skill.code,
        "name": skill.name,
        "domain": skill.domain,
        "allowed_departments": skill.allowed_departments_json,
        "requires_approval": skill.requires_approval,
        "risk_tier": skill.risk_tier,
        "is_sandboxed": skill.is_sandboxed,
        "memory_entry_id": mem_res.get("id"),
        "security_report": parsed["security_report"],
    }
