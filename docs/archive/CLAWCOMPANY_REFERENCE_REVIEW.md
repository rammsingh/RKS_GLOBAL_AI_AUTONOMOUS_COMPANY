# ClawCompany Reference Repository Review

**Reference Repository:** `https://github.com/Claw-Company/clawcompany` (inspected public README & architecture)  
**Purpose:** Architectural benchmark for RKS AI Automation OS (`ideas & capabilities only; zero proprietary code copied`).

## 1. Key Takeaways from ClawCompany
- **Chairman & Autonomous Decomposition:** One Chairman/Founder sets missions; a CEO-tier agent decomposes into workstreams and coordinates specialists (`Researcher`, `Analyst`, `Writer`, `Architect`, `QA`).
- **6 Organization Templates & 38 Roles:** General Purpose, YC Startup, Trading Desk, Research Lab, Software Dev, Harness Builder (`Planner/Generator/Evaluator`).
- **4-Layer Company Memory (~400 tokens injected):** `L4 Chairman Preferences`, `L3 Company Partitions` (Culture, Decisions, Learnings, Tech Stack + compression), `L2 Archive`, `L1 Session`.
- **Think–Act–Observe Loop + 9 Agent Tools:** Web Search, Web Fetch, Price Feed, Browser Use, Shell, Filesystem, HTTP, Code Interpreter, Memory Search.
- **Role-Based Model Tiering & Multi-Format Export:** Expensive reasoning models for CEO/review tiers and fast economical models for execution; PPT/Word/PDF report export.

## 2. Structural Differences vs. RKS AI Automation OS
| Dimension | ClawCompany | RKS AI Automation OS |
| :--- | :--- | :--- |
| **Target Org Size** | 1-Human OPC (`38` role templates) | **100 Specialized AI Agents**, **10 Canonical Departments**, **10 Supervisory Seats (`H01`–`H10`)** |
| **Backend & DB** | Node.js / lightweight local runner | **Python FastAPI + LangGraph + PostgreSQL (`pgvector`) + Redis + Alembic (`64` tables)** |
| **Governance & Budget** | BYOK cost tracking (`~$0.06/mission`) | **Backend-enforced HITL Approvals (`19` categories) + Atomic `₹50,000` Monthly Ceiling + `₹20,000` AI Sub-Cap** |
| **Enterprise Ops** | Mission reports & templates | **Full ERP/CRM (`Marketing -> CRM -> Proposals -> Quotations -> Contracts -> Delivery Milestones -> Invoicing/GST -> HR -> ADM`)** |
