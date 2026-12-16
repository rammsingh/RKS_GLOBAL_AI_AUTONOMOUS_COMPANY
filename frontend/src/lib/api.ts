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
  { id: "sales", label: "8. Sales & Lead CRM" },
  { id: "marketing", label: "9. Marketing" },
  { id: "dev", label: "10. Software Development" },
  { id: "databi", label: "11. Data Engineering & BI" },
  { id: "support", label: "12. Customer Support" },
  { id: "finance", label: "13. Invoices & GST Filing" },
  { id: "hr", label: "14. Recruitment, JDs & Offers" },
  { id: "research", label: "15. Research & OPC Legal" },
  { id: "knowledge", label: "16. Knowledge Management" },
  { id: "quotations", label: "17. Quotations" },
  { id: "proposals", label: "18. Proposals" },
  { id: "models", label: "19. AI Model Management" },
  { id: "cost", label: "20. Budget & Cost Control" },
  { id: "audit", label: "21. Security & Audit" },
  { id: "integrations", label: "22. Integrations" },
  { id: "health", label: "23. System Health" },
  { id: "settings", label: "24. Company Settings" },
  { id: "adm", label: "25. Corporate Admin & Comms" },
  { id: "training", label: "26. Interactive Training" },
  { id: "training_doc", label: "27. Training Manual (Document)" },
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
    id: "executive_cmd",
    label: "1. Executive Command",
    workflowSummary: "AI CEO Dispatch • Executive KPIs • Human-in-the-Loop Approvals",
    modules: ["executive", "approvals"],
  },
  {
    id: "crm_growth",
    label: "2. CRM & Growth",
    workflowSummary: "Lead Discovery → Sales CRM → Proposals → Quotations → Marketing",
    modules: ["sales", "proposals", "quotations", "marketing"],
  },
  {
    id: "erp_delivery",
    label: "3. ERP & Delivery",
    workflowSummary: "Software Development → Data & BI → Task Operations → Automated Workflows",
    modules: ["dev", "databi", "tasks", "workflows"],
  },
  {
    id: "support_service",
    label: "4. Support & Service",
    workflowSummary: "Omni-Channel Customer Support → Sanitized Knowledge Base (RAG)",
    modules: ["support", "knowledge"],
  },
  {
    id: "finance_gst",
    label: "5. Finance & GST",
    workflowSummary: "Client Invoicing → GST Return Calendar (GSTR-1/3B/9) → ₹50K Budget Control",
    modules: ["finance", "cost"],
  },
  {
    id: "hr_org",
    label: "6. HR & Organization",
    workflowSummary: "Recruitment, JDs & Offer Letters → 10 Departments → 100 Agents → Registry",
    modules: ["hr", "departments", "workforce", "agents"],
  },
  {
    id: "admin_rnd",
    label: "7. Corporate Admin & R&D",
    workflowSummary: "Company Profiles & Official WhatsApp Comms → R&D & OPC Corporate Legal",
    modules: ["adm", "research"],
  },
  {
    id: "platform_sec",
    label: "8. Platform & Security",
    workflowSummary: "AI Model Router → Integrations → Audit Trail → System Health → Settings",
    modules: ["models", "integrations", "audit", "health", "settings"],
  },
  {
    id: "training_guide",
    label: "9. Training & Onboarding",
    workflowSummary: "Interactive Tour → Workflows → 100 Agents → Official Training Manual",
    modules: ["training", "training_doc"],
  },
] as const;
