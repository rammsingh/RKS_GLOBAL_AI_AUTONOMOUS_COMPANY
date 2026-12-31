"""Organizational role hierarchy, profile-to-module mapping, and promotion/demotion guardrails."""

import re
from typing import Any

ORG_ROLE_HIERARCHY: dict[str, dict[str, Any]] = {
    "admin": {
        "rank": 100,
        "label": "Admin / Founder",
        "can_manage_users": True,
        "default_seat": "H01",
        "base_modules": ["*"],
        "description": "Full authority across platform, roles, VPs, HR, finances, and kill switches.",
    },
    "vp": {
        "rank": 80,
        "label": "Vice President (VP)",
        "can_manage_users": True,
        "default_seat": "H02",
        "base_modules": ["*"],
        "description": "Senior executive under Admin; decides roles and promotes/demotes HR, Managers, Leads & staff.",
    },
    "hr": {
        "rank": 70,
        "label": "HR Manager",
        "can_manage_users": True,
        "default_seat": "H10",
        "base_modules": [
            "hr",
            "adm",
            "departments",
            "workforce",
            "agents",
            "settings",
            "training",
            "training_doc",
        ],
        "description": "Reports to Admin & VP; assigns employee logins/profiles and promotes/demotes Managers, Leads & staff.",
    },
    "manager": {
        "rank": 50,
        "label": "Practice / Dept Manager",
        "can_manage_users": False,
        "default_seat": "H03",
        "base_modules": ["approvals", "tasks", "departments", "workforce", "settings", "training", "training_doc"],
        "description": "Supervises department pods, delivery approvals, and agent assignments.",
    },
    "lead": {
        "rank": 40,
        "label": "Pod Lead (5-10 Yr)",
        "can_manage_users": False,
        "default_seat": "H06",
        "base_modules": ["tasks", "workflows", "knowledge", "settings", "training", "training_doc"],
        "description": "Technical / Functional Pod Lead overseeing 10+ agents and specialist squads.",
    },
    "specialist": {
        "rank": 30,
        "label": "Specialist / Engineer (2 Yr)",
        "can_manage_users": False,
        "default_seat": None,
        "base_modules": ["tasks", "knowledge", "settings", "training", "training_doc"],
        "description": "Mid-level specialist operating AI workflows in their assigned department.",
    },
    "fresher": {
        "rank": 20,
        "label": "Associate / Fresher (0-1 Yr)",
        "can_manage_users": False,
        "default_seat": None,
        "base_modules": ["tasks", "settings", "training", "training_doc"],
        "description": "Onboarding associate supervising 1–10 specialized agents inside their pod.",
    },
    "intern": {
        "rank": 10,
        "label": "Intern / Trainee",
        "can_manage_users": False,
        "default_seat": None,
        "base_modules": ["tasks", "settings", "training", "training_doc"],
        "description": "Trainee learning RKS AI workflows and assisting supervised operations.",
    },
}

DEPARTMENT_DEFAULT_MODULES: dict[str, list[str]] = {
    "MGT": ["executive", "approvals", "tasks", "workflows", "departments", "workforce", "audit"],
    "SAL": ["sales", "proposals", "quotations", "marketing", "knowledge"],
    "MKT": ["marketing", "sales", "knowledge", "adm"],
    "DEV": ["dev", "tasks", "workflows", "knowledge", "models", "agents"],
    "DAT": ["databi", "dev", "tasks", "workflows", "knowledge"],
    "SUP": ["support", "knowledge", "tasks", "adm"],
    "FIN": ["finance", "cost", "quotations", "adm", "approvals"],
    "HR": ["hr", "adm", "departments", "workforce", "settings"],
    "RND": ["research", "knowledge", "models", "agents", "workforce"],
    "OPS": ["workflows", "tasks", "adm", "integrations", "health", "audit"],
}

ALL_DEPARTMENT_CODES = set(DEPARTMENT_DEFAULT_MODULES.keys())
VALID_ORG_ROLES = set(ORG_ROLE_HIERARCHY.keys())

_USERNAME_RE = re.compile(r"^[a-zA-Z0-9][a-zA-Z0-9._-]{2,63}$")


def normalize_org_role(role: str | None, *, is_founder: bool = False) -> str:
    if is_founder:
        return "admin"
    candidate = (role or "specialist").strip().lower()
    if candidate not in VALID_ORG_ROLES:
        raise ValueError(f"Invalid org_role '{role}'. Allowed: {sorted(VALID_ORG_ROLES)}")
    return candidate


def get_role_rank(org_role: str | None, *, is_founder: bool = False) -> int:
    normalized = normalize_org_role(org_role, is_founder=is_founder)
    return int(ORG_ROLE_HIERARCHY[normalized]["rank"])


def sanitize_username(raw: str | None, fallback_email: str) -> str:
    """Validate an assigned User ID / username or generate a clean default from email."""
    if raw and raw.strip():
        candidate = raw.strip()
        if not _USERNAME_RE.match(candidate):
            raise ValueError(
                "User ID must be 3-64 chars, start with letter/digit, and use only letters, digits, '.', '_', '-'."
            )
        return candidate.lower()
    local_part = fallback_email.split("@", 1)[0]
    cleaned = re.sub(r"[^a-zA-Z0-9._-]+", ".", local_part).strip("._-") or "rks.user"
    if len(cleaned) < 3:
        cleaned = f"rks.{cleaned}"
    return cleaned[:64].lower()


