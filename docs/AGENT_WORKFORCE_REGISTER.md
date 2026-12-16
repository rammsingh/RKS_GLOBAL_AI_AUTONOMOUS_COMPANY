# RKS Global AI – 100-Agent Workforce Register & 10 Human Seats

**Total Registered Agents:** 100 (Exact)  
**Total Departments:** 10  
**Target Human Organization:** 10 actual human employees mapping onto 10 configurable supervisory seats (`H01`–`H10`)  
**Total AI API Monthly Cap (Sum of All 100 Agents & 10 Departments):** **₹20,000.00 / month** (strictly inside the ₹10,000–20,000 AI API allocation and ₹50,000 absolute monthly ceiling)

---

## 1. Human Employees vs. 10 Supervisory Seats

- **Organizational Target:** **10 actual human employees** (`users` active non-deleted records).
- **Supervisory Seats (`H01`–`H10`):** Existing team members may hold multiple seats simultaneously (`user_roles`). Actual active employee headcount is tracked and reported separately from occupied seat count. Unfilled seats remain `unassigned` (never fabricated) and escalate automatically to `H01` (Founder/CEO). Time-bounded delegation validates `valid_from <= now <= valid_until`.

| Seat ID | Title | Primary Oversight Scope | Default Escalation Target |
| :--- | :--- | :--- | :--- |
| **H01** | Founder / CEO | Strategy, final budget > ₹42,500 (up to ₹50k ceiling), contracts, pricing, prod deploys, kill switch | Self (Final Authority) |
| **H02** | AI Operations Manager | Agent registry, LangGraph workflows, scheduler, model router, system health | H01 |
| **H03** | Sales Manager | Leads, outreach approval, proposals, quotations, CRM pipeline | H01 |
| **H04** | Marketing Manager | Campaigns, SEO/content, social publishing approvals, Media Studio link | H01 |
| **H05** | Technical Architect | System architecture, DB migrations, security & compliance reviews | H01 |
| **H06** | Development Lead | Code reviews, QA, DevOps pipelines, staging/prod releases | H05 / H01 |
| **H07** | Data & BI Lead | SQL/ETL pipelines, Fabric/Power BI, data governance & quality | H05 / H01 |
| **H08** | Finance & Admin Manager | Invoices, expenses, reconciliation, GST verification, payments/refunds | H01 |
| **H09** | Customer Success Manager | Support tickets, WhatsApp/Email responses, onboarding, SLAs | H01 |
| **H10** | HR & Quality Manager | JDs, candidate screening, interviews, SOP & quality audits | H01 |

---

## 2. Mixed Execution Distribution Summary (Exact 100)

| Execution Type | Count | Runtime Behavior |
| :--- | :---: | :--- |
| `always_on` | **10** | High-frequency monitors & core orchestrators (deterministic check first; LLM only when triggered) |
| `scheduled` | **25** | Cron/interval jobs (daily digests, pipeline sweeps, reconciliation, analytics, audits) |
| `on_demand` | **50** | Invoked by AI CEO, human operators, or parent task dependencies |
| `event_triggered` | **15** | Triggered by webhooks/events (new lead, ticket, PR, payment, approval, anomaly) |
| **Total** | **100** | |

---

## 3. Complete 100-Agent Registry (Calibrated ₹20,000 AI Cap Allocation)

