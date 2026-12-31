export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ??
  (typeof window !== "undefined" ? "" : "http://127.0.0.1:8000");

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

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
    throw new ApiError(msg, res.status);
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
  { id: "marketing", label: "9. Marketing & Demand Gen" },
  { id: "dev", label: "10. Software Engineering" },
  { id: "databi", label: "11. Data, Fabric & BI" },
  { id: "support", label: "12. Client Support & SLA" },
  { id: "finance", label: "13. Invoicing, AR & GST" },
  { id: "hr", label: "14. Talent, JDs & Offers" },
  { id: "research", label: "15. Market Research, R&D & OPC" },
  { id: "knowledge", label: "16. Enterprise Knowledge Base" },
  { id: "quotations", label: "17. Quotations & Commercials" },
  { id: "proposals", label: "18. Technical Proposals" },
  { id: "models", label: "19. AI Model Router" },
  { id: "cost", label: "20. Budget & FinOps Control" },
  { id: "audit", label: "21. Security, Risk & Audit" },
  { id: "integrations", label: "22. Enterprise Integrations" },
  { id: "health", label: "23. SRE & System Health" },
  { id: "settings", label: "24. Organization & Settings" },
  { id: "adm", label: "25. Corporate Admin & Comms" },
  { id: "training", label: "26. Interactive Training" },
  { id: "training_doc", label: "27. Official Training Manual" },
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
    label: "2. Marketing, Pre-Sales & CRM",
    workflowSummary: "Marketing & Demand Gen → Lead Discovery & CRM → Pre-Sales Proposals → Commercial Quotations",
    modules: ["marketing", "sales", "proposals", "quotations"],
  },
  {
    id: "erp_delivery",
    label: "3. Delivery & Engineering",
    workflowSummary: "Software Practice → Data, Fabric & BI → Task Operations → n8n/LangGraph Workflows",
    modules: ["dev", "databi", "tasks", "workflows"],
  },
  {
    id: "support_service",
    label: "4. Client Support & Service",
    workflowSummary: "Post-Go-Live Service Desk (SLA) → Reusable Playbooks & Knowledge Base (RAG)",
    modules: ["support", "knowledge"],
  },
  {
    id: "finance_gst",
    label: "5. Finance, Billing & GST",
    workflowSummary: "Milestone Invoicing → AR Payment Follow-up (WF12) → GST Filing Calendar → ₹50K FinOps Cap",
    modules: ["finance", "cost"],
  },
  {
    id: "hr_org",
    label: "6. HR & Workforce Ops (RMG)",
    workflowSummary: "Talent Acquisition, JDs & Offer Letters → 10 Practice Units → 100 AI Agents → Registry",
    modules: ["hr", "departments", "workforce", "agents"],
  },
  {
    id: "admin_rnd",
    label: "7. Strategy, R&D & Corp Admin",
    workflowSummary: "Market & Competitor R&D (+ OPC Legal) → Company Profiles & Bilingual WhatsApp Comms",
    modules: ["research", "adm"],
  },
  {
    id: "platform_sec",
    label: "8. Enterprise IT & Security",
    workflowSummary: "Model Router → Integrations → Security & Audit Trail → SRE Health → Access & Settings",
    modules: ["models", "integrations", "audit", "health", "settings"],
  },
  {
    id: "training_guide",
    label: "9. Academy & Training",
    workflowSummary: "Interactive Tour → IT Lifecycle Workflows → 100 Agents → Official Training Manual",
    modules: ["training", "training_doc"],
  },
] as const;
