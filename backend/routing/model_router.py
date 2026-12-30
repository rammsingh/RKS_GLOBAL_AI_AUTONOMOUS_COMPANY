"""Provider-independent AI Model Router with atomic budget reservation & graceful fallback."""

from dataclasses import dataclass
import hashlib
import time
from typing import Any

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.budgeting.service import BudgetExceededError, reconcile_budget, reserve_budget
from backend.core.config import get_settings
from backend.models.governance import ModelProvider, ModelUsage


@dataclass
class RoutingRequest:
    objective: str
    system_instructions: str
    user_payload: str
    intelligence_level: str = "standard"  # deterministic, economical, standard, reasoning, coding, private
    complexity: str = "medium"  # low, medium, high
    latency_requirement: str = "normal"  # low, normal, batch
    max_token_budget: int = 2000
    max_cost_inr: float = 15.0
    data_sensitivity: str = "internal"  # public, internal, confidential
    allowed_providers: list[str] | None = None
    agent_id: str | None = None
    department_id: str | None = None
    agent_run_id: str | None = None
    is_critical: bool = False
    use_cache: bool = True


@dataclass
class RoutingResult:
    provider_code: str
    model_name: str
    output_text: str
    prompt_tokens: int
    completion_tokens: int
    actual_cost_inr: float
    latency_ms: int
    fallback_used: bool
    cache_hit: bool = False


_ROUTER_RESPONSE_CACHE: dict[str, tuple[float, RoutingResult]] = {}
_CACHE_TTL_SECONDS = 900.0
_CACHE_MAX_ENTRIES = 256


def clear_router_cache() -> None:
    """Clear in-memory LLM response cache."""
    _ROUTER_RESPONSE_CACHE.clear()


def _estimate_cost_inr(provider_code: str, max_tokens: int) -> float:
    rates_per_1k = {
        "deterministic": 0.0,
        "ollama": 0.0,
        "openrouter": 0.0,
        "groq": 0.0,
        "gemini": 0.06,
        "deepseek": 0.12,
        "openai": 0.25,
    }
    return round((max_tokens / 1000.0) * rates_per_1k.get(provider_code, 0.15), 4)


def _deterministic_execute(req: RoutingRequest) -> tuple[str, int, int]:
    """Zero-cost deterministic rule & structured synthesis fallback when no paid API is required/configured."""
    prompt_tokens = max(1, len((req.system_instructions + req.user_payload).split()))
    summary = (
        f"[Deterministic Execution] Objective processed: {req.objective[:220]}. "
        f"Payload size={len(req.user_payload)} chars, sensitivity={req.data_sensitivity}."
    )
    completion_tokens = len(summary.split())
    return summary, prompt_tokens, completion_tokens


