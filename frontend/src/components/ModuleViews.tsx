"use client";

import React, { useState } from "react";
import { API_BASE, apiFetch, ModuleId } from "@/lib/api";
import { GstCalendarSection, HiringJdSection, OfferLettersSection } from "@/components/AdminHrWorkspace";
import {
  DeliveryMilestonesAndCustomerSuccessPanel,
  EnterpriseSalesOffersAndContractsPanel,
  FourLayerMemoryAndSkillsPanel,
  RevenueAndMissionControlPanel,
} from "@/components/EnterpriseModules";
import {
  AgentChatAndReviewsPanel,
  AtomicTaskCheckoutPanel,
  CliHarnessWorktreePanel,
  EvalKernelAndToolGatewayPanel,
} from "@/components/PaperclipModules";
import { UserAccessManager } from "@/components/UserAccessManager";
import { MarketResearchStudio } from "@/components/MarketResearchStudio";

interface ModuleProps {
  active: ModuleId;
  token: string;
  currentUser?: any;
  execData: any;
  departments: any[];
  agents: any[];
  tasks: any[];
  workflows: any[];
  approvals: any[];
  leads: any[];
  proposals: any[];
  quotations: any[];
  projects: any[];
  campaigns: any[];
  customers: any[];
  catalog: { services: any[]; rate_cards: any[] };
  products: any[];
  opcItems: any[];
  tickets: any[];
  invoices: any[];
  hrData: { job_openings: any[]; candidates: any[] };
  integrations: any[];
  providers: any[];
  modelUsage: any[];
  kbResults: any[];
  budget: any;
  ledger: any[];
  auditLogs: any[];
  incidents: any[];
  org: any;
  mediaStatus: any;
  sysHealth: any;
  selectedAgent: any;
  onSelectAgent: (code: string) => void;
  onAction: (action: string, payload?: any) => Promise<void>;
  deptFilter: string;
  setDeptFilter: (v: string) => void;
  execFilter: string;
  setExecFilter: (v: string) => void;
  ceoObjective: string;
  setCeoObjective: (v: string) => void;
  s2qForm: any;
  setS2qForm: (v: any) => void;
  gstReminders: any[];
  jobDescriptions: any[];
  offerLetters: any[];
  entData: any;
  paperclipData?: any;
  onRefresh: () => Promise<void>;
  setStatusMsg: (m: string) => void;
  setErrorMsg: (m: string) => void;
}

export function KpiCard({ label, value, sub }: { label: string; value: string | number; sub?: string }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
      <p className="text-xs uppercase tracking-wider text-slate-400">{label}</p>
      <p className="mt-1 text-2xl font-semibold text-white">{value}</p>
      {sub && <p className="mt-1 text-xs text-slate-400">{sub}</p>}
    </div>
  );
}

