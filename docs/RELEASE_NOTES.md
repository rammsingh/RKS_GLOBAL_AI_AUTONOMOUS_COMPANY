# Release Notes — December 2026 Development Closure & QA Release

**Base Commit Verified:** `52268c0` (`checkpoint-pre-closure-52268c0`)  
**Release Verdict:** **READY FOR AWS STAGING** (Not yet live/production deployed; external LLM/channel credentials pending)

---

## Highlights & Resolved Defects
1. **Dynamic Next.js Same-Origin API Proxy (`P1` Fixed):** Replaced build-time static `next.config.mjs` rewrites with live App Router runtime handlers ([route.ts](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/frontend/src/app/api/v1/%5B...path%5D/route.ts), [health/route.ts](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/frontend/src/app/health/route.ts)) and fixed [docker-compose.yml](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/docker-compose.yml) `BACKEND_INTERNAL_URL=http://backend:8000` so Docker containers and virtual HTTPS tunnels work seamlessly without hardcoded localhost ports.
2. **Cross-Tenant RBAC & Approval Replay Hardening (`P0` Fixed):**
   - [auth.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/api/auth.py): Enforced `tenant_id` membership on `assign_seat` and `delegate_seat`, validated `valid_until > valid_from`, prevented duplicate seat rows, logged seat assignments in `audit_logs`, and added `POST /api/v1/auth/logout` wired to UI Sign Out.
   - [admin_hr.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/api/admin_hr.py), [sales_to_quotation.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/workflows/sales_to_quotation.py), [enterprise.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/api/enterprise.py), [commercial.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/api/commercial.py): Bound `approval.tenant_id`, exact `action_category`, and target resource ID across WhatsApp send, JD publish, Offer Letter issue, Quotation outreach, Contract sign, and Invoice verify-and-issue gates (`403` on replay attempts).
3. **End-to-End Finance Invoice Lifecycle & Receivables Accuracy (`P0/P1` Fixed):** Added `POST /api/v1/finance/invoices/{id}/verify-and-issue` (`statutory_filing` HITL) and `/record-payment`, and fixed `/revenue/command-center` `outstanding_receivables_inr` calculation so contract cash does not distort unlinked invoice receivables.
4. **Performance & Mission Engine Fixes (`P1` Fixed):** Batched `compute_agent_performance` (`250` N+1 queries → `5` batch queries) and synchronized linked `Approval` / parent `Task` status inside `decide_mission()`.
5. **Safe Repository Cleanup & Canonical Docs:** Archived `37` historical phase documents to `docs/archive/`, removed/ignored generated `tsconfig.tsbuildinfo`, retained runtime-linked `docs/TRAINING_GUIDE.md`, and published all `18` canonical documents.
