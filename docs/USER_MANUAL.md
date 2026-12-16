# User Manual — RKS AI Automation OS Command Center

## 1. First-Time Founder Setup (`H01`)
1. Open `http://127.0.0.1:3000` (Command Center).
2. Click **"First-time setup? Bootstrap Founder (H01)"**, enter Ramakant Singh's email and a strong password (≥10 characters), and submit. (This creates the single `H01` Founder account without fabricating any other employees.)
3. Add real team members via `POST /api/v1/auth/users` and map them to supervisory seats `H01`–`H10` (one employee may hold multiple seats).

## 2. Running the Sales-to-Quotation Revenue Workflow
1. Navigate to **8. Sales CRM** or **9. Quotation & Proposal**.
2. Enter the target prospect details and click **Run Sales-to-Quotation Pipeline**.
3. The agents (`SAL-002`..`SAL-011`) discover, sanitize/research, score, register the lead, and generate a versioned quotation + PDF + pending HITL Approval.
4. Open **7. Approval Inbox**, review the quotation value/risk/seat, and click **Approve** or **Reject**.
5. Return to **9. Quotation & Proposal** and click **Execute Approved Outreach** (blocked by backend with HTTP 403 until approved!) and **Download PDF**.

## 3. Budget & Emergency Controls
- Monitor live INR spend in **22. Cost & Usage** (`₹25k` Warning • `₹35k` Non-Essential Review • `₹42.5k` Founder Override • `₹50k` Absolute Hard Stop).
- Use **Pause Dept** in **3. Departments** or **Activate Global Emergency Stop** in **24. Settings & 10 Seats** to immediately halt AI task dispatches.
