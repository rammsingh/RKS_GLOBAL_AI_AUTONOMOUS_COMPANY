export const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";

export async function apiFetch<T = any>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });
  if (!res.ok) {
    let msg = `HTTP ${res.status}`;
    try {
      const err = await res.json();
      msg = err.detail || msg;
    } catch {
      // ignore json parse failure
    }
    throw new Error(msg);
  }
  return res.json() as Promise<T>;
}

export const COMMAND_CENTER_MODULES = [
  { id: "executive", label: "1. Executive Dashboard" },
  { id: "workforce", label: "2. AI Workforce" },
  { id: "departments", label: "3. Departments" },
  { id: "agents", label: "4. Agent Registry" },
  { id: "tasks", label: "5. Task Management" },
  { id: "workflows", label: "6. Workflow Automation" },
  { id: "approvals", label: "7. Approval Inbox" },
  { id: "sales", label: "8. Sales CRM" },
  { id: "marketing", label: "9. Marketing" },
  { id: "dev", label: "10. Software Development" },
  { id: "databi", label: "11. Data Engineering & BI" },
  { id: "support", label: "12. Customer Support" },
  { id: "finance", label: "13. Finance" },
  { id: "hr", label: "14. HR" },
  { id: "research", label: "15. Research" },
  { id: "knowledge", label: "16. Knowledge Management" },
  { id: "quotations", label: "17. Quotations" },
  { id: "proposals", label: "18. Proposals" },
  { id: "models", label: "19. AI Model Management" },
  { id: "cost", label: "20. Cost Management" },
  { id: "audit", label: "21. Security & Audit" },
  { id: "integrations", label: "22. Integrations" },
  { id: "health", label: "23. System Health" },
  { id: "settings", label: "24. Settings" },
  { id: "adm", label: "25. Admin, HR & Corporate (ADM)" },
] as const;

export type ModuleId = (typeof COMMAND_CENTER_MODULES)[number]["id"];

export interface DivisionConfig {
  id: string;
  label: string;
  workflowSummary: string;
  modules: readonly ModuleId[];
}

export const COMMAND_CENTER_DIVISIONS: readonly DivisionConfig[] = [
  {
    id: "command",
    label: "1. Command & Executive",
    workflowSummary: "AI CEO Dispatch → Task Queue → Workflows (WF01–WF15) → Human Approvals",
    modules: ["executive", "approvals", "tasks", "workflows"],
  },
  {
    id: "revenue",
    label: "2. Revenue & Growth",
    workflowSummary: "Lead Discovery → Sales CRM → Proposals → Quotations & PDF → Marketing",
    modules: ["sales", "proposals", "quotations", "marketing"],
  },
  {
    id: "delivery",
    label: "3. Delivery & Support",
    workflowSummary: "Software Engineering → Data & BI Delivery → Customer Support",
    modules: ["dev", "databi", "support"],
  },
  {
    id: "workforce_org",
    label: "4. AI Workforce & Org",
    workflowSummary: "10 Business Departments → 100 Specialized Agents → Agent Registry",
    modules: ["departments", "workforce", "agents"],
  },
  {
    id: "backoffice",
    label: "5. Finance, HR & Admin",
    workflowSummary: "Invoicing & GST → Recruitment → Admin, HR & Corporate Affairs (ADM)",
    modules: ["finance", "hr", "adm"],
  },
  {
    id: "intelligence",
    label: "6. Research & Knowledge",
    workflowSummary: "Market/Tech R&D & OPC Governance → Semantic Knowledge Base",
    modules: ["research", "knowledge"],
  },
  {
    id: "governance",
    label: "7. Platform & Governance",
    workflowSummary: "INR Budget (₹50k) → Model Router → Integrations → Audit → Health → Settings",
    modules: ["cost", "models", "integrations", "audit", "health", "settings"],
  },
] as const;
