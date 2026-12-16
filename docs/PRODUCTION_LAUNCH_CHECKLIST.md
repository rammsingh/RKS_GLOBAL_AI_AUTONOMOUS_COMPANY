# Production Launch Checklist & Authorization Gate

## A. Local Engineering Acceptance (All Completed & Verified)
- [x] All 100 agents registered & validated (`10 always_on / 25 scheduled / 50 on_demand / 15 event_triggered`, `₹20,000` AI cap).
- [x] All 10 departments configured with pause/resume kill switches.
- [x] All 10 supervisory seats (`H01`–`H10`) + multi-seat + `valid_from`/`valid_until` delegation + immediate revocation verified.
- [x] All 25 Command Center modules (24 Core + Module 25 `ADM`) implemented & wired to live backend endpoints.
- [x] All 15 workflows (`WF01`–`WF15`) & ADM workflows implemented & locally tested.
- [x] Atomic INR `₹50,000` budget ceiling + concurrent race protection verified (`16 / 16` pytest passed).
- [x] Dependency security advisories resolved (`npm audit` = **0 vulnerabilities** on `next@16.5.2`, `pip check` = clean).
- [x] Next.js production build & live `:8000` + `:3000` HTTP 200 smoke probe passed.
- [x] Backup/DR drill (`RTO=6.78ms`, `RPO=0` local) & deployment/rollback scripts verified.

## B. Remote & Founder Authorization Gate (Pending)
- [x] Founder approval & GitHub remote connection (`https://github.com/rammsingh/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY.git`) with Module 25 commit on `main`.
- [ ] Remote read-only audit of existing AWS `t3.micro`, n8n workflows, and PostgreSQL.
- [ ] Provision dedicated AWS EC2 `t3.medium` / `t3.large` + S3 bucket + Secrets Manager (keeping `t3.micro` isolated).
- [ ] Configure production `.env` secrets & API/channel credentials (`GEMINI_*`, `N8N_*`, `SMTP_*`, `WHATSAPP_*`, etc.).
- [ ] Run `./scripts/deploy_staging.sh` + live Playwright E2E smoke on staging.
- [ ] Explicit Founder sign-off for production DNS/TLS cutover and live external outreach.