def resolve_profile_modules(
    org_role: str,
    department_code: str,
    explicit_modules: list[str] | None = None,
) -> tuple[list[str], str]:
    """Return (allowed_modules, default_landing_module) based on assigned role & department."""
    norm_role = normalize_org_role(org_role)
    dept = (department_code or "MGT").strip().upper()
    if dept not in ALL_DEPARTMENT_CODES:
        dept = "MGT"

    if explicit_modules and len(explicit_modules) > 0:
        if "*" in explicit_modules:
            return ["*"], "executive"
        seen: list[str] = []
        for m in [*explicit_modules, "settings", "training", "training_doc"]:
            if m and m not in seen:
                seen.append(m)
        return seen, seen[0]

    role_cfg = ORG_ROLE_HIERARCHY[norm_role]
    if "*" in role_cfg["base_modules"]:
        return ["*"], "executive"

    dept_mods = DEPARTMENT_DEFAULT_MODULES.get(dept, ["tasks"])
    combined: list[str] = []
    for m in [*dept_mods, *role_cfg["base_modules"]]:
        if m not in combined:
            combined.append(m)
    default_mod = dept_mods[0] if dept_mods else combined[0]
    if norm_role == "hr":
        default_mod = "hr"
    return combined, default_mod


def get_effective_actor_role(is_founder: bool, org_role: str | None, seats: list[str]) -> str:
    if is_founder or "H01" in seats:
        return "admin"
    norm = normalize_org_role(org_role)
    if norm in {"admin", "vp", "hr"}:
        return norm
    if "H10" in seats:
        return "hr"
    return norm


def assert_can_manage_target_role(
    *,
    actor_user_id: str,
    actor_is_founder: bool,
    actor_org_role: str,
    actor_seats: list[str],
    target_user_id: str | None,
    target_is_founder: bool,
    target_current_role: str | None,
    new_org_role: str,
    target_seats: list[str] | None = None,
) -> str:
    """Enforce Admin > VP > HR hierarchy for user creation, promotion, and demotion."""
    actor_eff = get_effective_actor_role(actor_is_founder, actor_org_role, actor_seats)
    if actor_eff not in {"admin", "vp", "hr"}:
        raise PermissionError("Only Admin, Vice President (VP), or HR can assign or change employee roles.")

    if target_user_id and target_user_id == actor_user_id:
        raise PermissionError("Self-promotion, self-demotion, or self-role reassignment is prohibited.")

    if target_is_founder and not actor_is_founder:
        raise PermissionError("Only the Founder account can modify the Founder role.")

    new_norm = normalize_org_role(new_org_role)
    if actor_eff == "admin":
        if target_is_founder and new_norm != "admin":
            raise PermissionError("Cannot demote the Founder account below Admin.")
        return actor_eff

    actor_rank = ORG_ROLE_HIERARCHY[actor_eff]["rank"]
    new_rank = ORG_ROLE_HIERARCHY[new_norm]["rank"]

    if target_current_role is not None:
        curr_norm = normalize_org_role(target_current_role, is_founder=target_is_founder)
        curr_rank = ORG_ROLE_HIERARCHY[curr_norm]["rank"]
        if curr_rank >= actor_rank:
            raise PermissionError(
                f"{actor_eff.upper()} cannot modify or demote a user holding '{curr_norm}' (equal or higher authority)."
            )

    if new_rank >= actor_rank:
        raise PermissionError(
            f"{actor_eff.upper()} cannot assign or promote a user to '{new_norm}' (equal or higher authority)."
        )

    if target_seats:
        restricted = {"H01"} if actor_eff == "vp" else {"H01", "H02"}
        blocked = restricted.intersection(target_seats)
        if blocked:
            raise PermissionError(
                f"{actor_eff.upper()} is not authorized to assign supervisory seat(s): {sorted(blocked)}."
            )

    return actor_eff


def classify_role_transition(old_role: str, new_role: str) -> str:
    old_rank = get_role_rank(old_role)
    new_rank = get_role_rank(new_role)
    if new_rank > old_rank:
        return "promotion"
    if new_rank < old_rank:
        return "demotion"
    return "role_update"


def list_role_catalog_for_actor(actor_role: str) -> list[dict[str, Any]]:
    eff_rank = ORG_ROLE_HIERARCHY.get(actor_role, {}).get("rank", 0)
    rows: list[dict[str, Any]] = []
    for code, cfg in sorted(ORG_ROLE_HIERARCHY.items(), key=lambda kv: kv[1]["rank"], reverse=True):
        rows.append(
            {
                "code": code,
                "label": cfg["label"],
                "rank": cfg["rank"],
                "can_manage_users": cfg["can_manage_users"],
                "default_seat": cfg["default_seat"],
                "description": cfg["description"],
                "assignable_by_me": actor_role == "admin" or cfg["rank"] < eff_rank,
            }
        )
    return rows
