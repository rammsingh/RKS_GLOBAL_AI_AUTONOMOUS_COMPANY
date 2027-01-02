# 100-Agent Registry — RKS AI Automation OS

**Source of Truth:** [seed_data.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/backend/agents/seed_data.py) • [agents_100.json](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/agent_definitions/agents_100.json)  
**Total Agents:** **100** (`10` `always_on`, `25` `scheduled`, `15` `event_triggered`, `50` `on_demand`) • **Total Monthly AI Cap:** **₹20,000.00** (strictly within INR `50,000` atomic hard ceiling) • **QA Status:** `100 / 100 PASSED` in [test_closure_qa_complete.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/tests/test_closure_qa_complete.py) & [test_100_agents_and_10_humans.py](file:///c:/Projects/Github/RKS_GLOBAL_AI_AUTONOMOUS_COMPANY/tests/test_100_agents_and_10_humans.py)

---

### 1. Management & Strategy (`MGT`, 8 Agents | Cap: ₹2,700 | Supervisor: `H01`)
| Code | Name | Exec Mode | Manager | Perm | Model Pref | Cap (₹/mo) |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `MGT-001` | AI CEO / Chief Orchestrator | `always_on` | — (`H01`) | `L5_ORCHESTRATOR` | `reasoning_pro` | 1,200 |
| `MGT-002` | Chief of Staff | `always_on` | `MGT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 300 |
| `MGT-003` | Strategic Planning Agent | `scheduled` | `MGT-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 350 |
| `MGT-004` | Task Allocation Agent | `always_on` | `MGT-001` | `L5_ORCHESTRATOR` | `deterministic` | 100 |
| `MGT-005` | Department Coordination Agent | `event_triggered` | `MGT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 200 |
| `MGT-006` | Governance and Compliance Agent | `scheduled` | `MGT-001` | `L1_READ_ONLY` | `reasoning_pro` | 250 |
| `MGT-007` | Risk Management Agent | `always_on` | `MGT-001` | `L1_READ_ONLY` | `deterministic` | 150 |
| `MGT-008` | Cost Optimization Agent | `always_on` | `MGT-001` | `L2_INTERNAL_WRITE` | `deterministic` | 150 |

### 2. Sales & Lead Generation (`SAL`, 15 Agents | Cap: ₹3,400 | Supervisor: `H03`)
| Code | Name | Exec Mode | Manager | Perm | Model Pref | Cap (₹/mo) |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `SAL-001` | Sales Director Agent | `on_demand` | `MGT-001` | `L3_DRAFT_EXTERNAL` | `reasoning_pro` | 450 |
| `SAL-002` | Lead Discovery Agent | `scheduled` | `SAL-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 300 |
| `SAL-003` | Company Research Agent | `on_demand` | `SAL-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 300 |
| `SAL-004` | Decision Maker Finder | `on_demand` | `SAL-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 200 |
| `SAL-005` | Email Research Agent | `on_demand` | `SAL-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 |
| `SAL-006` | Lead Qualification Agent | `event_triggered` | `SAL-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 200 |
| `SAL-007` | Lead Scoring Agent | `event_triggered` | `SAL-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 |
| `SAL-008` | CRM Management Agent | `always_on` | `SAL-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 |
| `SAL-009` | Sales Outreach Agent | `on_demand` | `SAL-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 250 |
| `SAL-010` | Follow-up Agent | `scheduled` | `SAL-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 200 |
| `SAL-011` | Proposal Generation Agent | `on_demand` | `SAL-001` | `L4_PRIVILEGED_HITL` | `reasoning_pro` | 500 |
| `SAL-012` | Meeting Preparation Agent | `event_triggered` | `SAL-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 |
| `SAL-013` | Sales Negotiation Support Agent | `on_demand` | `SAL-001` | `L3_DRAFT_EXTERNAL` | `reasoning_pro` | 250 |
| `SAL-014` | Opportunity Management Agent | `on_demand` | `SAL-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 |
| `SAL-015` | Sales Analytics Agent | `scheduled` | `SAL-001` | `L1_READ_ONLY` | `deterministic` | 150 |

### 3. Marketing & Branding (`MKT`, 12 Agents | Cap: ₹2,150 | Supervisor: `H04`)
| Code | Name | Exec Mode | Manager | Perm | Model Pref | Cap (₹/mo) |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `MKT-001` | Marketing Director Agent | `on_demand` | `MGT-001` | `L3_DRAFT_EXTERNAL` | `reasoning_pro` | 300 |
| `MKT-002` | Marketing Strategy Agent | `on_demand` | `MKT-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 250 |
| `MKT-003` | Competitor Analysis Agent | `scheduled` | `MKT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 200 |
| `MKT-004` | SEO Agent | `scheduled` | `MKT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 |
| `MKT-005` | Blog Content Agent | `on_demand` | `MKT-001` | `L3_DRAFT_EXTERNAL` | `gemini_flash` | 250 |
| `MKT-006` | LinkedIn Content Agent | `on_demand` | `MKT-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 150 |
| `MKT-007` | Instagram Content Agent | `on_demand` | `MKT-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 150 |
| `MKT-008` | Reel Script Agent | `on_demand` | `MKT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 |
| `MKT-009` | Video Production Coordinator | `on_demand` | `MKT-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 200 |
| `MKT-010` | Social Media Publishing Agent | `scheduled` | `MKT-001` | `L4_PRIVILEGED_HITL` | `deterministic` | 100 |
| `MKT-011` | Campaign Management Agent | `on_demand` | `MKT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 |
| `MKT-012` | Marketing Analytics Agent | `scheduled` | `MKT-001` | `L1_READ_ONLY` | `deterministic` | 100 |

### 4. Software Development (`DEV`, 15 Agents | Cap: ₹4,250 | Supervisor: `H06`)
| Code | Name | Exec Mode | Manager | Perm | Model Pref | Cap (₹/mo) |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `DEV-001` | Software Development Director | `on_demand` | `MGT-001` | `L3_DRAFT_EXTERNAL` | `reasoning_pro` | 350 |
| `DEV-002` | Solution Architect | `on_demand` | `DEV-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 350 |
| `DEV-003` | Business Analyst | `on_demand` | `DEV-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 200 |
| `DEV-004` | UI/UX Designer | `on_demand` | `DEV-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 200 |
| `DEV-005` | Frontend Developer | `on_demand` | `DEV-001` | `L3_DRAFT_EXTERNAL` | `coding` | 400 |
| `DEV-006` | Backend Developer | `on_demand` | `DEV-001` | `L3_DRAFT_EXTERNAL` | `coding` | 400 |
| `DEV-007` | Python Developer | `on_demand` | `DEV-001` | `L3_DRAFT_EXTERNAL` | `coding` | 350 |
| `DEV-008` | Database Developer | `on_demand` | `DEV-001` | `L4_PRIVILEGED_HITL` | `coding` | 250 |
| `DEV-009` | API Integration Developer | `on_demand` | `DEV-001` | `L3_DRAFT_EXTERNAL` | `coding` | 250 |
| `DEV-010` | AI Application Developer | `on_demand` | `DEV-001` | `L3_DRAFT_EXTERNAL` | `coding` | 350 |
| `DEV-011` | Code Reviewer | `event_triggered` | `DEV-001` | `L1_READ_ONLY` | `coding` | 250 |
| `DEV-012` | QA Automation Engineer | `event_triggered` | `DEV-001` | `L2_INTERNAL_WRITE` | `coding` | 250 |
| `DEV-013` | Security Testing Agent | `scheduled` | `DEV-001` | `L1_READ_ONLY` | `reasoning_pro` | 250 |
| `DEV-014` | DevOps Engineer | `on_demand` | `DEV-001` | `L4_PRIVILEGED_HITL` | `coding` | 250 |
| `DEV-015` | Documentation Engineer | `event_triggered` | `DEV-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 |

### 5. Data Engineering & BI (`DAT`, 10 Agents | Cap: ₹1,850 | Supervisor: `H07`)
| Code | Name | Exec Mode | Manager | Perm | Model Pref | Cap (₹/mo) |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `DAT-001` | Data Engineering Director | `on_demand` | `MGT-001` | `L3_DRAFT_EXTERNAL` | `reasoning_pro` | 250 |
| `DAT-002` | SQL Developer | `on_demand` | `DAT-001` | `L2_INTERNAL_WRITE` | `coding` | 200 |
| `DAT-003` | ETL / ELT Engineer | `on_demand` | `DAT-001` | `L3_DRAFT_EXTERNAL` | `coding` | 250 |
| `DAT-004` | Microsoft Fabric Architect | `on_demand` | `DAT-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 250 |
| `DAT-005` | Power BI Developer | `on_demand` | `DAT-001` | `L2_INTERNAL_WRITE` | `coding` | 200 |
| `DAT-006` | SSRS Migration Specialist | `on_demand` | `DAT-001` | `L2_INTERNAL_WRITE` | `coding` | 200 |
| `DAT-007` | Data Quality Agent | `scheduled` | `DAT-001` | `L1_READ_ONLY` | `deterministic` | 100 |
| `DAT-008` | Data Governance Agent | `scheduled` | `DAT-001` | `L1_READ_ONLY` | `gemini_flash` | 100 |
| `DAT-009` | Analytics Agent | `scheduled` | `DAT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 |
| `DAT-010` | Data Performance Optimization Agent | `on_demand` | `DAT-001` | `L2_INTERNAL_WRITE` | `coding` | 150 |

### 6. Customer Support (`SUP`, 10 Agents | Cap: ₹1,800 | Supervisor: `H09`)
| Code | Name | Exec Mode | Manager | Perm | Model Pref | Cap (₹/mo) |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `SUP-001` | Customer Support Manager | `always_on` | `MGT-001` | `L3_DRAFT_EXTERNAL` | `gemini_flash` | 250 |
| `SUP-002` | Customer Query Agent | `event_triggered` | `SUP-001` | `L3_DRAFT_EXTERNAL` | `gemini_flash` | 200 |
| `SUP-003` | WhatsApp Support Agent | `event_triggered` | `SUP-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 200 |
| `SUP-004` | Email Support Agent | `event_triggered` | `SUP-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 200 |
| `SUP-005` | Ticket Classification Agent | `event_triggered` | `SUP-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 |
| `SUP-006` | Ticket Resolution Agent | `on_demand` | `SUP-001` | `L3_DRAFT_EXTERNAL` | `gemini_flash` | 200 |
| `SUP-007` | Technical Support Agent | `on_demand` | `SUP-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 250 |
| `SUP-008` | Customer Onboarding Agent | `event_triggered` | `SUP-001` | `L3_DRAFT_EXTERNAL` | `gemini_flash` | 150 |
| `SUP-009` | Customer Feedback Agent | `scheduled` | `SUP-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 100 |
| `SUP-010` | Customer Success Agent | `scheduled` | `SUP-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 |

### 7. Finance & Accounting (`FIN`, 8 Agents | Cap: ₹1,050 | Supervisor: `H08`)
| Code | Name | Exec Mode | Manager | Perm | Model Pref | Cap (₹/mo) |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `FIN-001` | Finance Manager Agent | `on_demand` | `MGT-001` | `L4_PRIVILEGED_HITL` | `reasoning_pro` | 250 |
| `FIN-002` | Invoice Preparation Agent | `on_demand` | `FIN-001` | `L4_PRIVILEGED_HITL` | `deterministic` | 100 |
| `FIN-003` | Expense Tracking Agent | `scheduled` | `FIN-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 |
| `FIN-004` | Payment Follow-up Agent | `scheduled` | `FIN-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 150 |
| `FIN-005` | Cash Flow Reporting Agent | `scheduled` | `FIN-001` | `L1_READ_ONLY` | `deterministic` | 100 |
| `FIN-006` | GST Data Preparation Agent | `scheduled` | `FIN-001` | `L4_PRIVILEGED_HITL` | `deterministic` | 100 |
| `FIN-007` | Financial Reconciliation Agent | `scheduled` | `FIN-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 |
| `FIN-008` | Financial Reporting Agent | `scheduled` | `FIN-001` | `L1_READ_ONLY` | `gemini_flash` | 150 |

### 8. HR & Recruitment (`HR`, 7 Agents | Cap: ₹750 | Supervisor: `H10`)
| Code | Name | Exec Mode | Manager | Perm | Model Pref | Cap (₹/mo) |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `HR-001` | HR Manager Agent | `on_demand` | `MGT-001` | `L3_DRAFT_EXTERNAL` | `gemini_flash` | 150 |
| `HR-002` | Job Description Agent | `on_demand` | `HR-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 100 |
| `HR-003` | Candidate Discovery Agent | `on_demand` | `HR-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 100 |
| `HR-004` | Resume Screening Agent | `event_triggered` | `HR-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 |
| `HR-005` | Interview Scheduling Agent | `on_demand` | `HR-001` | `L4_PRIVILEGED_HITL` | `deterministic` | 100 |
| `HR-006` | Recruitment Analytics Agent | `scheduled` | `HR-001` | `L1_READ_ONLY` | `deterministic` | 50 |
| `HR-007` | Employee Onboarding Agent | `on_demand` | `HR-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 100 |

### 9. Research & Innovation (`RND`, 8 Agents | Cap: ₹1,400 | Supervisor: `H05`, except `RND-008 -> H01`)
| Code | Name | Exec Mode | Manager | Perm | Model Pref | Cap (₹/mo) |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `RND-001` | Research Director | `on_demand` | `MGT-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 250 |
| `RND-002` | Market Research Agent | `on_demand` | `RND-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 |
| `RND-003` | Industry Research Agent | `on_demand` | `RND-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 |
| `RND-004` | Competitor Intelligence Agent | `scheduled` | `RND-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 |
| `RND-005` | Technology Research Agent | `on_demand` | `RND-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 200 |
| `RND-006` | Product Innovation Agent | `on_demand` | `RND-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 200 |
| `RND-007` | Pricing Research Agent | `on_demand` | `RND-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 150 |
| `RND-008` | Global Market & Product Research Agent *(Supervisor: `H01`)* | `scheduled` | `MGT-001` | `L2_INTERNAL_WRITE` | `reasoning_pro` | 150 |

### 10. Operations & Administration (`OPS`, 7 Agents | Cap: ₹650 | Supervisor: `H02`)
| Code | Name | Exec Mode | Manager | Perm | Model Pref | Cap (₹/mo) |
| :--- | :--- | :--- | :--- | :--- | :--- | :---: |
| `OPS-001` | Operations Manager | `always_on` | `MGT-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 150 |
| `OPS-002` | Project Coordination Agent | `event_triggered` | `OPS-001` | `L2_INTERNAL_WRITE` | `gemini_flash` | 100 |
| `OPS-003` | Task Monitoring Agent | `always_on` | `OPS-001` | `L1_READ_ONLY` | `deterministic` | 50 |
| `OPS-004` | Document Management Agent | `event_triggered` | `OPS-001` | `L2_INTERNAL_WRITE` | `deterministic` | 100 |
| `OPS-005` | Internal Communication Agent | `always_on` | `OPS-001` | `L2_INTERNAL_WRITE` | `deterministic` | 50 |
| `OPS-006` | Vendor Management Agent | `on_demand` | `OPS-001` | `L4_PRIVILEGED_HITL` | `gemini_flash` | 100 |
| `OPS-007` | Management Reporting Agent | `scheduled` | `OPS-001` | `L1_READ_ONLY` | `gemini_flash` | 100 |
