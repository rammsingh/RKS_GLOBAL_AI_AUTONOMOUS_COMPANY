# RKS Revenue Command Center Design

**Implementation:** `backend/models/enterprise.py` (`RevenueEngine`, `RevenueContract`, `DealModelAssumption`), `backend/api/enterprise.py` (`/api/v1/revenue/command-center`, `/revenue/engines/{code}`, `/revenue/assumptions/{engine_code}`), `frontend/src/components/EnterpriseModules.tsx` (`RevenueAndMissionControlPanel`).

## 1. Accounting & Reporting Separation Rules
- **Pipeline Value:** Open un-won leads / draft & sent quotations.
- **Contract Value (TCV):** Full multi-year contract face value (`RevenueContract.contract_value_inr`).
- **Booked Sales (FY1 Cap):** Multi-year contracts are prorated (`TCV * min(1.0, 12 / term_months)`) so a 24-month `₹6 Cr` contract never inflates Year-1 booked revenue past `₹3 Cr`.
- **Recognized Revenue:** Explicitly recorded only after contract approval/signing (`403` before HITL approval; `422` if exceeding FY1 cap).
- **Cash Collected & Outstanding AR:** Tracked independently against invoices & contract receipts.
- **Planning vs. Actuals:** `deal_model_assumptions` (`10×₹3Cr`, `40×₹30L`, `40×₹20L`) carry `label: "PLANNING_MODEL_NOT_BOOKINGS"` so planning targets are never misreported as real bookings.