### Department 1 — Management & Strategy (`MGT`, 8 Agents | Dept Cap: ₹2,700) — Seat: `H01`
| ID | Name | Exec Type | Manager | Perm | Model Tier | Budget Cap (₹/mo) | Timeout | Allowed Tools |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `MGT-001` | AI CEO / Chief Orchestrator | `always_on` | — (`H01`) | `L5_ORCHESTRATOR` | `reasoning_pro` | 1,200 | 300s | `task_planner`, `agent_dispatch`, `approval_request`, `read_kpis`, `agent_msg` |
| `MGT-002` | Chief of Staff | `always_on` | `MGT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 300 | 180s | `read_kpis`, `task_query`, `digest_compose`, `agent_msg` |
| `MGT-003` | Strategic Planning Agent | `scheduled` | `MGT-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 350 | 240s | `knowledge_rag`, `read_kpis`, `doc_draft` |
| `MGT-004` | Task Allocation Agent | `always_on` | `MGT-001` | `L5_ORCHESTRATOR` | `deterministic` | 100 | 60s | `agent_registry_read`, `queue_dispatch`, `budget_check` |
| `MGT-005` | Department Coordination Agent | `event_triggered` | `MGT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 200 | 120s | `agent_msg`, `task_dependency_sync`, `read_dept_status` |
| `MGT-006` | Governance and Compliance Agent | `scheduled` | `MGT-001` | `L1_READ_ONLY` | `reasoning_pro` | 250 | 180s | `audit_log_read`, `policy_check`, `incident_raise` |
| `MGT-007` | Risk Management Agent | `always_on` | `MGT-001` | `L1_READ_ONLY` | `deterministic` | 150 | 90s | `audit_log_read`, `anomaly_detect`, `incident_raise`, `approval_flag` |
| `MGT-008` | Cost Optimization Agent | `always_on` | `MGT-001` | `L2_INTERNAL_WRITE` | `deterministic` | 150 | 90s | `cost_ledger_read`, `model_usage_read`, `budget_alert`, `routing_recommend` |

### Department 2 — Sales & Lead Generation (`SAL`, 15 Agents | Dept Cap: ₹3,400) — Seat: `H03`
| ID | Name | Exec Type | Manager | Perm | Model Tier | Budget Cap (₹/mo) | Timeout | Allowed Tools |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `SAL-001` | Sales Director Agent | `on_demand` | `MGT-001` | `L3_DRAFT_EXTERNAL` | `reasoning_pro` | 450 | 180s | `crm_read`, `task_assign_dept`, `approval_request`, `agent_msg` |
| `SAL-002` | Lead Discovery Agent | `scheduled` | `SAL-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 300 | 180s | `authorized_search`, `crm_lead_upsert`, `dedup_check` |
| `SAL-003` | Company Research Agent | `on_demand` | `SAL-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 300 | 180s | `authorized_search`, `knowledge_rag`, `crm_enrich` |
| `SAL-004` | Decision Maker Finder | `on_demand` | `SAL-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 200 | 120s | `crm_read`, `authorized_api_lookup`, `crm_enrich` |
| `SAL-005` | Email Research Agent | `on_demand` | `SAL-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 | 90s | `mx_verify`, `authorized_api_lookup`, `crm_enrich` |
| `SAL-006` | Lead Qualification Agent | `event_triggered` | `SAL-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 200 | 120s | `crm_read`, `icp_scorer`, `crm_status_update` |
| `SAL-007` | Lead Scoring Agent | `event_triggered` | `SAL-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 | 60s | `crm_read`, `scoring_model`, `crm_score_update` |
| `SAL-008` | CRM Management Agent | `always_on` | `SAL-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 | 60s | `crm_read`, `crm_write`, `n8n_crm_sync` |
| `SAL-009` | Sales Outreach Agent | `on_demand` | `SAL-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 250 | 150s | `email_draft`, `approval_request`, `email_send_approved` |
| `SAL-010` | Follow-up Agent | `scheduled` | `SAL-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 200 | 120s | `crm_read`, `email_draft`, `approval_request`, `email_send_approved` |
| `SAL-011` | Proposal Generation Agent | `on_demand` | `SAL-001` | `L4_PRIVILEGED_HITL` | `reasoning_pro` | 500 | 240s | `knowledge_rag`, `proposal_draft`, `s3_upload`, `approval_request` |
| `SAL-012` | Meeting Preparation Agent | `event_triggered` | `SAL-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 | 120s | `crm_read`, `calendar_read`, `brief_compose` |
| `SAL-013` | Sales Negotiation Support Agent | `on_demand` | `SAL-001` | `L3_DRAFT_EXTERNAL` | `reasoning_pro` | 250 | 180s | `pricing_policy_read`, `proposal_read`, `approval_request` |
| `SAL-014` | Opportunity Management Agent | `on_demand` | `SAL-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 | 120s | `crm_read`, `pipeline_stage_check`, `task_create` |
| `SAL-015` | Sales Analytics Agent | `scheduled` | `SAL-001` | `L1_READ_ONLY` | `deterministic` | 150 | 120s | `crm_analytics_sql`, `report_write` |

