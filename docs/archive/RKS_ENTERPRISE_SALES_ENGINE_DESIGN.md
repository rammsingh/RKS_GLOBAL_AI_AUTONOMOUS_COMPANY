# RKS Enterprise Sales Engine & Lifecycle Design

**Implementation:** `backend/workflows/sales_to_quotation.py`, `backend/api/commercial.py`, `backend/api/enterprise.py`, `frontend/src/components/ModuleViews.tsx`, `frontend/src/components/EnterpriseModules.tsx`.

## 1. End-to-End Commercial Lifecycle
`MARKETING & DEMAND GEN → LEAD DISCOVERY → QUALIFICATION (ICP) → SOLUTION DESIGN / PROPOSAL → QUOTATION (INR/USD/GBP) → HUMAN APPROVAL → CONTRACT (FY1 CAP + H01 HITL) → CLIENT ONBOARDING (WF09) → PROJECT DELIVERY → QA & CUSTOMER ACCEPTANCE → INVOICING (WF11) → AR FOLLOW-UP (WF12) → RENEWAL`

## 2. International Markets & Productized Offers
- Supports **India**, **USA**, **UK**, and **Middle East** with multi-currency (`INR`, `USD`, `GBP`) quotation/rate-card calculations and country segmentation filters.
- Includes the 5 productized enterprise offers (`OFFER-01..OFFER-05`) with scope, deliverables, exclusions, resource hours, expected cost, and gross margin targets.
- Every external email, WhatsApp template, social post, proposal, quotation, discount, and contract enforces backend HITL approval prior to execution.