export function ModuleContent(p: ModuleProps) {
  const { active } = p;
  const [kbQuery, setKbQuery] = useState("");
  const [kbTitle, setKbTitle] = useState("");
  const [kbContent, setKbContent] = useState("");
  const [tixForm, setTixForm] = useState({ requester_name: "", requester_contact: "", channel: "email", subject: "", description: "" });
  const [invSubtotal, setInvSubtotal] = useState("100000");
  const [campForm, setCampForm] = useState({ campaign_name: "", channel: "linkedin", topic: "", skill_code: "SKL-MKT-AI-SEO" });
  const [skillPlaybook, setSkillPlaybook] = useState<{ code: string; name?: string; playbook: string; requires_approval?: boolean; risk_tier?: string } | null>(null);
  const [loadingPlaybook, setLoadingPlaybook] = useState(false);
  const [seoAuditUrl, setSeoAuditUrl] = useState("https://rksglobal.co.in");
  const [seoAuditResult, setSeoAuditResult] = useState<any>(null);
  const [runningSeoAudit, setRunningSeoAudit] = useState(false);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const [uploadTitle, setUploadTitle] = useState("");
  const [uploadingDoc, setUploadingDoc] = useState(false);
  const [storyboardResult, setStoryboardResult] = useState<any>(null);
  const [mcpForm, setMcpForm] = useState({ code: "", name: "", transport: "http", endpoint: "", purpose: "" });
  const [kernelArg, setKernelArg] = useState("");
  const [projForm, setProjForm] = useState({ name: "", department_code: "DEV", scope_summary: "" });
  const [hrForm, setHrForm] = useState({ job_title: "Senior Fabric Engineer", department_code: "DAT", candidate_name: "", candidate_email: "", resume_text: "" });
  const [finTab, setFinTab] = useState<"invoices" | "gst">("invoices");
  const [hrTab, setHrTab] = useState<"screening" | "jds" | "offers" | "staffing" | "access">("staffing");
  const [onboardForm, setOnboardForm] = useState({ role_key: "FRESH-SAL-0Y", candidate_name: "New Onboarding Cohort", headcount: 1 });
  const [generatedTrainingPack, setGeneratedTrainingPack] = useState<any>(null);

  if (active === "executive") {
    const w = p.execData?.workforce || {};
    const o = p.execData?.operations || {};
    const r = p.execData?.revenue || {};
    const b = p.execData?.budget || {};
    return (
      <div className="space-y-6">
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          <KpiCard label="Registered AI Agents" value={w.total_registered_agents ?? 0} sub={`Active: ${w.active_agents ?? 0} • Idle: ${w.idle_agents ?? 0}`} />
          <KpiCard label="Human Employees / Seats" value={`${w.actual_employee_count ?? 0} / ${w.total_supervisory_seats ?? 10}`} sub={`Occupied Seats: ${w.occupied_seat_count ?? 0}`} />
          <KpiCard label="Pending Approvals" value={o.pending_approvals ?? 0} sub={`Open Tasks: ${o.open_tasks ?? 0} • Failed: ${o.failed_executions ?? 0}`} />
          <KpiCard label="Monthly AI Spend" value={`₹${Number(b.monthly_ai_spending_inr ?? 0).toLocaleString()}`} sub={`Remaining: ₹${Number(b.budget_remaining_inr ?? 50000).toLocaleString()} (${b.tier ?? "normal"})`} />
          <KpiCard label="Leads Generated" value={r.leads_generated ?? 0} sub="Live CRM DB count" />
          <KpiCard label="Proposals / Quotations" value={`${r.proposals_generated ?? 0} / ${r.quotations_generated ?? 0}`} sub={`Pipeline: ₹${Number(r.revenue_pipeline_inr ?? 0).toLocaleString()}`} />
          <KpiCard label="Customer Tickets" value={o.customer_tickets ?? 0} sub="Live Support DB count" />
          <KpiCard label="System Health" value={(p.execData?.system_health || "healthy").toUpperCase()} sub={`Infra Spend: ₹${Number(b.infrastructure_spending_inr ?? 0).toLocaleString()}`} />
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-5">
          <h3 className="text-sm font-semibold text-white">AI CEO (MGT-001) Objective Dispatcher</h3>
          <div className="mt-3 flex flex-col gap-3 sm:flex-row">
            <input
              value={p.ceoObjective}
              onChange={(e) => p.setCeoObjective(e.target.value)}
              placeholder="Enter business objective (e.g., Find UK Fabric prospects and prepare quotation)..."
              className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
            />
            <button onClick={() => p.onAction("run_ceo")} className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500">
              Dispatch to AI CEO
            </button>
          </div>
        </div>

        {p.entData?.kernel && (
          <div className="rounded-xl border border-indigo-900/50 bg-slate-900/70 p-4 text-xs space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-semibold text-white">
                Declarative Agentic OS Kernel ({p.entData.kernel.kernel_version})
              </span>
              <span className="text-[11px] text-emerald-300">
                Free/₹0 First: Deterministic → Ollama → Groq → OpenRouter :free
              </span>
            </div>
            <div className="flex flex-wrap gap-2">
              <input
                value={kernelArg}
                onChange={(e) => setKernelArg(e.target.value)}
                placeholder="Optional topic / target URL / prospect argument..."
                className="flex-1 min-w-[220px] rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5"
              />
            </div>
            <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-4">
              {(p.entData.kernel.slash_commands || []).map((sc: any) => (
                <button
                  key={sc.command}
                  type="button"
                  onClick={async () => {
                    p.setErrorMsg("");
                    try {
                      const res = await apiFetch(
                        "/api/v1/enterprise/kernel/execute",
                        { method: "POST", body: JSON.stringify({ command: sc.command, argument: kernelArg }) },
                        p.token
                      );
                      p.setStatusMsg(`Executed Kernel ${res.command} (${res.mode}) cleanly`);
                      await p.onRefresh();
                    } catch (err: any) {
                      p.setErrorMsg(err.message || "Kernel execution failed");
                    }
                  }}
                  className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5 text-left hover:border-indigo-500 transition"
                >
                  <div className="font-mono font-semibold text-indigo-300">{sc.command}</div>
                  <div className="text-white font-medium">{sc.label}</div>
                  <div className="text-[11px] text-slate-400 mt-0.5">{sc.lead_agent} • {sc.skill_code}</div>
                </button>
              ))}
            </div>
          </div>
        )}

        <RevenueAndMissionControlPanel
          token={p.token}
          revenueCenter={p.entData?.revenue}
          missions={p.entData?.missions || []}
          roadmap={p.entData?.roadmap || []}
          peerTrainingStatus={p.entData?.peerTrainingStatus}
          onRefresh={p.onRefresh}
          setStatusMsg={p.setStatusMsg}
          setErrorMsg={p.setErrorMsg}
        />

        <AgentChatAndReviewsPanel
          token={p.token}
          mode="chat"
          threads={p.paperclipData?.chats || []}
          onRefresh={p.onRefresh}
          setStatusMsg={p.setStatusMsg}
          setErrorMsg={p.setErrorMsg}
        />
      </div>
    );
  }

  if (active === "departments") {
    return (
      <div className="grid gap-4 md:grid-cols-2">
        {p.departments.map((d) => (
          <div key={d.code} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex items-center justify-between">
              <div>
                <span className="text-xs font-mono text-indigo-400">{d.code} • Seat {d.supervisor_seat_code}</span>
                <h3 className="text-base font-semibold text-white">{d.name}</h3>
              </div>
              <button
                onClick={() => p.onAction("toggle_dept_pause", { code: d.code, paused: !d.is_paused })}
                className={`rounded-md px-3 py-1 text-xs font-medium ${d.is_paused ? "bg-emerald-600 text-white" : "bg-rose-700 text-white"}`}
              >
                {d.is_paused ? "Resume Dept" : "Pause Dept"}
              </button>
            </div>
            <p className="mt-2 text-xs text-slate-400">{d.description}</p>
            <div className="mt-3 flex gap-4 text-xs text-slate-300">
              <span>Agents: {d.agent_count}</span>
              <span>Director: {d.director_agent_code}</span>
              <span>AI Cap: ₹{d.monthly_budget_inr}/mo</span>
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (active === "workforce") {
    const filtered = p.agents.filter(
      (a) =>
        (!p.deptFilter || a.department_code === p.deptFilter) &&
        (!p.execFilter || a.execution_type === p.execFilter)
    );
    return (
      <div className="space-y-4">
        <div className="flex flex-wrap items-center gap-3">
          <select value={p.deptFilter} onChange={(e) => p.setDeptFilter(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm">
            <option value="">All 10 Departments</option>
            {p.departments.map((d) => (
              <option key={d.code} value={d.code}>{d.code} — {d.name}</option>
            ))}
          </select>
          <select value={p.execFilter} onChange={(e) => p.setExecFilter(e.target.value)} className="rounded-lg border border-slate-700 bg-slate-900 px-3 py-2 text-sm">
            <option value="">All Execution Types (100)</option>
            <option value="always_on">always_on (10)</option>
            <option value="scheduled">scheduled (25)</option>
            <option value="on_demand">on_demand (50)</option>
            <option value="event_triggered">event_triggered (15)</option>
          </select>
          <span className="text-xs text-slate-400">Showing {filtered.length} of {p.agents.length} registered agents</span>
        </div>

        <div className="overflow-x-auto rounded-xl border border-slate-800">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-900 text-slate-400">
              <tr>
                <th className="p-3">ID</th><th className="p-3">Name</th><th className="p-3">Dept / Seat</th><th className="p-3">Execution</th><th className="p-3">Perm</th><th className="p-3">Model</th><th className="p-3">Cap</th><th className="p-3">Status</th><th className="p-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {filtered.map((a) => (
                <tr key={a.agent_code} className="hover:bg-slate-900/50">
                  <td className="p-3 font-mono text-indigo-400">{a.agent_code}</td>
                  <td className="p-3 font-medium text-white">{a.name}</td>
                  <td className="p-3">{a.department_code} / {a.supervisor_seat_code}</td>
                  <td className="p-3">{a.execution_type}</td>
                  <td className="p-3">{a.permission_level}</td>
                  <td className="p-3">{a.model_preference}</td>
                  <td className="p-3">₹{a.monthly_budget_inr}</td>
                  <td className="p-3">{a.is_paused ? "paused" : a.status}</td>
                  <td className="p-3 space-x-2">
                    <button onClick={() => p.onSelectAgent(a.agent_code)} className="text-indigo-400 hover:underline">Profile</button>
                    <button onClick={() => p.onAction("toggle_agent_pause", { code: a.agent_code, paused: !a.is_paused })} className="text-amber-400 hover:underline">
                      {a.is_paused ? "Resume" : "Pause"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {p.selectedAgent && (
          <div className="rounded-xl border border-indigo-700/50 bg-slate-900 p-5">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-semibold text-white">{p.selectedAgent.agent_code} — {p.selectedAgent.name}</h3>
              <button onClick={() => p.onSelectAgent("")} className="text-xs text-slate-400 hover:text-white">Close</button>
            </div>
            <p className="mt-2 text-xs text-slate-300">{p.selectedAgent.version?.job_description}</p>
            <p className="mt-2 text-xs text-slate-400">Allowed Tools: {(p.selectedAgent.tools || []).map((t: any) => t.tool_name).join(", ")}</p>
          </div>
        )}
      </div>
    );
  }

  if (active === "agents") {
    return (
      <div className="space-y-4">
        <FourLayerMemoryAndSkillsPanel
          token={p.token}
          mode="workforce_perf"
          memoryEntries={p.entData?.memory || []}
          skills={p.entData?.skills || []}
          performance={p.entData?.performance || []}
          onRefresh={p.onRefresh}
          setStatusMsg={p.setStatusMsg}
          setErrorMsg={p.setErrorMsg}
        />

        <EvalKernelAndToolGatewayPanel
          token={p.token}
          evalSuites={p.paperclipData?.evalSuites || []}
          evalRuns={p.paperclipData?.evalRuns || []}
          gatewayRules={p.paperclipData?.gatewayRules || []}
          onRefresh={p.onRefresh}
          setStatusMsg={p.setStatusMsg}
          setErrorMsg={p.setErrorMsg}
        />
      </div>
    );
  }

  if (active === "approvals") {
    return (
      <div className="space-y-3">
        {p.approvals.length === 0 && <p className="text-sm text-slate-400">No approval requests recorded yet.</p>}
        {p.approvals.map((a) => (
          <div key={a.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="text-xs font-mono text-amber-400">{a.requesting_agent} • {a.action_category} • Risk: {a.risk_level} • Seat: {a.assigned_seat_code}</span>
                <h4 className="text-sm font-semibold text-white">{a.requested_action}</h4>
                <p className="mt-1 text-xs text-slate-400">{a.business_reason}</p>
                {a.supporting_data?.claim_verification && (
                  <div className="mt-2 rounded border border-slate-800 bg-slate-950/70 px-2.5 py-1.5 text-[11px]">
                    <span className={`font-semibold uppercase ${a.supporting_data.claim_verification.status === "clean" ? "text-emerald-400" : "text-amber-300"}`}>
                      Claim Ledger: {a.supporting_data.claim_verification.status}
                    </span>
                    <span className="ml-2 text-slate-400">
                      • Grounded: {a.supporting_data.claim_verification.verified_count ?? 0} • Flagged: {a.supporting_data.claim_verification.flagged_count ?? 0}
                    </span>
                    {(a.supporting_data.claim_verification.flagged_claims || []).length > 0 && (
                      <div className="mt-1 text-rose-300">
                        {a.supporting_data.claim_verification.flagged_claims.join(" | ")}
                      </div>
                    )}
                  </div>
                )}
              </div>
              <div className="flex items-center gap-2">
                <span className="rounded bg-slate-800 px-2 py-1 text-xs uppercase">{a.status}</span>
                {a.status === "pending" && (
                  <>
                    <button onClick={() => p.onAction("decide_approval", { id: a.id, decision: "approved" })} className="rounded bg-emerald-600 px-3 py-1 text-xs font-medium text-white hover:bg-emerald-500">Approve</button>
                    <button onClick={() => p.onAction("decide_approval", { id: a.id, decision: "rejected" })} className="rounded bg-rose-700 px-3 py-1 text-xs font-medium text-white hover:bg-rose-600">Reject</button>
                  </>
                )}
              </div>
            </div>
          </div>
        ))}
      </div>
    );
  }

  if (active === "sales") {
    return (
      <div className="space-y-6">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-sm font-semibold text-white">Execute Sales-to-Quotation Pipeline (WF01–WF08 + HITL Gate)</h3>
            <span className="text-[11px] text-emerald-300">Region-Aware Profiles: India (INR/GST) • UAE (AED/USD/VAT) • US (USD/MSA-SOW)</span>
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-3">
            <input value={p.s2qForm.company_name} onChange={(e) => p.setS2qForm({ ...p.s2qForm, company_name: e.target.value })} placeholder="Company Name" className="rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <input value={p.s2qForm.industry || ""} onChange={(e) => p.setS2qForm({ ...p.s2qForm, industry: e.target.value })} placeholder="Industry (e.g. IT, BFSI, SaaS, Retail)" className="rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <select
              value={p.s2qForm.service_code || "SVC-MS-FABRIC"}
              onChange={(e) => p.setS2qForm({ ...p.s2qForm, service_code: e.target.value })}
              className="rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            >
              {(p.catalog.services || []).length > 0 ? (
                p.catalog.services.map((sv) => (
                  <option key={sv.code} value={sv.code}>
                    {sv.code}: {sv.name}
                  </option>
                ))
              ) : (
                <>
                  <option value="SVC-MS-FABRIC">SVC-MS-FABRIC: Microsoft Fabric Migration</option>
                  <option value="SVC-DATA-MIGRATION">SVC-DATA-MIGRATION: ADF, Databricks &amp; ERP/CRM Migration</option>
                  <option value="SVC-POWERBI-SSRS">SVC-POWERBI-SSRS: Power BI &amp; SSRS Migration</option>
                  <option value="SVC-ENTERPRISE-AI">SVC-ENTERPRISE-AI: Enterprise AI Chatbots &amp; RAG</option>
                  <option value="SVC-AI-AUTO">SVC-AI-AUTO: n8n Workflow &amp; AI Agents</option>
                  <option value="SVC-SAAS-PLATFORM">SVC-SAAS-PLATFORM: Custom Multi-Tenant SaaS</option>
                  <option value="SVC-AI-TRAINING">SVC-AI-TRAINING: GenAI &amp; Agentic AI Training + Sprint</option>
                </>
              )}
            </select>
            <input value={p.s2qForm.contact_name} onChange={(e) => p.setS2qForm({ ...p.s2qForm, contact_name: e.target.value })} placeholder="Decision Maker" className="rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <input value={p.s2qForm.contact_email} onChange={(e) => p.setS2qForm({ ...p.s2qForm, contact_email: e.target.value })} placeholder="Corporate Email" className="rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <select
              value={p.s2qForm.region_code || "IN"}
              onChange={(e) => {
                const rc = e.target.value;
                const map: Record<string, { country: string; currency: string }> = {
                  IN: { country: "India", currency: "INR" },
                  AE: { country: "UAE", currency: "AED" },
                  US: { country: "USA", currency: "USD" },
                };
                const cfg = map[rc] || map.IN;
                p.setS2qForm({ ...p.s2qForm, region_code: rc, country: cfg.country, currency: cfg.currency });
              }}
              className="rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            >
              <option value="IN">India (INR • 18% GST • 25/day HITL cap)</option>
              <option value="AE">UAE (AED/USD • 5% VAT / TRN • 15/day cap)</option>
              <option value="US">US (USD • MSA/SOW/W-8BEN-E • 20/day cap)</option>
            </select>
            <select
              value={p.s2qForm.currency || "INR"}
              onChange={(e) => p.setS2qForm({ ...p.s2qForm, currency: e.target.value })}
              className="rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            >
              <option value="INR">Currency: INR</option>
              <option value="AED">Currency: AED</option>
              <option value="USD">Currency: USD</option>
              <option value="GBP">Currency: GBP</option>
            </select>
            <input
              value={p.s2qForm.tax_id_ref || ""}
              onChange={(e) => p.setS2qForm({ ...p.s2qForm, tax_id_ref: e.target.value })}
              placeholder="GSTIN / UAE TRN / US MSA-SOW Ref"
              className="rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm"
            />
          </div>
          <button onClick={() => p.onAction("run_sales_to_quotation")} className="mt-3 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500">
            Run Sales-to-Quotation Pipeline
          </button>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <h4 className="text-sm font-semibold text-white">CRM Leads ({p.leads.length}) • Customers ({p.customers.length})</h4>
          <div className="mt-2 grid gap-2 md:grid-cols-2 text-xs">
            {p.leads.map((l) => (
              <div key={l.id} className="rounded border border-slate-800 p-2 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="font-medium text-white">{l.company_name} ({l.country})</div>
                  <div className="text-slate-400">ICP: {l.icp_score} • Status: {l.qualification_status} • Est: ₹{Number(l.estimated_value_inr).toLocaleString()}</div>
                </div>
                <button
                  onClick={() =>
                    p.onAction("onboard_client", {
                      company_name: l.company_name,
                      primary_contact: l.contact_name || "Client Sponsor",
                      billing_email: l.contact_email || "billing@client.com",
                      country: l.country || "India",
                      project_name: `${l.company_name} — AI & Data Delivery`,
                    })
                  }
                  className="rounded bg-emerald-700/80 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-emerald-600"
                >
                  Onboard Client (WF09)
                </button>
              </div>
            ))}
          </div>
        </div>

        <EnterpriseSalesOffersAndContractsPanel
          token={p.token}
          offers={p.entData?.offers || []}
          contracts={p.entData?.contracts || []}
          onRefresh={p.onRefresh}
          setStatusMsg={p.setStatusMsg}
          setErrorMsg={p.setErrorMsg}
        />
      </div>
    );
  }

  if (active === "quotations") {
    return (
      <div className="space-y-6">
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <h4 className="text-sm font-semibold text-white">Commercial Quotations &amp; PDF Exports ({p.quotations.length})</h4>
          <div className="mt-2 space-y-2 text-xs">
            {p.quotations.length === 0 && <p className="text-slate-400">No quotations created yet. Run the Sales-to-Quotation pipeline in Sales &amp; Lead CRM.</p>}
            {p.quotations.map((q) => (
              <div key={q.id} className="rounded border border-slate-800 p-3 space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-indigo-400">{q.quote_number} (v{q.current_version})</span>
                  <span className="uppercase text-amber-300">{q.status}</span>
                </div>
                <div className="text-white">{q.title} — ₹{Number(q.total_inr).toLocaleString()}</div>
                <div className="flex gap-3 pt-1">
                  <button
                    onClick={async () => {
                      const res = await fetch(`${API_BASE}/api/v1/quotations/${q.id}/pdf`, { headers: { Authorization: `Bearer ${p.token}` } });
                      const blob = await res.blob();
                      window.open(URL.createObjectURL(blob), "_blank");
                    }}
                    className="text-indigo-400 hover:underline"
                  >
                    Download PDF
                  </button>
                  {q.status === "pending_approval" && q.approval_id && (
                    <button onClick={() => p.onAction("execute_approved_quote", { quotation_id: q.id, approval_id: q.approval_id })} className="text-emerald-400 hover:underline">
                      Execute Approved Outreach
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-xs">
          <h4 className="text-sm font-semibold text-white mb-2">Service Rate Cards ({p.catalog.rate_cards.length})</h4>
          <div className="grid gap-2 sm:grid-cols-2">
            {p.catalog.rate_cards.map((rc) => (
              <div key={rc.code} className="rounded border border-slate-800 p-2">
                <div className="font-semibold text-white">{rc.role_title} ({rc.code})</div>
                <div className="text-slate-400">₹{rc.hourly_rate_inr}/hr • ${rc.hourly_rate_usd}/hr • Retainer ₹{Number(rc.monthly_retainer_inr).toLocaleString()}/mo</div>
              </div>
            ))}
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-xs">
          <h4 className="text-sm font-semibold text-white mb-2">Service Catalog Items ({p.catalog.services.length})</h4>
          <div className="grid gap-2 sm:grid-cols-2">
            {p.catalog.services.map((sv) => (
              <div key={sv.code} className="rounded border border-slate-800 p-2">
                <div className="font-semibold text-white">{sv.code} — {sv.name}</div>
                <div className="text-slate-400">{sv.vertical} • {sv.delivery_model} • Base ₹{Number(sv.base_price_inr).toLocaleString()}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (active === "proposals") {
    return (
      <div className="space-y-4">
        <h3 className="text-sm font-semibold text-white">Client Proposals ({p.proposals.length})</h3>
        {p.proposals.map((pr) => (
          <div key={pr.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs">
            <div className="flex justify-between font-semibold text-white"><span>{pr.title}</span><span className="uppercase text-amber-300">{pr.status}</span></div>
            <div className="mt-1 text-slate-400">Amount: ₹{Number(pr.amount_inr).toLocaleString()} ({pr.currency})</div>
          </div>
        ))}
        <AgentChatAndReviewsPanel
          token={p.token}
          mode="reviews"
          reviews={p.paperclipData?.reviews || []}
          proposals={p.proposals}
          onRefresh={p.onRefresh}
          setStatusMsg={p.setStatusMsg}
          setErrorMsg={p.setErrorMsg}
        />
      </div>
    );
  }

  if (active === "marketing") {
    const mktSkills = (p.entData?.skills || []).filter((s: any) => s.domain === "marketing");
    const loadPlaybook = async (code: string) => {
      if (!code || !p.token) return;
      setLoadingPlaybook(true);
      try {
        const res = await apiFetch(`/api/v1/enterprise/skills/${encodeURIComponent(code)}/playbook`, {}, p.token);
        setSkillPlaybook(res);
      } catch (err: any) {
        p.setErrorMsg(err.message || "Failed to load marketing skill playbook");
      } finally {
        setLoadingPlaybook(false);
      }
    };
    return (
      <div className="space-y-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <span className="font-semibold text-white">Marketing Skill Frameworks &amp; RKS AI Media Studio 2.0</span>
              <span className="ml-2 text-slate-400">• Media Studio: {p.mediaStatus?.reachable ? "Reachable" : "Offline / Standby"}</span>
            </div>
            <span className="rounded bg-indigo-950/80 border border-indigo-700/50 px-2 py-0.5 text-[11px] text-indigo-300">
              {mktSkills.length} Active Marketing Skills (Sandboxed + HITL Gated)
            </span>
          </div>

          {mktSkills.length > 0 && (
            <div className="flex flex-wrap gap-1.5">
              {mktSkills.map((sk: any) => {
                const selected = campForm.skill_code === sk.code;
                return (
                  <button
                    key={sk.code}
                    type="button"
                    onClick={() => {
                      setCampForm({ ...campForm, skill_code: sk.code });
                      loadPlaybook(sk.code);
                    }}
                    className={`rounded border px-2 py-1 text-[11px] transition ${
                      selected
                        ? "border-indigo-500 bg-indigo-600/30 text-white"
                        : "border-slate-700 bg-slate-950/70 text-slate-300 hover:border-slate-500"
                    }`}
                  >
                    {sk.code}
                  </button>
                );
              })}
            </div>
          )}

          <div className="grid gap-2 sm:grid-cols-4">
            <select
              value={campForm.skill_code}
              onChange={(e) => setCampForm({ ...campForm, skill_code: e.target.value })}
              className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
            >
              {mktSkills.length > 0 ? (
                mktSkills.map((sk: any) => (
                  <option key={sk.code} value={sk.code}>
                    {sk.code} — {sk.name}
                  </option>
                ))
              ) : (
                <option value="SKL-MARKETING">SKL-MARKETING</option>
              )}
            </select>
            <input value={campForm.campaign_name} onChange={(e) => setCampForm({ ...campForm, campaign_name: e.target.value })} placeholder="Campaign Name" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <input value={campForm.channel} onChange={(e) => setCampForm({ ...campForm, channel: e.target.value })} placeholder="Channel (linkedin/instagram/email/seo)" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <input value={campForm.topic} onChange={(e) => setCampForm({ ...campForm, topic: e.target.value })} placeholder="Topic / Offer (e.g., Microsoft Fabric AEO)" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => {
                if (!campForm.campaign_name.trim() || !campForm.topic.trim()) {
                  p.setErrorMsg("Please enter both Campaign Name and Topic before drafting.");
                  return;
                }
                p.onAction("create_campaign", campForm);
              }}
              className="rounded bg-indigo-600 px-3 py-1.5 text-white"
            >
              Draft Campaign with Selected Skill (HITL Publish Gate)
            </button>
            <button type="button" onClick={() => loadPlaybook(campForm.skill_code)} className="rounded border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-200 hover:border-slate-500">
              {loadingPlaybook ? "Loading Playbook..." : "Inspect Skill Playbook"}
            </button>
            <button
              type="button"
              onClick={async () => {
                const topicText = campForm.topic.trim() || campForm.campaign_name.trim() || "Enterprise AI & Microsoft Fabric";
                p.setErrorMsg("");
                try {
                  const qs = new URLSearchParams({
                    topic: topicText,
                    channel: campForm.channel || "instagram_reels",
                    duration_seconds: "30",
                    offer_code: "OFFER-05",
                  }).toString();
                  const res = await apiFetch(`/api/v1/workflows/media-storyboard?${qs}`, { method: "POST" }, p.token);
                  setStoryboardResult(res.storyboard);
                  p.setStatusMsg(`Multi-Shot Media Studio Storyboard queued for HITL Approval (${res.approval_id})`);
                  await p.onRefresh();
                } catch (err: any) {
                  p.setErrorMsg(err.message || "Storyboard generation failed");
                }
              }}
              className="rounded border border-emerald-700/70 bg-emerald-950/60 px-3 py-1.5 text-emerald-200 hover:border-emerald-500"
            >
              Generate Multi-Shot Video Storyboard (Media Studio 2.0)
            </button>
          </div>

          {storyboardResult && (
            <div className="rounded-lg border border-emerald-900/60 bg-slate-950/80 p-3 space-y-1.5">
              <div className="font-semibold text-emerald-300">
                Shot-by-Shot Storyboard ({storyboardResult.duration_seconds}s) → {storyboardResult.target_renderer}
              </div>
              <div className="grid gap-2 sm:grid-cols-2">
                {(storyboardResult.scenes || []).map((sc: any) => (
                  <div key={sc.scene} className="rounded border border-slate-800 p-2">
                    <div className="font-mono text-indigo-300">Scene {sc.scene} ({sc.time_window}) — {sc.beat}</div>
                    <div className="text-slate-300">{sc.visual_prompt}</div>
                    <div className="text-slate-400 italic mt-0.5">&ldquo;{sc.voiceover}&rdquo;</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {skillPlaybook && (
            <div className="rounded-lg border border-indigo-900/60 bg-slate-950/80 p-3 space-y-1">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono font-semibold text-indigo-300">{skillPlaybook.code} — {skillPlaybook.name}</span>
                <span className="text-[11px] text-slate-400">Risk: {skillPlaybook.risk_tier} • HITL Approval: {skillPlaybook.requires_approval ? "Required" : "Optional"}</span>
              </div>
              <p className="text-slate-300 whitespace-pre-wrap">{skillPlaybook.playbook}</p>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-semibold text-white">₹0 Deterministic SEO &amp; AI-Search (AEO) Site Auditor</span>
            <span className="text-[11px] text-emerald-300">SSRF-Guarded • ₹0.00 AI Cost</span>
          </div>
          <div className="flex flex-wrap gap-2">
            <input
              value={seoAuditUrl}
              onChange={(e) => setSeoAuditUrl(e.target.value)}
              placeholder="Public URL or sitemap.xml (e.g., https://rksglobal.co.in)"
              className="flex-1 min-w-[220px] rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5"
            />
            <button
              type="button"
              onClick={async () => {
                if (!seoAuditUrl.trim()) return;
                setRunningSeoAudit(true);
                p.setErrorMsg("");
                try {
                  const res = await apiFetch(
                    "/api/v1/enterprise/seo/audit",
                    { method: "POST", body: JSON.stringify({ url: seoAuditUrl.trim(), save_to_memory: true }) },
                    p.token
                  );
                  setSeoAuditResult(res);
                  p.setStatusMsg(`SEO Audit finished at ₹0 AI cost (Score: ${res.average_seo_score}/100)`);
                  await p.onRefresh();
                } catch (err: any) {
                  p.setErrorMsg(err.message || "SEO Audit failed");
                } finally {
                  setRunningSeoAudit(false);
                }
              }}
              className="rounded bg-indigo-600 px-3 py-1.5 text-white"
            >
              {runningSeoAudit ? "Auditing..." : "Run ₹0 SEO Audit"}
            </button>
          </div>
          {seoAuditResult?.primary_report && (
            <div className="rounded border border-slate-800 bg-slate-950/80 p-3 space-y-1.5">
              <div className="flex flex-wrap justify-between gap-2 font-semibold text-white">
                <span>{seoAuditResult.primary_report.url}</span>
                <span className="text-indigo-300">SEO/AEO Score: {seoAuditResult.primary_report.seo_score}/100 • JSON-LD: {seoAuditResult.primary_report.checks?.jsonld_schema_count ?? 0}</span>
              </div>
              <div className="text-slate-400">
                Title ({seoAuditResult.primary_report.checks?.title_length}ch) • Meta Desc ({seoAuditResult.primary_report.checks?.meta_description_length}ch) • H1: {seoAuditResult.primary_report.checks?.h1_count} • Canonical: {seoAuditResult.primary_report.checks?.has_canonical ? "Yes" : "No"}
              </div>
              {(seoAuditResult.primary_report.issues || []).length > 0 && (
                <div className="space-y-0.5 pt-1">
                  {seoAuditResult.primary_report.issues.map((iss: any, idx: number) => (
                    <div key={idx} className="text-amber-300">[{iss.severity.toUpperCase()}] {iss.code}: {iss.detail}</div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
        <div className="space-y-2 text-xs">
          {p.campaigns.map((c) => (
            <div key={c.id} className="rounded border border-slate-800 bg-slate-900/60 p-3">
              <div className="font-semibold text-white">{c.name} ({c.channel}) — {c.status}</div>
              <div className="mt-1 text-slate-400">{c.content_draft}</div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (active === "dev" || active === "databi") {
    const deptCode = active === "dev" ? "DEV" : "DAT";
    return (
      <div className="space-y-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs space-y-2">
          <div className="font-semibold text-white">Create {deptCode} Project</div>
          <div className="grid gap-2 sm:grid-cols-2">
            <input value={projForm.name} onChange={(e) => setProjForm({ ...projForm, name: e.target.value, department_code: deptCode })} placeholder="Project Name" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <input value={projForm.scope_summary} onChange={(e) => setProjForm({ ...projForm, scope_summary: e.target.value, department_code: deptCode })} placeholder="Scope Summary" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
          </div>
          <button onClick={() => p.onAction("create_project", { ...projForm, department_code: deptCode })} className="rounded bg-indigo-600 px-3 py-1.5 text-white">Create Project</button>
        </div>
        <div className="space-y-2 text-xs">
          {p.projects.filter((pr) => pr.department_code === deptCode).map((pr) => (
            <div key={pr.id} className="rounded border border-slate-800 bg-slate-900/60 p-3">
              <div className="font-semibold text-white">{pr.name} — {pr.status} ({pr.progress_pct}%)</div>
              <div className="text-slate-400">{pr.scope_summary}</div>
            </div>
          ))}
        </div>
        {deptCode === "DAT" && (
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-xs">
            <div className="font-semibold text-white mb-2">Data & BI Service Catalog</div>
            {p.catalog.services.filter((s) => s.vertical.includes("Data") || s.vertical.includes("Fabric") || s.vertical.includes("BI")).map((s) => (
              <div key={s.code} className="border-b border-slate-800 py-1.5 text-slate-300">{s.code} — {s.name} (Base: ₹{Number(s.base_price_inr).toLocaleString()})</div>
            ))}
          </div>
        )}
        <DeliveryMilestonesAndCustomerSuccessPanel
          token={p.token}
          mode="delivery"
          projects={p.projects}
          customers={p.customers}
          customerHealth={p.entData?.customerSuccess || []}
          onRefresh={p.onRefresh}
          setStatusMsg={p.setStatusMsg}
          setErrorMsg={p.setErrorMsg}
        />

        {deptCode === "DEV" && (
          <CliHarnessWorktreePanel
            token={p.token}
            cliJobs={p.paperclipData?.cliJobs || []}
            onRefresh={p.onRefresh}
            setStatusMsg={p.setStatusMsg}
            setErrorMsg={p.setErrorMsg}
          />
        )}
      </div>
    );
  }

  if (active === "support") {
    return (
      <div className="space-y-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs space-y-2">
          <div className="font-semibold text-white">Submit Customer Support Ticket (WF13 + HITL Reply Gate)</div>
          <div className="grid gap-2 sm:grid-cols-2">
            <input value={tixForm.requester_name} onChange={(e) => setTixForm({ ...tixForm, requester_name: e.target.value })} placeholder="Customer Name" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <input value={tixForm.requester_contact} onChange={(e) => setTixForm({ ...tixForm, requester_contact: e.target.value })} placeholder="Email or WhatsApp" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <input value={tixForm.subject} onChange={(e) => setTixForm({ ...tixForm, subject: e.target.value })} placeholder="Subject" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <input value={tixForm.description} onChange={(e) => setTixForm({ ...tixForm, description: e.target.value })} placeholder="Issue Description" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
          </div>
          <button onClick={() => p.onAction("create_ticket", tixForm)} className="rounded bg-indigo-600 px-3 py-1.5 text-white">Classify & Draft Resolution</button>
        </div>
        <div className="space-y-2 text-xs">
          {p.tickets.map((t) => (
            <div key={t.id} className="rounded border border-slate-800 bg-slate-900/60 p-3">
              <div className="font-semibold text-white">{t.subject} ({t.channel} • {t.priority})</div>
              <div className="text-slate-400">Requester: {t.requester_name} • Status: {t.status} • Agent: {t.assigned_agent_code}</div>
            </div>
          ))}
        </div>
        <DeliveryMilestonesAndCustomerSuccessPanel
          token={p.token}
          mode="support"
          projects={p.projects}
          customers={p.customers}
          customerHealth={p.entData?.customerSuccess || []}
          onRefresh={p.onRefresh}
          setStatusMsg={p.setStatusMsg}
          setErrorMsg={p.setErrorMsg}
        />
      </div>
    );
  }

  if (active === "finance") {
    return (
      <div className="space-y-4">
        <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
          {[
            ["invoices", "1. Invoices & Billing"],
            ["gst", "2. GST Return Filing Calendar (GSTR-1 / 3B / 9)"],
          ].map(([id, label]) => (
            <button
              key={id}
              onClick={() => setFinTab(id as "invoices" | "gst")}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${finTab === id ? "bg-indigo-600 text-white" : "bg-slate-900 text-slate-300 hover:bg-slate-800"}`}
            >
              {label}
            </button>
          ))}
        </div>
        {finTab === "invoices" ? (
          <>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs flex flex-wrap items-center gap-3">
              <span className="font-semibold text-white">Prepare GST Invoice (FIN-002 + H08/H01 Verification):</span>
              <input value={invSubtotal} onChange={(e) => setInvSubtotal(e.target.value)} placeholder="Subtotal INR" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
              <button onClick={() => p.onAction("create_invoice", { subtotal_inr: Number(invSubtotal) })} className="rounded bg-indigo-600 px-3 py-1.5 text-white">Generate GST Invoice Draft</button>
            </div>
            <div className="space-y-2 text-xs">
              {p.invoices.map((i) => (
                <div key={i.id} className="rounded border border-slate-800 bg-slate-900/60 p-3 flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-white">{i.invoice_number} — ₹{Number(i.total_inr).toLocaleString()} (GST ₹{Number(i.gst_amount_inr).toLocaleString()})</span>
                  <div className="flex items-center gap-3">
                    <span className="uppercase text-amber-300">{i.status}</span>
                    <button
                      onClick={() => p.onAction("invoice_followup", i.id)}
                      className="rounded bg-slate-800 px-2.5 py-1 text-[11px] font-medium text-indigo-300 hover:bg-slate-700"
                    >
                      Payment Follow-up (WF12)
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </>
        ) : (
          <GstCalendarSection
            token={p.token}
            gstReminders={p.gstReminders}
            onRefresh={p.onRefresh}
            setStatusMsg={p.setStatusMsg}
            setErrorMsg={p.setErrorMsg}
          />
        )}
      </div>
    );
  }

  if (active === "hr") {
    return (
      <div className="space-y-4">
        <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
          {[
            ["staffing", "1. AI Staffing & 10-15d Training"],
            ["screening", "2. Candidate Screening"],
            ["jds", "3. Job Descriptions (All Depts)"],
            ["offers", "4. Offer Letters (H01/H10)"],
            ["access", "5. Logins, Roles & Promotions"],
          ].map(([id, label]) => (
            <button
              key={id}
              onClick={() => setHrTab(id as "screening" | "jds" | "offers" | "staffing" | "access")}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${hrTab === id ? "bg-indigo-600 text-white" : "bg-slate-900 text-slate-300 hover:bg-slate-800"}`}
            >
              {label}
            </button>
          ))}
        </div>
        {hrTab === "staffing" && (() => {
          const wp = p.entData?.workforcePlan;
          const byExp = wp?.headcount_needed_summary?.by_experience || {};
          const recs: any[] = wp?.recommendations || [];
          const docs: any[] = wp?.generated_training_docs || [];
          const alerts: any[] = wp?.founder_hiring_alerts || [];
          return (
            <div className="space-y-4 text-xs">
              <div className="rounded-xl border border-emerald-800/60 bg-slate-900/70 p-4 space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h4 className="text-sm font-semibold text-white">
                      Automated AI Staffing Demand &amp; 10–15 Day Onboarding Engine
                    </h4>
                    <p className="text-slate-400">
                      Detects needed headcount (Freshers / 2-Year / 5-10y Leads), where to utilize each hire, required skills &amp; auto-generates 15-Day Role Training Docs.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={async () => {
                      p.setErrorMsg("");
                      try {
                        const res = await apiFetch("/api/v1/enterprise/workforce-plan/auto-cycle", { method: "POST" }, p.token);
                        if (res.dispatched_pack) {
                          setGeneratedTrainingPack(res.dispatched_pack);
                          p.setStatusMsg(`Auto-cycle notified H01 for ${res.dispatched_pack.headcount}x ${res.dispatched_pack.role_title} + generated 15-Day Training Doc`);
                        } else {
                          p.setStatusMsg(res.detail || "Staffing check complete");
                        }
                        await p.onRefresh();
                      } catch (err: any) {
                        p.setErrorMsg(err.message || "Automated staffing check failed");
                      }
                    }}
                    className="rounded bg-emerald-600 px-3 py-1.5 font-medium text-white hover:bg-emerald-500"
                  >
                    Run Automated Staffing Check &amp; Notify H01
                  </button>
                </div>

                <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
                  <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                    <div className="text-slate-400">Total 10–15d Hiring Need</div>
                    <div className="text-lg font-bold text-white">{wp?.headcount_needed_summary?.total_needed ?? 0}</div>
                  </div>
                  <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                    <div className="text-slate-400">Freshers (0–1 yr)</div>
                    <div className="text-lg font-bold text-emerald-300">{byExp["0-1 yr (Fresher)"] ?? 0}</div>
                  </div>
                  <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                    <div className="text-slate-400">2-Year Specialists</div>
                    <div className="text-lg font-bold text-indigo-300">{byExp["2 yr"] ?? 0}</div>
                  </div>
                  <div className="rounded border border-slate-800 bg-slate-950/70 p-2.5">
                    <div className="text-slate-400">5–10 Year Pod Leads</div>
                    <div className="text-lg font-bold text-amber-300">{byExp["5-10 yr (Lead)"] ?? 0}</div>
                  </div>
                </div>
              </div>

              <div className="grid gap-3 md:grid-cols-2">
                {recs.map((r: any) => (
                  <div key={r.role_key} className="rounded-xl border border-slate-800 bg-slate-900/70 p-3.5 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="font-mono text-indigo-300 font-semibold">{r.department_code} • {r.experience_band} • Need: {r.headcount_needed}</span>
                      <span className="rounded bg-amber-950/70 px-1.5 py-0.5 text-[10px] text-amber-300">{r.priority} ({r.hire_window})</span>
                    </div>
                    <div className="font-semibold text-white">{r.role_title} (Seat {r.recommended_seat})</div>
                    <div className="text-slate-300"><strong className="text-slate-200">Where Utilized:</strong> {r.where_utilized}</div>
                    <div className="text-slate-400"><strong className="text-slate-300">Required Skills:</strong> {(r.required_skills || []).join(" • ")}</div>
                    <div className="text-slate-400"><strong className="text-slate-300">Agents Handled:</strong> {(r.agents_supervised || []).join(", ")} ({r.agent_leverage_target})</div>
                    <div className="text-[11px] text-emerald-300">{r.trigger_reason}</div>
                    <button
                      type="button"
                      onClick={async () => {
                        p.setErrorMsg("");
                        try {
                          const res = await apiFetch(
                            "/api/v1/enterprise/workforce-plan/generate-onboarding",
                            {
                              method: "POST",
                              body: JSON.stringify({
                                role_key: r.role_key,
                                candidate_name: `${r.department_code} ${r.experience_band} Hire`,
                                headcount: r.headcount_needed,
                                create_jd_approval: true,
                              }),
                            },
                            p.token
                          );
                          setGeneratedTrainingPack(res);
                          p.setStatusMsg(`Generated Hiring Alert + JD Approval + 15-Day Training Manual for ${r.headcount_needed}x ${r.role_title}`);
                          await p.onRefresh();
                        } catch (err: any) {
                          p.setErrorMsg(err.message || "Failed to generate training pack");
                        }
                      }}
                      className="mt-1 rounded bg-indigo-600 px-2.5 py-1 text-[11px] text-white hover:bg-indigo-500"
                    >
                      Dispatch Hiring Update &amp; Generate 15-Day Training Doc
                    </button>
                  </div>
                ))}
              </div>

              <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2.5">
                <div className="font-semibold text-white">Custom 10–15 Day Hire &amp; Role Training Document Generator</div>
                <div className="grid gap-2 sm:grid-cols-4">
                  <select
                    value={onboardForm.role_key}
                    onChange={(e) => setOnboardForm({ ...onboardForm, role_key: e.target.value })}
                    className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
                  >
                    {(wp?.available_roles || []).map((ar: any) => (
                      <option key={ar.role_key} value={ar.role_key}>
                        [{ar.experience_band}] {ar.department_code} — {ar.role_title}
                      </option>
                    ))}
                  </select>
                  <input
                    value={onboardForm.candidate_name}
                    onChange={(e) => setOnboardForm({ ...onboardForm, candidate_name: e.target.value })}
                    placeholder="New Hire / Cohort Name"
                    className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
                  />
                  <input
                    type="number"
                    min={1}
                    max={20}
                    value={onboardForm.headcount}
                    onChange={(e) => setOnboardForm({ ...onboardForm, headcount: Number(e.target.value) || 1 })}
                    placeholder="Headcount"
                    className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
                  />
                  <button
                    type="button"
                    onClick={async () => {
                      p.setErrorMsg("");
                      try {
                        const res = await apiFetch(
                          "/api/v1/enterprise/workforce-plan/generate-onboarding",
                          { method: "POST", body: JSON.stringify({ ...onboardForm, create_jd_approval: true }) },
                          p.token
                        );
                        setGeneratedTrainingPack(res);
                        p.setStatusMsg(`Prepared 15-Day Training Manual & H01 Hiring Alert (${res.role_title})`);
                        await p.onRefresh();
                      } catch (err: any) {
                        p.setErrorMsg(err.message || "Failed to generate onboarding pack");
                      }
                    }}
                    className="rounded bg-indigo-600 px-3 py-1.5 text-white"
                  >
                    Notify H01 &amp; Create Training Doc
                  </button>
                </div>

                {generatedTrainingPack?.training_markdown && (
                  <div className="rounded-lg border border-indigo-800/60 bg-slate-950/80 p-3 space-y-2">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <span className="font-semibold text-indigo-300">
                        Generated 15-Day Training Manual — {generatedTrainingPack.role_title} ({generatedTrainingPack.experience_band})
                      </span>
                      <button
                        type="button"
                        onClick={async () => {
                          const res = await fetch(
                            `${API_BASE}/api/v1/enterprise/workforce-plan/training-doc/${generatedTrainingPack.training_doc_memory_id}/download`,
                            { headers: { Authorization: `Bearer ${p.token}` } }
                          );
                          const blob = await res.blob();
                          const a = document.createElement("a");
                          a.href = URL.createObjectURL(blob);
                          a.download = `${generatedTrainingPack.role_key}_15Day_Training.md`;
                          a.click();
                        }}
                        className="rounded bg-emerald-700 px-2.5 py-1 text-[11px] text-white"
                      >
                        Download Training Manual (.md)
                      </button>
                    </div>
                    <pre className="max-h-64 overflow-y-auto whitespace-pre-wrap text-[11px] text-slate-300">
                      {generatedTrainingPack.training_markdown}
                    </pre>
                  </div>
                )}

                {alerts.length > 0 && (
                  <div className="border-t border-slate-800 pt-2 space-y-1">
                    <div className="font-semibold text-amber-300">Recent Founder (H01) Hiring Alerts ({alerts.length}) &amp; Saved Training Docs ({docs.length})</div>
                    {alerts.slice(0, 4).map((al: any) => (
                      <div key={al.id} className="rounded border border-slate-800 bg-slate-950/60 p-2">
                        <div className="font-semibold text-white">{al.title}</div>
                        <div className="text-slate-400">{al.body}</div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>
          );
        })()}
        {hrTab === "screening" && (
          <>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs space-y-2">
              <div className="font-semibold text-white">Recruitment & Untrusted Resume Screening (HR-002 / HR-004)</div>
              <div className="grid gap-2 sm:grid-cols-2">
                <input value={hrForm.job_title} onChange={(e) => setHrForm({ ...hrForm, job_title: e.target.value })} placeholder="Job Title" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
                <input value={hrForm.candidate_name} onChange={(e) => setHrForm({ ...hrForm, candidate_name: e.target.value })} placeholder="Candidate Name" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
                <input value={hrForm.candidate_email} onChange={(e) => setHrForm({ ...hrForm, candidate_email: e.target.value })} placeholder="Candidate Email" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
                <input value={hrForm.resume_text} onChange={(e) => setHrForm({ ...hrForm, resume_text: e.target.value })} placeholder="Skills / Resume Summary" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
              </div>
              <button onClick={() => p.onAction("screen_candidate", hrForm)} className="rounded bg-indigo-600 px-3 py-1.5 text-white">Screen Candidate</button>
            </div>
            <div className="space-y-2 text-xs">
              <div className="font-semibold text-white">Open Job Requisitions ({p.hrData.job_openings.length})</div>
              {p.hrData.job_openings.map((j) => (
                <div key={j.id} className="rounded border border-slate-800 bg-slate-900/60 p-2">{j.title} ({j.department_code}) — {j.status}</div>
              ))}
              <div className="font-semibold text-white pt-2">Candidates ({p.hrData.candidates.length})</div>
              {p.hrData.candidates.map((c) => (
                <div key={c.id} className="rounded border border-slate-800 bg-slate-900/60 p-3">{c.full_name} — Score: {c.score}/100 ({c.stage})</div>
              ))}
            </div>
          </>
        )}
        {hrTab === "jds" && (
          <HiringJdSection
            token={p.token}
            jobDescriptions={p.jobDescriptions}
            onRefresh={p.onRefresh}
            setStatusMsg={p.setStatusMsg}
            setErrorMsg={p.setErrorMsg}
          />
        )}
        {hrTab === "offers" && (
          <OfferLettersSection
            token={p.token}
            offerLetters={p.offerLetters}
            onRefresh={p.onRefresh}
            setStatusMsg={p.setStatusMsg}
            setErrorMsg={p.setErrorMsg}
          />
        )}
        {hrTab === "access" && (
          <UserAccessManager
            token={p.token}
            currentUser={p.currentUser}
            org={p.org}
            onRefresh={p.onRefresh}
            setStatusMsg={p.setStatusMsg}
            setErrorMsg={p.setErrorMsg}
          />
        )}
      </div>
    );
  }

  if (active === "knowledge") {
    return (
      <div className="space-y-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-semibold text-white">Upload Client RFP / Enterprise Document (.pdf, .docx, .md, .txt, .csv, .html)</span>
            <span className="text-[11px] text-emerald-300">Auto-Sanitized + Secret-Redacted • Max 5 MB</span>
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            <input
              value={uploadTitle}
              onChange={(e) => setUploadTitle(e.target.value)}
              placeholder="Optional Document Title (defaults to filename)"
              className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
            />
            <input
              type="file"
              accept=".pdf,.docx,.md,.txt,.csv,.json,.html,.htm"
              onChange={(e) => setUploadFile(e.target.files?.[0] || null)}
              className="rounded border border-slate-700 bg-slate-950 px-2 py-1 text-slate-300"
            />
          </div>
          <button
            type="button"
            disabled={uploadingDoc}
            onClick={async () => {
              if (!uploadFile) {
                p.setErrorMsg("Select a .pdf, .docx, .md, .txt, .csv, or .html file first.");
                return;
              }
              setUploadingDoc(true);
              p.setErrorMsg("");
              try {
                const fd = new FormData();
                fd.append("file", uploadFile);
                fd.append("title", uploadTitle.trim());
                fd.append("trust_level", "untrusted_external");
                const resp = await fetch(`${API_BASE}/api/v1/knowledge/upload`, {
                  method: "POST",
                  headers: { Authorization: `Bearer ${p.token}` },
                  body: fd,
                });
                const data = await resp.json().catch(() => ({}));
                if (!resp.ok) throw new Error(data.detail || `HTTP ${resp.status}`);
                p.setStatusMsg(`Uploaded "${data.filename}" (${data.extracted_chars} chars via ${data.extractor_used}) -> ${data.chunks_created} chunks indexed`);
                setUploadTitle("");
                await p.onRefresh();
              } catch (err: any) {
                p.setErrorMsg(err.message || "File upload failed");
              } finally {
                setUploadingDoc(false);
              }
            }}
            className="rounded bg-indigo-600 px-3 py-1.5 text-white"
          >
            {uploadingDoc ? "Extracting & Indexing..." : "Extract & Index File"}
          </button>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs space-y-2">
          <div className="font-semibold text-white">Ingest Knowledge Document (pgvector / EmbeddingVector)</div>
          <input value={kbTitle} onChange={(e) => setKbTitle(e.target.value)} placeholder="Document Title" className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
          <textarea value={kbContent} onChange={(e) => setKbContent(e.target.value)} placeholder="Document Content..." className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" rows={3} />
          <button onClick={() => p.onAction("ingest_kb", { title: kbTitle, content: kbContent })} className="rounded bg-indigo-600 px-3 py-1.5 text-white">Ingest & Chunk</button>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs space-y-3">
          <div className="flex gap-2">
            <input value={kbQuery} onChange={(e) => setKbQuery(e.target.value)} placeholder="Semantic Search Query..." className="flex-1 rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <button onClick={() => p.onAction("search_kb", kbQuery)} className="rounded bg-slate-800 px-3 py-1.5 text-white">Search KB</button>
          </div>
          {p.kbResults.length > 0 && (
            <div className="space-y-2">
              {p.kbResults.map((r) => (
                <div key={r.chunk_id} className="rounded border border-slate-800 bg-slate-950 p-2">
                  <div className="font-mono text-indigo-400">Score: {r.score} • {r.metadata?.title || "Document"}</div>
                  <div className="mt-1 text-slate-300">{r.content}</div>
                </div>
              ))}
            </div>
          )}
        </div>
        <FourLayerMemoryAndSkillsPanel
          token={p.token}
          mode="memory"
          memoryEntries={p.entData?.memory || []}
          skills={p.entData?.skills || []}
          performance={p.entData?.performance || []}
          onRefresh={p.onRefresh}
          setStatusMsg={p.setStatusMsg}
          setErrorMsg={p.setErrorMsg}
        />
      </div>
    );
  }

  if (active === "cost") {
    return (
      <div className="space-y-4">
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          <KpiCard label="Committed Spend" value={`₹${Number(p.budget?.committed_inr ?? 0).toLocaleString()}`} sub={`Tier: ${p.budget?.tier ?? "normal"}`} />
          <KpiCard label="Remaining Ceiling" value={`₹${Number(p.budget?.remaining_inr ?? 50000).toLocaleString()}`} sub="Hard Cap: ₹50,000" />
          <KpiCard label="Daily Committed" value={`₹${Number(p.budget?.daily_committed_inr ?? 0).toLocaleString()}`} sub="Daily Limit: ₹2,500" />
          <KpiCard label="Emergency Stop" value={p.budget?.emergency_stop_active ? "ACTIVE" : "OFF"} sub={`Founder Override: ${p.budget?.founder_override_active ? "YES" : "NO"}`} />
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
          <h4 className="text-sm font-semibold text-white">Cost Ledger ({p.ledger.length} entries)</h4>
          <div className="mt-2 space-y-1 text-xs text-slate-300">
            {p.ledger.map((e) => (
              <div key={e.reservation_id} className="flex justify-between border-b border-slate-800/70 py-1">
                <span>{e.reservation_id} • {e.category} • {e.notes}</span>
                <span>Settled: ₹{e.settled_inr} ({e.status})</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    );
  }

  if (active === "health") {
    return (
      <div className="space-y-4">
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          <KpiCard label="Database" value={(p.sysHealth?.database || "connected").toUpperCase()} sub="SQLAlchemy + Alembic" />
          <KpiCard label="Queue Mode" value={p.sysHealth?.queue?.mode || "db_queue_fallback"} sub={`Queue Depth: ${p.sysHealth?.queue_depth ?? 0}`} />
          <KpiCard label="Running / DLQ Tasks" value={`${p.sysHealth?.running_tasks ?? 0} / ${p.sysHealth?.dead_letter_tasks ?? 0}`} sub={`Concurrency Cap: ${p.sysHealth?.worker_concurrency_default ?? 5}`} />
          <KpiCard label="Enabled Cron Jobs" value={p.sysHealth?.enabled_cron_schedules ?? 0} sub="Wave-1 Cost-Safe Schedules" />
        </div>
        <div className="flex gap-3">
          <button onClick={() => p.onAction("scheduler_tick")} className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-medium text-white">Run Scheduler Tick</button>
          <button onClick={() => p.onAction("recover_runs")} className="rounded-lg bg-slate-800 px-4 py-2 text-xs font-medium text-white">Recover Interrupted Runs</button>
        </div>
      </div>
    );
  }

  if (active === "settings") {
    return (
      <div className="space-y-5">
        <div className="grid gap-4 md:grid-cols-3">
          <KpiCard label="Actual Human Employees" value={p.org?.actual_employee_count ?? 0} sub={`Organizational Target: ${p.org?.target_employee_headcount ?? 10}`} />
          <KpiCard label="Occupied Supervisory Seats" value={`${p.org?.occupied_seat_count ?? 0} / ${p.org?.total_supervisory_seats ?? 10}`} sub="Multiple seats per employee supported" />
          {(p.currentUser?.is_founder || p.currentUser?.org_role === "admin" || (p.currentUser?.seats || []).includes("H01")) ? (
            <div className="rounded-xl border border-rose-900/60 bg-rose-950/30 p-4 flex flex-col justify-between">
              <p className="text-xs uppercase text-rose-300">Global Emergency Kill Switch</p>
              <button onClick={() => p.onAction("emergency_stop", { enabled: !p.budget?.emergency_stop_active })} className="mt-2 rounded bg-rose-600 px-3 py-2 text-xs font-semibold text-white hover:bg-rose-500">
                {p.budget?.emergency_stop_active ? "Deactivate Emergency Stop" : "Activate Global Emergency Stop"}
              </button>
            </div>
          ) : (
            <KpiCard label="Your Profile Role" value={String(p.currentUser?.org_role || "member").toUpperCase()} sub={`Dept: ${p.currentUser?.department_code || "MGT"} • @${p.currentUser?.username || ""}`} />
          )}
        </div>

        <UserAccessManager
          token={p.token}
          currentUser={p.currentUser}
          org={p.org}
          onRefresh={p.onRefresh}
          setStatusMsg={p.setStatusMsg}
          setErrorMsg={p.setErrorMsg}
        />

        <div className="grid gap-3 md:grid-cols-2">
          {(p.org?.seats || []).map((s: any) => (
            <div key={s.code} className="rounded-xl border border-slate-800 bg-slate-900/60 p-3 text-xs">
              <div className="flex justify-between font-semibold text-white">
                <span>{s.code} — {s.name}</span>
                <span className={s.status === "occupied" ? "text-emerald-400" : "text-slate-400"}>{s.status}</span>
              </div>
              <p className="mt-1 text-slate-400">{s.description}</p>
            </div>
          ))}
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-xs">
          <div className="font-semibold text-white mb-2">RKS AI Products ({p.products.length}) & OPC Governance ({p.opcItems.length})</div>
          {[...p.products, ...p.opcItems].map((item: any, idx: number) => (
            <div key={idx} className="border-b border-slate-800 py-1 text-slate-300">{item.code} — {item.name || item.title} ({item.status})</div>
          ))}
        </div>
      </div>
    );
  }

  if (active === "integrations") {
    const mcpServers = p.entData?.mcpServers || [];
    return (
      <div className="space-y-4">
        <div className="space-y-3">
          {p.integrations.map((i) => (
            <div key={i.code} className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs">
              <div>
                <div className="font-semibold text-white">{i.name} ({i.code})</div>
                <div className="text-slate-400">Status: {i.health_status} {i.last_error ? `• ${i.last_error}` : ""}</div>
              </div>
              <button onClick={() => p.onAction("probe_integration", i.code)} className="rounded bg-slate-800 px-3 py-1.5 text-white hover:bg-slate-700">
                Run Health Check
              </button>
            </div>
          ))}
        </div>

        <div className="rounded-xl border border-indigo-900/50 bg-slate-900/70 p-4 text-xs space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="font-semibold text-white">Tool-Gateway-Gated MCP Server Registry ({mcpServers.length} Configured)</span>
            <span className="text-[11px] text-amber-300">SSRF-Protected • Excluded Channels Blocked • Default Policy: ask_first</span>
          </div>
          <div className="grid gap-2.5 md:grid-cols-2">
            {mcpServers.map((srv: any) => (
              <div key={srv.code} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 space-y-1.5">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-semibold text-indigo-300">{srv.code} ({srv.transport})</span>
                  <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] uppercase text-amber-300">Policy: {srv.gateway_policy}</span>
                </div>
                <div className="font-medium text-white">{srv.name}</div>
                <div className="text-slate-400">{srv.purpose}</div>
                <div className="flex items-center justify-between pt-1">
                  <span className="font-mono text-[11px] text-slate-500 truncate max-w-[230px]">{srv.endpoint}</span>
                  <button
                    type="button"
                    onClick={async () => {
                      p.setErrorMsg("");
                      try {
                        const res = await apiFetch(`/api/v1/enterprise/mcp-servers/${encodeURIComponent(srv.code)}/probe`, { method: "POST" }, p.token);
                        p.setStatusMsg(`MCP ${res.code}: ${res.detail} (Policy: ${res.gateway_policy})`);
                        await p.onRefresh();
                      } catch (err: any) {
                        p.setErrorMsg(err.message || "MCP probe failed");
                      }
                    }}
                    className="rounded bg-slate-800 px-2.5 py-1 text-[11px] text-white hover:bg-slate-700"
                  >
                    Probe MCP
                  </button>
                </div>
              </div>
            ))}
          </div>
          <div className="border-t border-slate-800 pt-3 grid gap-2 sm:grid-cols-4">
            <input value={mcpForm.code} onChange={(e) => setMcpForm({ ...mcpForm, code: e.target.value })} placeholder="Code (e.g. MCP-CRM)" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <input value={mcpForm.name} onChange={(e) => setMcpForm({ ...mcpForm, name: e.target.value })} placeholder="MCP Server Name" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <input value={mcpForm.endpoint} onChange={(e) => setMcpForm({ ...mcpForm, endpoint: e.target.value })} placeholder="Public HTTPS URL or stdio pkg" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <button
              type="button"
              onClick={async () => {
                if (!mcpForm.code.trim() || !mcpForm.name.trim() || !mcpForm.endpoint.trim()) {
                  p.setErrorMsg("Enter MCP code, name, and endpoint.");
                  return;
                }
                p.setErrorMsg("");
                try {
                  const res = await apiFetch(
                    "/api/v1/enterprise/mcp-servers",
                    { method: "POST", body: JSON.stringify({ ...mcpForm, read_only: true, allowed_departments: ["DEV", "RND"] }) },
                    p.token
                  );
                  p.setStatusMsg(`Registered MCP ${res.code} (Tool Gateway policy: ${res.gateway_policy})`);
                  setMcpForm({ code: "", name: "", transport: "http", endpoint: "", purpose: "" });
                  await p.onRefresh();
                } catch (err: any) {
                  p.setErrorMsg(err.message || "Failed to register MCP server");
                }
              }}
              className="rounded bg-indigo-600 px-3 py-1.5 text-white"
            >
              Register MCP Server
            </button>
          </div>
        </div>
      </div>
    );
  }

  if (active === "tasks") {
    return (
      <AtomicTaskCheckoutPanel
        token={p.token}
        tasks={p.tasks}
        onRefresh={p.onRefresh}
        setStatusMsg={p.setStatusMsg}
        setErrorMsg={p.setErrorMsg}
      />
    );
  }

  if (active === "workflows") {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3 text-xs">
        <h3 className="text-sm font-semibold text-white">Workflow Automation (WF01–WF15 • {p.workflows.length} Configured)</h3>
        <div className="grid gap-2.5 md:grid-cols-3">
          {p.workflows.map((wf: any) => (
            <div key={wf.code || wf.id} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 space-y-1">
              <div className="flex items-center justify-between">
                <span className="font-mono text-indigo-300 font-semibold">{wf.code}</span>
                <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] uppercase text-emerald-300">{wf.status || "ready"}</span>
              </div>
              <div className="font-medium text-white">{wf.name}</div>
              <div className="text-slate-400">Trigger: {wf.trigger_type || "hybrid"} • Owner: {wf.owner_agent_code || wf.department_code || "OPS"}</div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  if (active === "research") {
    const rndAgents = p.agents.filter((a) => a.department_code === "RND");
    return (
      <MarketResearchStudio
        token={p.token}
        currentUser={p.currentUser}
        marketData={p.entData?.marketResearch}
        rndAgents={rndAgents}
        opcItems={p.opcItems}
        onRefresh={p.onRefresh}
        setStatusMsg={p.setStatusMsg}
        setErrorMsg={p.setErrorMsg}
      />
    );
  }

  if (active === "models") {
    return (
      <div className="space-y-4 text-xs">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
          <h3 className="text-sm font-semibold text-white">AI Model Router Providers ({p.providers.length})</h3>
          <div className="grid gap-2.5 md:grid-cols-3">
            {p.providers.map((pr: any) => (
              <div key={pr.code} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-indigo-300 font-semibold">{pr.code}</span>
                  <span className={`rounded px-1.5 py-0.5 text-[10px] uppercase ${pr.is_enabled ? "bg-emerald-950/70 text-emerald-300" : "bg-slate-800 text-slate-400"}`}>
                    {pr.is_enabled ? "enabled" : "disabled"}
                  </span>
                </div>
                <div className="font-medium text-white">{pr.display_name || pr.code}</div>
                <div className="text-slate-400">
                  Credentials: {pr.has_valid_credentials ? "Configured" : "Standby"} • Limit: {pr.rate_limit_rpm ?? 60} RPM
                </div>
              </div>
            ))}
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
          <h3 className="text-sm font-semibold text-white">Recent Model Execution &amp; Cache Savings ({p.modelUsage.length})</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr><th className="p-2">Provider</th><th className="p-2">Model</th><th className="p-2">Tokens</th><th className="p-2">Cost ₹</th><th className="p-2">Latency</th><th className="p-2">Status</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {p.modelUsage.slice(0, 25).map((u: any, idx: number) => (
                  <tr key={idx}>
                    <td className="p-2 font-mono text-indigo-300">{u.provider_code}</td>
                    <td className="p-2 text-white">{u.model_name}</td>
                    <td className="p-2">{(u.prompt_tokens || 0) + (u.completion_tokens || 0)}</td>
                    <td className="p-2">₹{u.actual_cost_inr}</td>
                    <td className="p-2">{u.latency_ms} ms</td>
                    <td className="p-2 text-emerald-300">{u.status}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  }

  if (active === "audit") {
    return (
      <div className="space-y-4 text-xs">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
          <h3 className="text-sm font-semibold text-white">Security Incidents ({p.incidents.length})</h3>
          {p.incidents.length === 0 ? (
            <p className="text-emerald-400">Zero active security incidents recorded.</p>
          ) : (
            p.incidents.map((inc: any, idx: number) => (
              <div key={idx} className="rounded border border-rose-800 bg-rose-950/40 p-2.5 text-rose-200">{inc.title} ({inc.severity})</div>
            ))
          )}
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
          <h3 className="text-sm font-semibold text-white">Immutable Audit Trail ({p.auditLogs.length})</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr><th className="p-2">Action</th><th className="p-2">Actor</th><th className="p-2">Resource</th><th className="p-2">Timestamp</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {p.auditLogs.slice(0, 30).map((log: any, idx: number) => (
                  <tr key={log.id || idx}>
                    <td className="p-2 font-mono text-indigo-300">{log.action}</td>
                    <td className="p-2 text-white">{log.actor_type}:{log.actor_id}</td>
                    <td className="p-2 text-slate-300">{log.resource_type} ({log.resource_id})</td>
                    <td className="p-2 text-slate-400">{log.created_at}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
      <h3 className="text-sm font-semibold text-white">{active}</h3>
      <p className="mt-3 text-xs text-slate-400">Select a division or submenu tab above.</p>
    </div>
  );
}
