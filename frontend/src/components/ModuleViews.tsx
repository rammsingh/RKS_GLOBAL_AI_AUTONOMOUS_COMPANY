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

interface ModuleProps {
  active: ModuleId;
  token: string;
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
  const [projForm, setProjForm] = useState({ name: "", department_code: "DEV", scope_summary: "" });
  const [hrForm, setHrForm] = useState({ job_title: "Senior Fabric Engineer", department_code: "DAT", candidate_name: "", candidate_email: "", resume_text: "" });
  const [empForm, setEmpForm] = useState({ full_name: "", email: "", password: "", seat_code: "H03" });
  const [finTab, setFinTab] = useState<"invoices" | "gst">("invoices");
  const [hrTab, setHrTab] = useState<"screening" | "jds" | "offers">("screening");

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

        <RevenueAndMissionControlPanel
          token={p.token}
          revenueCenter={p.entData?.revenue}
          missions={p.entData?.missions || []}
          roadmap={p.entData?.roadmap || []}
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

  if (active === "workforce" || active === "agents") {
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

  if (active === "sales" || active === "quotations") {
    return (
      <div className="space-y-6">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5">
          <h3 className="text-sm font-semibold text-white">Execute Sales-to-Quotation Pipeline (WF01–WF08 + HITL Gate)</h3>
          <div className="mt-3 grid gap-3 sm:grid-cols-3">
            <input value={p.s2qForm.company_name} onChange={(e) => p.setS2qForm({ ...p.s2qForm, company_name: e.target.value })} placeholder="Company Name" className="rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <input value={p.s2qForm.contact_name} onChange={(e) => p.setS2qForm({ ...p.s2qForm, contact_name: e.target.value })} placeholder="Decision Maker" className="rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
            <input value={p.s2qForm.contact_email} onChange={(e) => p.setS2qForm({ ...p.s2qForm, contact_email: e.target.value })} placeholder="Corporate Email" className="rounded border border-slate-700 bg-slate-950 px-3 py-2 text-sm" />
          </div>
          <button onClick={() => p.onAction("run_sales_to_quotation")} className="mt-3 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-500">
            Run Sales-to-Quotation Pipeline
          </button>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <h4 className="text-sm font-semibold text-white">CRM Leads ({p.leads.length}) • Customers ({p.customers.length})</h4>
            <div className="mt-2 space-y-2 text-xs">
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

          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <h4 className="text-sm font-semibold text-white">Quotations ({p.quotations.length})</h4>
            <div className="mt-2 space-y-2 text-xs">
              {p.quotations.map((q) => (
                <div key={q.id} className="rounded border border-slate-800 p-2 space-y-1">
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
            <button onClick={() => p.onAction("create_campaign", campForm)} className="rounded bg-indigo-600 px-3 py-1.5 text-white">
              Draft Campaign with Selected Skill (HITL Publish Gate)
            </button>
            <button type="button" onClick={() => loadPlaybook(campForm.skill_code)} className="rounded border border-slate-700 bg-slate-950 px-3 py-1.5 text-slate-200 hover:border-slate-500">
              {loadingPlaybook ? "Loading Playbook..." : "Inspect Skill Playbook"}
            </button>
          </div>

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
            ["screening", "1. Candidate Screening"],
            ["jds", "2. Job Descriptions (All Depts)"],
            ["offers", "3. Offer Letters (H01/H10)"],
          ].map(([id, label]) => (
            <button
              key={id}
              onClick={() => setHrTab(id as "screening" | "jds" | "offers")}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium ${hrTab === id ? "bg-indigo-600 text-white" : "bg-slate-900 text-slate-300 hover:bg-slate-800"}`}
            >
              {label}
            </button>
          ))}
        </div>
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
      </div>
    );
  }

  if (active === "knowledge") {
    return (
      <div className="space-y-4">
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
      <div className="space-y-4">
        <div className="grid gap-4 md:grid-cols-3">
          <KpiCard label="Actual Human Employees" value={p.org?.actual_employee_count ?? 0} sub={`Organizational Target: ${p.org?.target_employee_headcount ?? 10}`} />
          <KpiCard label="Occupied Supervisory Seats" value={`${p.org?.occupied_seat_count ?? 0} / ${p.org?.total_supervisory_seats ?? 10}`} sub="Multiple seats per employee supported" />
          <div className="rounded-xl border border-rose-900/60 bg-rose-950/30 p-4 flex flex-col justify-between">
            <p className="text-xs uppercase text-rose-300">Global Emergency Kill Switch</p>
            <button onClick={() => p.onAction("emergency_stop", { enabled: !p.budget?.emergency_stop_active })} className="mt-2 rounded bg-rose-600 px-3 py-2 text-xs font-semibold text-white hover:bg-rose-500">
              {p.budget?.emergency_stop_active ? "Deactivate Emergency Stop" : "Activate Global Emergency Stop"}
            </button>
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs space-y-2">
          <div className="font-semibold text-white">Add Human Employee & Assign Supervisory Seat</div>
          <div className="grid gap-2 sm:grid-cols-4">
            <input value={empForm.full_name} onChange={(e) => setEmpForm({ ...empForm, full_name: e.target.value })} placeholder="Full Name" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <input value={empForm.email} onChange={(e) => setEmpForm({ ...empForm, email: e.target.value })} placeholder="Email" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <input type="password" value={empForm.password} onChange={(e) => setEmpForm({ ...empForm, password: e.target.value })} placeholder="Password (min 10)" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <select value={empForm.seat_code} onChange={(e) => setEmpForm({ ...empForm, seat_code: e.target.value })} className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5">
              {(p.org?.seats || []).map((s: any) => (
                <option key={s.code} value={s.code}>{s.code} — {s.name}</option>
              ))}
            </select>
          </div>
          <button onClick={() => p.onAction("create_employee", empForm)} className="rounded bg-indigo-600 px-3 py-1.5 text-white">Add Employee & Assign Seat</button>
        </div>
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
    return (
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

  const viewDataMap: Record<string, { title: string; rows: any[] }> = {
    tasks: { title: "Task Management", rows: p.tasks },
    workflows: { title: "Workflow Automation (WF01–WF15)", rows: p.workflows },
    research: { title: "Research & Innovation + OPC Legal Checklist", rows: [...p.agents.filter((a) => a.department_code === "RND"), ...p.opcItems] },
    models: { title: `AI Model Router (${p.providers.length} Providers • ${p.modelUsage.length} Usage Logs)`, rows: [...p.providers, ...p.modelUsage.slice(0, 20)] },
    audit: { title: `Security & Audit Logs (${p.auditLogs.length}) • Incidents (${p.incidents.length})`, rows: [...p.incidents, ...p.auditLogs.slice(0, 25)] },
  };

  const view = viewDataMap[active] || { title: active, rows: [] };
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
      <h3 className="text-sm font-semibold text-white">{view.title}</h3>
      {view.rows.length === 0 ? (
        <p className="mt-3 text-xs text-slate-400">No live database records yet for this view.</p>
      ) : (
        <div className="mt-3 space-y-2 text-xs">
          {view.rows.map((row, idx) => (
            <pre key={idx} className="overflow-x-auto rounded border border-slate-800 bg-slate-950 p-2 text-slate-300">
              {JSON.stringify(row, null, 2)}
            </pre>
          ))}
        </div>
      )}
    </div>
  );
}
