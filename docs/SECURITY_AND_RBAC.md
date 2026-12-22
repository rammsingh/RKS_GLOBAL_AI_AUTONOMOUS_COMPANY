# Security & RBAC Governance — RKS AI Automation OS

---

## 1. Authentication, Session & Transport Security
- **Password Hashing:** Argon2id (`argon2-cffi`) via [auth.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/security/auth.py).
- **JWT & HttpOnly Cookie + Logout:** Access tokens signed HS256; HttpOnly/SameSite=Lax cookie (`secure=True` in `APP_ENV=production`) paired with `POST /api/v1/auth/logout` and HMAC-SHA256 CSRF validation on cookie mutations.
- **Production Secret Guard ([main.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/main.py#L31-L36)):** Refuses startup in `production` if `JWT_SECRET_KEY` (<32 chars / dev default) or `CSRF_SECRET_KEY` (<24 chars / dev default) is unsafe.
- **Security Headers & Rate Limiting:** Enforces `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Cache-Control: no-store` on `/api/*`, plus proxy-aware `X-Forwarded-For` `600 req/min` limiter.

## 2. Multi-Tenant RBAC, 10-Seat Governance & Closure P0 Fixes
- **Strict Tenant Isolation:** Every query, `User`, `Role`, `Approval`, `Mission`, `MemoryEntry`, `Invoice`, and `BusinessLead` filters strictly by `tenant_id`.
- **Closure P0-1 Fixed (`backend/api/auth.py`):** `assign_seat` and `delegate_seat` now verify user membership in `principal.tenant_id`, validate `valid_until > valid_from`, prevent duplicate seat rows, and emit `AuditLog` entries.
- **Closure P0-2 / P0-3 Fixed (`admin_hr.py`, `sales_to_quotation.py`, `enterprise.py`, `commercial.py`):** Execution gates verify `app.tenant_id == principal.tenant_id`, exact `action_category` (`whatsapp_outbound`, `hr_jd_publish`, `offer_letter_issue`, `quotation_commitment`/`discount_approval`, `contract`, `statutory_filing`), and linked resource/approval ID—preventing cross-category approval replay.

## 3. AI Safety, Tool Allowlists, Secrets & Budget Controls
- **Prompt Injection Defense ([prompt_defense.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/security/prompt_defense.py)):** Strips control tags and isolates untrusted prospects/tickets/memory inside `[UNTRUSTED_DATA ...]` fences; short-term `agent_memory` is never injected as system policy.
- **Memory Redaction & Scope ([memory_service.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/orchestration/memory_service.py)):** Auto-redacts `AIza...`, `sk-...`, `ghp_...`, `AKIA...`, `Bearer ...`, and private key blocks before persistence; `founder_only` memory returns `403` to non-`H01` seats.
- **SSRF Protection ([ssrf.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/security/ssrf.py)):** Blocks `169.254.169.254`, `127.0.0.1`, RFC1918 private/loopback/reserved IPs.
- **Atomic INR 50,000 Hard Budget Cap ([budgeting/service.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/budgeting/service.py)):** Pre-flight reservation locks `budget_policies` (`SELECT ... FOR UPDATE` on PostgreSQL / tenant asyncio lock locally) enforcing `25k` warning, `35k` review, `42.5k` Founder gate, `2.5k/day`, `20k` AI sum cap, and non-bypassable `50k` hard stop.