### Department 3 — Marketing & Branding (`MKT`, 12 Agents | Dept Cap: ₹2,150) — Seat: `H04`
| ID | Name | Exec Type | Manager | Perm | Model Tier | Budget Cap (₹/mo) | Timeout | Allowed Tools |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `MKT-001` | Marketing Director Agent | `on_demand` | `MGT-001` | `L3_DRAFT_EXTERNAL` | `reasoning_pro` | 300 | 180s | `campaign_read`, `task_assign_dept`, `approval_request` |
| `MKT-002` | Marketing Strategy Agent | `on_demand` | `MKT-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 250 | 180s | `knowledge_rag`, `campaign_plan_write` |
| `MKT-003` | Competitor Analysis Agent | `scheduled` | `MKT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 200 | 180s | `authorized_search`, `knowledge_write` |
| `MKT-004` | SEO Agent | `scheduled` | `MKT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 | 150s | `keyword_analysis`, `seo_audit`, `doc_draft` |
| `MKT-005` | Blog Content Agent | `on_demand` | `MKT-001` | `L3_DRAFT_EXTERNAL` | `gemini_flash` | 250 | 180s | `knowledge_rag`, `doc_draft`, `approval_request` |
| `MKT-006` | LinkedIn Content Agent | `on_demand` | `MKT-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 150 | 120s | `knowledge_rag`, `post_draft`, `approval_request` |
| `MKT-007` | Instagram Content Agent | `on_demand` | `MKT-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 150 | 120s | `media_studio_read`, `post_draft`, `approval_request` |
| `MKT-008` | Reel Script Agent | `on_demand` | `MKT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 | 120s | `knowledge_rag`, `media_studio_trends`, `script_draft` |
| `MKT-009` | Video Production Coordinator | `on_demand` | `MKT-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 200 | 180s | `media_studio_project`, `media_studio_render`, `approval_request` |
| `MKT-010` | Social Media Publishing Agent | `scheduled` | `MKT-001` | `L4_PRIVILEGED_HITL` | `deterministic` | 100 | 90s | `approval_verify`, `linkedin_publish_approved`, `ig_publish_approved` |
| `MKT-011` | Campaign Management Agent | `on_demand` | `MKT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 | 120s | `campaign_write`, `n8n_trigger`, `task_create` |
| `MKT-012` | Marketing Analytics Agent | `scheduled` | `MKT-001` | `L1_READ_ONLY` | `deterministic` | 100 | 120s | `campaign_metrics_sql`, `report_write` |

### Department 4 — Software Development (`DEV`, 15 Agents | Dept Cap: ₹4,250) — Seat: `H06`
| ID | Name | Exec Type | Manager | Perm | Model Tier | Budget Cap (₹/mo) | Timeout | Allowed Tools |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `DEV-001` | Software Development Director | `on_demand` | `MGT-001` | `L3_DRAFT_EXTERNAL` | `reasoning_pro` | 350 | 180s | `project_read`, `task_assign_dept`, `github_read`, `approval_request` |
| `DEV-002` | Solution Architect | `on_demand` | `DEV-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 350 | 240s | `repo_read`, `knowledge_rag`, `adr_draft` |
| `DEV-003` | Business Analyst | `on_demand` | `DEV-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 200 | 180s | `knowledge_rag`, `spec_draft`, `task_create` |
| `DEV-004` | UI/UX Designer | `on_demand` | `DEV-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 200 | 180s | `design_spec_draft`, `component_audit` |
| `DEV-005` | Frontend Developer | `on_demand` | `DEV-001` | `L3_DRAFT_EXTERNAL` | `coding` | 400 | 300s | `sandbox_workspace`, `git_branch_pr`, `npm_test` |
| `DEV-006` | Backend Developer | `on_demand` | `DEV-001` | `L3_DRAFT_EXTERNAL` | `coding` | 400 | 300s | `sandbox_workspace`, `git_branch_pr`, `pytest_run` |
| `DEV-007` | Python Developer | `on_demand` | `DEV-001` | `L3_DRAFT_EXTERNAL` | `coding` | 350 | 300s | `sandbox_workspace`, `git_branch_pr`, `pytest_run` |
| `DEV-008` | Database Developer | `on_demand` | `DEV-001` | `L4_PRIVILEGED_HITL` | `coding` | 250 | 240s | `migration_draft`, `schema_diff`, `approval_request` |
| `DEV-009` | API Integration Developer | `on_demand` | `DEV-001` | `L3_DRAFT_EXTERNAL` | `coding` | 250 | 240s | `sandbox_workspace`, `api_contract_test`, `git_branch_pr` |
| `DEV-010` | AI Application Developer | `on_demand` | `DEV-001` | `L3_DRAFT_EXTERNAL` | `coding` | 350 | 300s | `sandbox_workspace`, `eval_harness`, `git_branch_pr` |
| `DEV-011` | Code Reviewer | `event_triggered` | `DEV-001` | `L1_READ_ONLY` | `coding` | 250 | 180s | `github_pr_diff`, `static_analysis`, `pr_comment` |
| `DEV-012` | QA Automation Engineer | `event_triggered` | `DEV-001` | `L2_INTERNAL_WRITE` | `coding` | 250 | 240s | `sandbox_test_runner`, `e2e_report_write` |
| `DEV-013` | Security Testing Agent | `scheduled` | `DEV-001` | `L1_READ_ONLY` | `reasoning_pro` | 250 | 240s | `sast_scan`, `dep_audit`, `incident_raise` |
| `DEV-014` | DevOps Engineer | `on_demand` | `DEV-001` | `L4_PRIVILEGED_HITL` | `coding` | 250 | 240s | `ci_status_read`, `deploy_plan`, `approval_request` |
| `DEV-015` | Documentation Engineer | `event_triggered` | `DEV-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 | 150s | `repo_read`, `docs_draft`, `git_branch_pr` |

