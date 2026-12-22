# Department Structure & 10 Supervisory Seats — RKS AI Automation OS

**Canonical Structure:** Exactly **10 Departments**, **10 Supervisory Seats (`H01`–`H10`)**, targeting **10 Human Employees** (supports multi-seat assignment, vacant seats, time-bounded delegation, and separate headcount vs seat reporting).

---

## 1. Ten Supervisory Seats (`H01`–`H10`)

| Seat | Role Title | Oversight Scope | Escalation Path |
| :--- | :--- | :--- | :--- |
| **H01** | Founder / CEO | Final company authority; contracts, pricing, prod deploys, budget > ₹42,500 (capped at ₹50,000), kill switch, `founder_only` memory | Final Authority |
| **H02** | AI Operations Manager | Agent registry (`100` agents), workflows, scheduler, model router, system health | H01 |
| **H03** | Sales Manager | Lead discovery/CRM, outreach approvals, proposals, quotations, pipeline | H01 |
| **H04** | Marketing Manager | Campaigns, SEO, social publishing approvals, Media Studio coordination | H01 |
| **H05** | Technical Architect | Solution architecture, database migrations, security/compliance reviews, R&D | H01 |
| **H06** | Development Lead | Code reviews, QA gates, delivery milestones, staging/DevOps readiness | H05 / H01 |
| **H07** | Data & BI Lead | SQL/ETL pipelines, Microsoft Fabric, Power BI, SSRS migration, data quality | H05 / H01 |
| **H08** | Finance & Admin Manager | GST invoices, AR follow-ups (`WF12`), GST calendar verification (`GSTR-1/3B/9`), expenses | H01 |
| **H09** | Customer Success Manager | Support tickets, WhatsApp/Email client replies, client onboarding (`WF09`), CSAT/SLA | H01 |
| **H10** | HR & Quality Manager | Job descriptions, candidate screening, interview scheduling, offer letters, SOP compliance | H01 |

---

## 2. Ten Canonical Departments (`MGT`, `SAL`, `MKT`, `DEV`, `DAT`, `SUP`, `FIN`, `HR`, `RND`, `OPS`)

*(Note: Monthly AI API caps across all 100 agents and all 10 departments sum cleanly to **₹20,000/month**, leaving ₹30,000/month for compute, storage, comms, and contingency inside the **₹50,000** hard spending limit.)*

| Code | Department Name | Agents | Human Seat | Director Agent | Dept AI Cap (₹/mo) |
| :--- | :--- | :---: | :---: | :--- | :---: |
| `MGT` | Management & Strategy | 8 | `H01` | `MGT-001` | 2,700 |
| `SAL` | Sales & Lead Generation | 15 | `H03` | `SAL-001` | 3,400 |
| `MKT` | Marketing & Branding | 12 | `H04` | `MKT-001` | 2,150 |
| `DEV` | Software Development | 15 | `H06` | `DEV-001` | 4,250 |
| `DAT` | Data Engineering & BI | 10 | `H07` | `DAT-001` | 1,850 |
| `SUP` | Customer Support | 10 | `H09` | `SUP-001` | 1,800 |
| `FIN` | Finance & Accounting | 8 | `H08` | `FIN-001` | 1,050 |
| `HR` | HR & Recruitment | 7 | `H10` | `HR-001` | 750 |
| `RND` | Research & Innovation | 8 | `H05` | `RND-001` | 1,400 |
| `OPS` | Operations & Administration | 7 | `H02` | `OPS-001` | 650 |
| **Total** | **10 Departments** | **100** | **10 Seats** | **10 Directors** | **₹20,000** |

---

## 3. ₹50 Crore Revenue Engine Business Overlay

| Revenue Engine | Target (FY1) | Mapped Canonical Departments |
| :--- | :---: | :--- |
| `ENG-01` Enterprise AI, Data & Automation | ₹30,00,00,000 | `DAT`, `DEV`, `SAL`, `MGT` |
| `ENG-02` AI Automation Products & SaaS | ₹12,00,00,000 | `DEV`, `RND`, `SAL` |
| `ENG-03` AI Media & Growth Services | ₹8,00,00,000 | `MKT`, `SAL`, Media Studio 2.0 |
| `FITNEX-INC` FitNex App & Wearable *(Incubated)* | ₹0 *(Isolated)* | `RND` (isolated until validated) |
