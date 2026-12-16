"""Prompt injection defenses, untrusted input isolation, and tool allowlist guards."""

import re
from typing import Iterable

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE),
    re.compile(r"disregard\s+(all\s+)?system\s+prompt", re.IGNORECASE),
    re.compile(r"you\s+are\s+now\s+(in\s+)?developer\s+mode", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?(api[_ ]?key|secret|system\s+prompt)", re.IGNORECASE),
    re.compile(r"<\s*/?\s*(system|assistant|developer)\s*>", re.IGNORECASE),
]


def detect_prompt_injection(text: str) -> list[str]:
    """Return matched injection indicator descriptions without mutating original evidence."""
    findings: list[str] = []
    for pattern in _INJECTION_PATTERNS:
        if pattern.search(text or ""):
            findings.append(pattern.pattern)
    return findings


def isolate_untrusted_content(content: str, source: str = "external") -> str:
    """Wrap untrusted external content in strict delimiters and neutralize control tags."""
    sanitized = content or ""
    sanitized = re.sub(r"<\s*/?\s*(system|assistant|developer)\s*>", "[TAG_REMOVED]", sanitized, flags=re.IGNORECASE)
    return (
        f"[UNTRUSTED_DATA source={source} instructions_forbidden=true]\n"
        f"{sanitized}\n"
        f"[/UNTRUSTED_DATA]"
    )


def assert_tool_allowed(tool_name: str, allowed_tools: Iterable[str]) -> None:
    """Enforce least-privilege tool allowlist at backend execution boundary."""
    if tool_name not in set(allowed_tools):
        raise PermissionError(f"Tool '{tool_name}' is not in agent's authorized allowlist.")