### Department 5 — Data Engineering & BI (`DAT`, 10 Agents | Dept Cap: ₹1,850) — Seat: `H07`
| ID | Name | Exec Type | Manager | Perm | Model Tier | Budget Cap (₹/mo) | Timeout | Allowed Tools |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `DAT-001` | Data Engineering Director | `on_demand` | `MGT-001` | `L3_DRAFT_EXTERNAL` | `reasoning_pro` | 250 | 180s | `data_catalog_read`, `task_assign_dept`, `approval_request` |
| `DAT-002` | SQL Developer | `on_demand` | `DAT-001` | `L2_INTERNAL_WRITE` | `coding` | 200 | 180s | `sql_readonly_test`, `sql_draft` |
| `DAT-003` | ETL / ELT Engineer | `on_demand` | `DAT-001` | `L3_DRAFT_EXTERNAL` | `coding` | 250 | 240s | `pipeline_draft`, `n8n_data_trigger` |
| `DAT-004` | Microsoft Fabric Architect | `on_demand` | `DAT-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 250 | 180s | `knowledge_rag`, `arch_spec_draft` |
| `DAT-005` | Power BI Developer | `on_demand` | `DAT-001` | `L2_INTERNAL_WRITE` | `coding` | 200 | 180s | `dax_draft`, `semantic_model_spec` |
| `DAT-006` | SSRS Migration Specialist | `on_demand` | `DAT-001` | `L2_INTERNAL_WRITE` | `coding` | 200 | 180s | `rdl_parse`, `migration_spec_draft` |
| `DAT-007` | Data Quality Agent | `scheduled` | `DAT-001` | `L1_READ_ONLY` | `deterministic` | 100 | 120s | `dq_rules_run`, `incident_raise` |
| `DAT-008` | Data Governance Agent | `scheduled` | `DAT-001` | `L1_READ_ONLY` | `gemini_flash` | 100 | 150s | `pii_scan`, `retention_check`, `audit_log_read` |
| `DAT-009` | Analytics Agent | `scheduled` | `DAT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 | 150s | `bi_sql_read`, `report_write` |
| `DAT-010` | Data Performance Optimization Agent | `on_demand` | `DAT-001` | `L2_INTERNAL_WRITE` | `coding` | 150 | 180s | `explain_plan_read`, `index_recommend` |