async def _call_gemini(model: str, system_prompt: str, user_prompt: str, max_tokens: int, api_key: str) -> tuple[str, int, int]:
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    payload = {
        "system_instruction": {"parts": [{"text": system_prompt}]},
        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
        "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.2},
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(url, params={"key": api_key}, json=payload)
        resp.raise_for_status()
        data = resp.json()
    text = data["candidates"][0]["content"]["parts"][0]["text"]
    usage = data.get("usageMetadata", {})
    return (
        text,
        int(usage.get("promptTokenCount", 250)),
        int(usage.get("candidatesTokenCount", 180)),
    )


async def _call_openai_compatible(
    base_url: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    max_tokens: int,
    api_key: str | None = None,
) -> tuple[str, int, int]:
    headers = {"Content-Type": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        "max_tokens": max_tokens,
        "temperature": 0.2,
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(f"{base_url.rstrip('/')}/chat/completions", headers=headers, json=payload)
        resp.raise_for_status()
        data = resp.json()
    text = data["choices"][0]["message"]["content"]
    usage = data.get("usage", {})
    return (
        text,
        int(usage.get("prompt_tokens", 250)),
        int(usage.get("completion_tokens", 180)),
    )


def select_candidate_chain(req: RoutingRequest) -> list[tuple[str, str]]:
    """Return ordered (provider_code, model_name) chain per routing policy."""
    settings = get_settings()
    if req.intelligence_level == "deterministic" or req.complexity == "low":
        chain = [("deterministic", "rule-engine-v1")]
    elif req.data_sensitivity == "confidential" or req.intelligence_level == "private":
        chain = [("ollama", settings.ollama_default_model), ("deterministic", "rule-engine-v1")]
    elif req.intelligence_level in {"economical", "free_first"}:
        chain = [
            ("groq", settings.groq_default_model),
            ("openrouter", settings.openrouter_free_model),
            ("ollama", settings.ollama_default_model),
            ("gemini", settings.gemini_flash_model),
            ("deepseek", "deepseek-chat"),
            ("deterministic", "rule-engine-v1"),
        ]
    elif req.intelligence_level in {"reasoning", "reasoning_pro"} or req.complexity == "high":
        chain = [
            ("gemini", settings.gemini_pro_model),
            ("openai", settings.openai_default_model),
            ("deepseek", "deepseek-reasoner"),
            ("deterministic", "rule-engine-v1"),
        ]
    elif req.intelligence_level == "coding":
        chain = [
            ("openai", settings.openai_default_model),
            ("deepseek", "deepseek-chat"),
            ("groq", settings.groq_default_model),
            ("gemini", settings.gemini_flash_model),
            ("deterministic", "rule-engine-v1"),
        ]
    else:
        chain = [
            ("groq", settings.groq_default_model),
            ("openrouter", settings.openrouter_free_model),
            ("gemini", settings.gemini_flash_model),
            ("deepseek", "deepseek-chat"),
            ("openai", settings.openai_default_model),
            ("deterministic", "rule-engine-v1"),
        ]

    if req.allowed_providers:
        allowed = set(req.allowed_providers) | {"deterministic"}
        chain = [pair for pair in chain if pair[0] in allowed]
    return chain


async def route_and_execute(
    db: AsyncSession, tenant_id: str, req: RoutingRequest
) -> RoutingResult:
    """Select an authorized configured provider, check response cache, reserve budget atomically, execute, and record usage."""
    settings = get_settings()
    candidates = select_candidate_chain(req)

    cache_key: str | None = None
    if req.use_cache and req.data_sensitivity != "confidential":
        raw_key = f"{settings.database_url}|{tenant_id}|{req.intelligence_level}|{req.complexity}|{req.system_instructions}|{req.user_payload}"
        cache_key = hashlib.sha256(raw_key.encode("utf-8")).hexdigest()
        cached_item = _ROUTER_RESPONSE_CACHE.get(cache_key)
        if cached_item:
            expires_at, cached_res = cached_item
            if time.monotonic() < expires_at:
                db.add(
                    ModelUsage(
                        tenant_id=tenant_id,
                        agent_run_id=req.agent_run_id,
                        agent_id=req.agent_id,
                        department_id=req.department_id,
                        provider_code="cache",
                        model_name=cached_res.model_name,
                        prompt_tokens=0,
                        completion_tokens=0,
                        estimated_cost_inr=0.0,
                        actual_cost_inr=0.0,
                        latency_ms=1,
                        status="cache_hit",
                    )
                )
                await db.flush()
                return RoutingResult(
                    provider_code=cached_res.provider_code,
                    model_name=cached_res.model_name,
                    output_text=cached_res.output_text,
                    prompt_tokens=0,
                    completion_tokens=0,
                    actual_cost_inr=0.0,
                    latency_ms=1,
                    fallback_used=False,
                    cache_hit=True,
                )
            _ROUTER_RESPONSE_CACHE.pop(cache_key, None)

    # Check configured providers in DB
    providers = {
        p.code: p
        for p in (await db.scalars(select(ModelProvider).where(ModelProvider.is_enabled.is_(True)))).all()
    }

    credential_map = {
        "deterministic": True,
        "gemini": bool(settings.gemini_api_key),
        "openai": bool(settings.openai_api_key),
        "deepseek": bool(settings.deepseek_api_key),
        "groq": bool(settings.groq_api_key),
        "openrouter": bool(settings.openrouter_api_key),
        "ollama": bool(settings.ollama_base_url),
    }

    fallback_used = False
    last_error: str | None = None

    for idx, (provider_code, model_name) in enumerate(candidates):
        if idx > 0:
            fallback_used = True
        prov_row = providers.get(provider_code)
        if prov_row and not prov_row.is_enabled:
            continue
        if not credential_map.get(provider_code, False):
            # Never call a provider without configured credentials
            continue

        est_inr = _estimate_cost_inr(provider_code, req.max_token_budget)
        if est_inr > req.max_cost_inr and provider_code != "deterministic":
            continue

        try:
            reservation_id = await reserve_budget(
                db=db,
                tenant_id=tenant_id,
                estimated_inr=est_inr,
                agent_id=req.agent_id,
                department_id=req.department_id,
                category="ai_api",
                is_critical=req.is_critical,
                notes=f"route:{provider_code}:{model_name}",
            )
        except BudgetExceededError:
            # If paid provider blocked by budget, allow deterministic zero-cost fallback only if non-paid
            if provider_code != "deterministic":
                continue
            raise

        started = time.perf_counter()
        try:
            if provider_code == "deterministic":
                out_text, p_tok, c_tok = _deterministic_execute(req)
                actual_inr = 0.0
            elif provider_code == "gemini":
                out_text, p_tok, c_tok = await _call_gemini(
                    model_name, req.system_instructions, req.user_payload, req.max_token_budget, settings.gemini_api_key
                )
                actual_inr = round(((p_tok + c_tok) / 1000.0) * 0.04, 4)
            elif provider_code == "openai":
                out_text, p_tok, c_tok = await _call_openai_compatible(
                    "https://api.openai.com/v1", model_name, req.system_instructions, req.user_payload, req.max_token_budget, settings.openai_api_key
                )
                actual_inr = round(((p_tok + c_tok) / 1000.0) * 0.14, 4)
            elif provider_code == "deepseek":
                out_text, p_tok, c_tok = await _call_openai_compatible(
                    settings.deepseek_base_url, model_name, req.system_instructions, req.user_payload, req.max_token_budget, settings.deepseek_api_key
                )
                actual_inr = round(((p_tok + c_tok) / 1000.0) * 0.08, 4)
            elif provider_code == "groq":
                out_text, p_tok, c_tok = await _call_openai_compatible(
                    "https://api.groq.com/openai/v1", model_name, req.system_instructions, req.user_payload, req.max_token_budget, settings.groq_api_key
                )
                actual_inr = 0.0
            elif provider_code == "openrouter":
                out_text, p_tok, c_tok = await _call_openai_compatible(
                    "https://openrouter.ai/api/v1", model_name, req.system_instructions, req.user_payload, req.max_token_budget, settings.openrouter_api_key
                )
                actual_inr = 0.0 if ":free" in model_name else round(((p_tok + c_tok) / 1000.0) * 0.05, 4)
            elif provider_code == "ollama":
                out_text, p_tok, c_tok = await _call_openai_compatible(
                    f"{settings.ollama_base_url.rstrip('/')}/v1", model_name, req.system_instructions, req.user_payload, req.max_token_budget
                )
                actual_inr = 0.0
            else:
                continue

            latency_ms = int((time.perf_counter() - started) * 1000)
            await reconcile_budget(db, reservation_id, actual_inr)
            db.add(
                ModelUsage(
                    tenant_id=tenant_id,
                    agent_run_id=req.agent_run_id,
                    agent_id=req.agent_id,
                    department_id=req.department_id,
                    provider_code=provider_code,
                    model_name=model_name,
                    prompt_tokens=p_tok,
                    completion_tokens=c_tok,
                    estimated_cost_inr=est_inr,
                    actual_cost_inr=actual_inr,
                    latency_ms=latency_ms,
                    status="success",
                )
            )
            await db.flush()
            result = RoutingResult(
                provider_code=provider_code,
                model_name=model_name,
                output_text=out_text,
                prompt_tokens=p_tok,
                completion_tokens=c_tok,
                actual_cost_inr=actual_inr,
                latency_ms=latency_ms,
                fallback_used=fallback_used,
                cache_hit=False,
            )
            if cache_key and out_text.strip():
                if len(_ROUTER_RESPONSE_CACHE) >= _CACHE_MAX_ENTRIES:
                    _ROUTER_RESPONSE_CACHE.pop(next(iter(_ROUTER_RESPONSE_CACHE)))
                _ROUTER_RESPONSE_CACHE[cache_key] = (time.monotonic() + _CACHE_TTL_SECONDS, result)
            return result
        except Exception as exc:
            last_error = str(exc)
            await reconcile_budget(db, reservation_id, 0.0)
            db.add(
                ModelUsage(
                    tenant_id=tenant_id,
                    agent_run_id=req.agent_run_id,
                    agent_id=req.agent_id,
                    department_id=req.department_id,
                    provider_code=provider_code,
                    model_name=model_name,
                    prompt_tokens=0,
                    completion_tokens=0,
                    estimated_cost_inr=est_inr,
                    actual_cost_inr=0.0,
                    latency_ms=int((time.perf_counter() - started) * 1000),
                    status="failed",
                )
            )
            await db.flush()

    raise RuntimeError(f"All model router candidates failed or were blocked: {last_error}")
