# RKS Enterprise Agent Skill & Tool Registry Design

**Implementation:** `backend/models/enterprise.py` (`SkillDefinition`), `backend/models/workforce.py` (`AgentTool`), `backend/agents/enterprise_seed.py` (`SKILLS_SEED`), `GET /api/v1/enterprise/skills`.

## 1. Twelve Seeded Skill Domains (Permission-Controlled & Sandboxed)
`SKL-RESEARCH` (`research`), `SKL-WEB-SEARCH` (`web_search`), `SKL-DOC-PROC` (`document_processing`), `SKL-DATA-ANALYSIS` (`data_analysis`), `SKL-CODING` (`coding`), `SKL-QA` (`qa`), `SKL-CRM` (`crm`), `SKL-MARKETING` (`marketing`), `SKL-FINANCE` (`finance`), `SKL-REPORTING` (`reporting`), `SKL-SUPPORT` (`customer_support`), `SKL-DELIVERY` (`project_delivery`).

## 2. Security Controls
- Every skill specifies `allowed_departments_json`, `required_permission_level`, `risk_tier`, `requires_approval`, and `is_sandboxed=True`.
- Unrestricted arbitrary shell access and unrestricted external HTTP calls are prohibited; web fetch relies on `backend/security/ssrf.py`.
- High-risk capabilities (`SKL-CRM`, `SKL-MARKETING`, `SKL-FINANCE`, `SKL-SUPPORT` external delivery) force backend HITL `Approval` verification at actual execution time.