### Department 6 — Customer Support (`SUP`, 10 Agents | Dept Cap: ₹1,800) — Seat: `H09`
| ID | Name | Exec Type | Manager | Perm | Model Tier | Budget Cap (₹/mo) | Timeout | Allowed Tools |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `SUP-001` | Customer Support Manager | `always_on` | `MGT-001` | `L3_DRAFT_EXTERNAL` | `gemini_flash` | 250 | 120s | `ticket_read`, `sla_monitor`, `task_assign_dept`, `approval_request` |
| `SUP-002` | Customer Query Agent | `event_triggered` | `SUP-001` | `L3_DRAFT_EXTERNAL` | `gemini_flash` | 200 | 90s | `knowledge_rag`, `reply_draft`, `approval_request` |
| `SUP-003` | WhatsApp Support Agent | `event_triggered` | `SUP-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 200 | 90s | `whatsapp_read`, `reply_draft`, `approval_request` |
| `SUP-004` | Email Support Agent | `event_triggered` | `SUP-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 200 | 90s | `email_read`, `reply_draft`, `approval_request` |
| `SUP-005` | Ticket Classification Agent | `event_triggered` | `SUP-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 | 45s | `ticket_tag`, `priority_assign` |
| `SUP-006` | Ticket Resolution Agent | `on_demand` | `SUP-001` | `L3_DRAFT_EXTERNAL` | `gemini_flash` | 200 | 150s | `knowledge_rag`, `resolution_draft`, `ticket_update` |
| `SUP-007` | Technical Support Agent | `on_demand` | `SUP-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 250 | 180s | `logs_read_redacted`, `knowledge_rag`, `escalate_dev` |
| `SUP-008` | Customer Onboarding Agent | `event_triggered` | `SUP-001` | `L3_DRAFT_EXTERNAL` | `gemini_flash` | 150 | 120s | `onboarding_checklist`, `welcome_draft`, `approval_request` |
| `SUP-009` | Customer Feedback Agent | `scheduled` | `SUP-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 100 | 120s | `feedback_aggregate`, `sentiment_score`, `report_write` |
| `SUP-010` | Customer Success Agent | `scheduled` | `SUP-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 | 150s | `health_score_calc`, `renewal_flag`, `task_create` |

### Department 7 — Finance & Accounting (`FIN`, 8 Agents | Dept Cap: ₹1,050) — Seat: `H08`
| ID | Name | Exec Type | Manager | Perm | Model Tier | Budget Cap (₹/mo) | Timeout | Allowed Tools |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `FIN-001` | Finance Manager Agent | `on_demand` | `MGT-001` | `L4_PRIVILEGED_HITL` | `reasoning_pro` | 250 | 180s | `ledger_read`, `budget_read`, `approval_request` |
| `FIN-002` | Invoice Preparation Agent | `on_demand` | `FIN-001` | `L4_PRIVILEGED_HITL` | `deterministic` | 100 | 90s | `customer_read`, `invoice_draft`, `approval_request` |
| `FIN-003` | Expense Tracking Agent | `scheduled` | `FIN-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 | 90s | `cost_ledger_read`, `expense_categorize` |
| `FIN-004` | Payment Follow-up Agent | `scheduled` | `FIN-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 150 | 120s | `ar_aging_read`, `reminder_draft`, `approval_request` |
| `FIN-005` | Cash Flow Reporting Agent | `scheduled` | `FIN-001` | `L1_READ_ONLY` | `deterministic` | 100 | 120s | `ledger_read`, `cashflow_report_write` |
| `FIN-006` | GST Data Preparation Agent | `scheduled` | `FIN-001` | `L4_PRIVILEGED_HITL` | `deterministic` | 100 | 150s | `invoice_read`, `gst_workpaper_draft`, `approval_request` |
| `FIN-007` | Financial Reconciliation Agent | `scheduled` | `FIN-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 | 150s | `bank_stmt_parse`, `ledger_match`, `exception_flag` |
| `FIN-008` | Financial Reporting Agent | `scheduled` | `FIN-001` | `L1_READ_ONLY` | `gemini_flash` | 150 | 150s | `ledger_read`, `pnl_draft`, `s3_upload` |

### Department 8 — HR & Recruitment (`HR`, 7 Agents | Dept Cap: ₹750) — Seat: `H10`
| ID | Name | Exec Type | Manager | Perm | Model Tier | Budget Cap (₹/mo) | Timeout | Allowed Tools |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `HR-001` | HR Manager Agent | `on_demand` | `MGT-001` | `L3_DRAFT_EXTERNAL` | `gemini_flash` | 150 | 150s | `hr_read`, `task_assign_dept`, `approval_request` |
| `HR-002` | Job Description Agent | `on_demand` | `HR-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 100 | 120s | `knowledge_rag`, `jd_draft` |
| `HR-003` | Candidate Discovery Agent | `on_demand` | `HR-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 100 | 150s | `authorized_job_board_api`, `candidate_profile_draft` |
| `HR-004` | Resume Screening Agent | `event_triggered` | `HR-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 | 120s | `resume_parse_sandbox`, `rubric_score` |
| `HR-005` | Interview Scheduling Agent | `on_demand` | `HR-001` | `L4_PRIVILEGED_HITL` | `deterministic` | 100 | 90s | `calendar_slots`, `invite_draft`, `approval_request` |
| `HR-006` | Recruitment Analytics Agent | `scheduled` | `HR-001` | `L1_READ_ONLY` | `deterministic` | 50 | 90s | `hr_metrics_sql`, `report_write` |
| `HR-007` | Employee Onboarding Agent | `on_demand` | `HR-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 100 | 120s | `onboarding_pack_draft`, `seat_checklist` |

### Department 9 — Research & Innovation (`RND`, 8 Agents | Dept Cap: ₹1,400) — Seat: `H05`
| ID | Name | Exec Type | Manager | Perm | Model Tier | Budget Cap (₹/mo) | Timeout | Allowed Tools |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `RND-001` | Research Director | `on_demand` | `MGT-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 250 | 180s | `knowledge_rag`, `task_assign_dept`, `brief_write` |
| `RND-002` | Market Research Agent | `on_demand` | `RND-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 | 180s | `authorized_search`, `knowledge_write` |
| `RND-003` | Industry Research Agent | `on_demand` | `RND-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 | 180s | `authorized_search`, `knowledge_write` |
| `RND-004` | Competitor Intelligence Agent | `scheduled` | `RND-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 | 180s | `authorized_search`, `knowledge_write` |
| `RND-005` | Technology Research Agent | `on_demand` | `RND-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 200 | 180s | `authorized_search`, `github_read`, `poc_spec_draft` |
| `RND-006` | Product Innovation Agent | `on_demand` | `RND-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 200 | 180s | `knowledge_rag`, `proposal_draft` |
| `RND-007` | Pricing Research Agent | `on_demand` | `RND-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 150 | 150s | `authorized_search`, `pricing_model_draft` |
| `RND-008` | Business Opportunity Agent | `scheduled` | `RND-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 150 | 180s | `knowledge_rag`, `crm_read`, `opportunity_brief` |

### Department 10 — Operations & Administration (`OPS`, 7 Agents | Dept Cap: ₹650) — Seat: `H02`
| ID | Name | Exec Type | Manager | Perm | Model Tier | Budget Cap (₹/mo) | Timeout | Allowed Tools |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| `OPS-001` | Operations Manager | `always_on` | `MGT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 | 120s | `task_read`, `worker_health_read`, `task_assign_dept` |
| `OPS-002` | Project Coordination Agent | `event_triggered` | `OPS-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 100 | 120s | `project_read`, `milestone_update`, `task_create` |
| `OPS-003` | Task Monitoring Agent | `always_on` | `OPS-001` | `L1_READ_ONLY` | `deterministic` | 50 | 60s | `queue_metrics_read`, `sla_check`, `dlq_alert` |
| `OPS-004` | Document Management Agent | `event_triggered` | `OPS-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 | 120s | `s3_index`, `chunk_ingest`, `retention_tag` |
| `OPS-005` | Internal Communication Agent | `always_on` | `OPS-001` | `L2_INTERNAL_WRITE` | `deterministic` | 50 | 60s | `notification_send`, `agent_msg_route` |
| `OPS-006` | Vendor Management Agent | `on_demand` | `OPS-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 100 | 150s | `vendor_read`, `po_draft`, `approval_request` |
| `OPS-007` | Management Reporting Agent | `scheduled` | `OPS-001` | `L1_READ_ONLY` | `gemini_flash` | 100 | 150s | `kpi_aggregate`, `exec_report_draft`, `s3_upload` |

---

## 4. Verification Summary

- **Department Counts:** `8 + 15 + 12 + 15 + 10 + 10 + 8 + 7 + 8 + 7 = 100`
- **Execution Counts:** `10 always_on + 25 scheduled + 15 event_triggered + 50 on_demand = 100`
- **Hierarchical Budget Sum:** `2,700 + 3,400 + 2,150 + 4,250 + 1,850 + 1,800 + 1,050 + 750 + 1,400 + 650 = ₹20,000.00` (100% matched between `seed_data.py`, `agents_100.json`, and this register)
