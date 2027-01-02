"use client";

import React, { useCallback, useEffect, useState } from "react";
import { ArrowLeft, Menu, RefreshCw, ShieldAlert, X } from "lucide-react";
import { apiFetch, COMMAND_CENTER_DIVISIONS, COMMAND_CENTER_MODULES, ModuleId } from "@/lib/api";
import { ModuleContent } from "@/components/ModuleViews";
import { AdminHrWorkspace } from "@/components/AdminHrWorkspace";
import { TrainingWorkspace } from "@/components/TrainingWorkspace";

function RksBrandLogo({ compact = false }: { compact?: boolean }) {
  return (
    <div className="flex items-center gap-2.5 shrink-0">
      <div className={`flex items-center justify-center rounded-lg bg-[#edf2f8] p-1 shadow-sm ${compact ? "h-9 w-9" : "h-11 w-11"}`}>
        <img src="/rks-logo.png" alt="RKS Global AI Consulting logo" className="h-full w-full object-contain" />
      </div>
      <div className="flex flex-col leading-none">
        <span className={`font-extrabold tracking-tight leading-none text-white ${compact ? "text-lg" : "text-xl"}`}>RKS</span>
        <span className="mt-0.5 text-[10px] font-bold uppercase tracking-[0.18em] leading-none text-indigo-400">GLOBAL AI</span>
      </div>
    </div>
  );
}

const stripModuleNumber = (label: string) => label.replace(/^\d+\.\s*/, "");

export default function CommandCenterPage() {
  const [token, setToken] = useState<string | null>(null);
  const [currentUser, setCurrentUser] = useState<any>(null);
  const [activeModule, setActiveModule] = useState<ModuleId>("executive");
  const [navHistory, setNavHistory] = useState<ModuleId[]>([]);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const [firstLoginPw, setFirstLoginPw] = useState({ current_password: "", new_password: "", confirm_password: "" });
  const [firstLoginProfile, setFirstLoginProfile] = useState({ job_title: "", profile_summary: "", skills_csv: "" });

  const navigateTo = useCallback(
    (nextMod: ModuleId) => {
      if (nextMod === activeModule) return;
      setStatusMsg("");
      setErrorMsg("");
      setNavHistory((hist) => [...hist, activeModule].slice(-10));
      setActiveModule(nextMod);
    },
    [activeModule]
  );

  const goBack = useCallback(() => {
    if (navHistory.length === 0) return;
    setStatusMsg("");
    setErrorMsg("");
    const previous = navHistory[navHistory.length - 1];
    setNavHistory((hist) => hist.slice(0, -1));
    setActiveModule(previous);
  }, [navHistory]);
  const [statusMsg, setStatusMsg] = useState<string>("");
  const [errorMsg, setErrorMsg] = useState<string>("");
  const [isRefreshing, setIsRefreshing] = useState(false);

  const [email, setEmail] = useState("ramakant@rksglobalai.com");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("Ramakant Singh");
  const [bootstrapMode, setBootstrapMode] = useState(false);

  const [execData, setExecData] = useState<any>(null);
  const [departments, setDepartments] = useState<any[]>([]);
  const [agents, setAgents] = useState<any[]>([]);
  const [tasks, setTasks] = useState<any[]>([]);
  const [workflows, setWorkflows] = useState<any[]>([]);
  const [approvals, setApprovals] = useState<any[]>([]);
  const [leads, setLeads] = useState<any[]>([]);
  const [proposals, setProposals] = useState<any[]>([]);
  const [quotations, setQuotations] = useState<any[]>([]);
  const [projects, setProjects] = useState<any[]>([]);
  const [campaigns, setCampaigns] = useState<any[]>([]);
  const [customers, setCustomers] = useState<any[]>([]);
  const [catalog, setCatalog] = useState<{ services: any[]; rate_cards: any[] }>({ services: [], rate_cards: [] });
  const [products, setProducts] = useState<any[]>([]);
  const [opcItems, setOpcItems] = useState<any[]>([]);
  const [tickets, setTickets] = useState<any[]>([]);
  const [invoices, setInvoices] = useState<any[]>([]);
  const [hrData, setHrData] = useState<{ job_openings: any[]; candidates: any[] }>({ job_openings: [], candidates: [] });
  const [integrations, setIntegrations] = useState<any[]>([]);
  const [providers, setProviders] = useState<any[]>([]);
  const [modelUsage, setModelUsage] = useState<any[]>([]);
  const [kbResults, setKbResults] = useState<any[]>([]);
  const [budget, setBudget] = useState<any>(null);
  const [ledger, setLedger] = useState<any[]>([]);
  const [auditLogs, setAuditLogs] = useState<any[]>([]);
  const [incidents, setIncidents] = useState<any[]>([]);
  const [org, setOrg] = useState<any>(null);
  const [mediaStatus, setMediaStatus] = useState<any>(null);
  const [sysHealth, setSysHealth] = useState<any>(null);
  const [admData, setAdmData] = useState<any>({ overview: null, profiles: [], gst: [], wa: [], jds: [], offers: [], tasks: [] });
  const [entData, setEntData] = useState<any>({
    revenue: null,
    offers: [],
    contracts: [],
    missions: [],
    roadmap: [],
    memory: [],
    skills: [],
    performance: [],
    customerSuccess: [],
    mcpServers: [],
    kernel: null,
    peerTrainingStatus: null,
    workforcePlan: null,
    marketResearch: null,
  });
  const [paperclipData, setPaperclipData] = useState<any>({
    evalSuites: [],
    evalRuns: [],
    cliJobs: [],
    chats: [],
    reviews: [],
    gatewayRules: [],
  });
  const [selectedAgent, setSelectedAgent] = useState<any>(null);

  const [deptFilter, setDeptFilter] = useState("");
  const [execFilter, setExecFilter] = useState("");
  const [ceoObjective, setCeoObjective] = useState("");
  const [s2qForm, setS2qForm] = useState({
    company_name: "Global Fabric Corp",
    industry: "Enterprise IT & FinTech",
    service_code: "SVC-MS-FABRIC",
    country: "India",
    region_code: "IN",
    currency: "INR",
    tax_id_ref: "",
    contact_name: "Priya Sharma",
    contact_email: "priya@globalfabric.in",
  });

  const refreshAll = useCallback(async (jwt: string, notifyUser = false) => {
    setIsRefreshing(true);
    if (notifyUser) {
      setErrorMsg("");
    }
    try {
      const [
        dExec, dDepts, dAgents, dTasks, dWfs, dApps, dLeads, dProps, dQuotes,
        dProj, dCamp, dCust, dCat, dProd, dOpc, dTix, dInv, dHr, dInt, dProv,
        dUsage, dBud, dLed, dAud, dInc, dOrg, dMedia, dSysHealth, dMe
      ] = await Promise.all([
        apiFetch("/api/v1/dashboard/executive", {}, jwt),
        apiFetch("/api/v1/departments", {}, jwt),
        apiFetch("/api/v1/agents", {}, jwt),
        apiFetch("/api/v1/tasks", {}, jwt),
        apiFetch("/api/v1/workflows", {}, jwt),
        apiFetch("/api/v1/approvals", {}, jwt),
        apiFetch("/api/v1/crm/leads", {}, jwt),
        apiFetch("/api/v1/proposals", {}, jwt),
        apiFetch("/api/v1/quotations", {}, jwt),
        apiFetch("/api/v1/projects", {}, jwt),
        apiFetch("/api/v1/campaigns", {}, jwt),
        apiFetch("/api/v1/customers", {}, jwt),
        apiFetch("/api/v1/catalog", {}, jwt),
        apiFetch("/api/v1/products", {}, jwt),
        apiFetch("/api/v1/opc-compliance", {}, jwt),
        apiFetch("/api/v1/support/tickets", {}, jwt),
        apiFetch("/api/v1/finance/invoices", {}, jwt),
        apiFetch("/api/v1/hr/overview", {}, jwt),
        apiFetch("/api/v1/integrations", {}, jwt),
        apiFetch("/api/v1/models/providers", {}, jwt),
        apiFetch("/api/v1/models/usage", {}, jwt),
        apiFetch("/api/v1/budget/status", {}, jwt),
        apiFetch("/api/v1/budget/ledger", {}, jwt),
        apiFetch("/api/v1/audit/logs", {}, jwt),
        apiFetch("/api/v1/incidents", {}, jwt),
        apiFetch("/api/v1/auth/organization", {}, jwt),
        apiFetch("/api/v1/integrations/media-studio/status", {}, jwt),
        apiFetch("/api/v1/system/health", {}, jwt),
        apiFetch("/api/v1/auth/me", {}, jwt).catch(() => null),
      ]);
      if (dMe) {
        setCurrentUser(dMe);
        setFirstLoginProfile({
          job_title: dMe.job_title || "",
          profile_summary: dMe.profile_summary || "",
          skills_csv: (dMe.skills || []).join(", "),
        });
      }
      setExecData(dExec);
      setDepartments(dDepts.departments || []);
      setAgents(dAgents.agents || []);
      setTasks(dTasks.tasks || []);
      setWorkflows(dWfs.workflows || []);
      setApprovals(dApps.approvals || []);
      setLeads(dLeads.leads || []);
      setProposals(dProps.proposals || []);
      setQuotations(dQuotes.quotations || []);
      setProjects(dProj.projects || []);
      setCampaigns(dCamp.campaigns || []);
      setCustomers(dCust.customers || []);
      setCatalog(dCat);
      setProducts(dProd.products || []);
      setOpcItems(dOpc.items || []);
      setTickets(dTix.tickets || []);
      setInvoices(dInv.invoices || []);
      setHrData(dHr);
      setIntegrations(dInt.integrations || []);
      setProviders(dProv.providers || []);
      setModelUsage(dUsage.usage || []);
      setBudget(dBud);
      setLedger(dLed.entries || []);
      setAuditLogs(dAud.logs || []);
      setIncidents(dInc.incidents || []);
      setOrg(dOrg);
      setMediaStatus(dMedia);
      setSysHealth(dSysHealth);
      const [aOv, aProf, aGst, aWa, aJd, aOff, aTask] = await Promise.all([
        apiFetch("/api/v1/adm/overview", {}, jwt).catch(() => null),
        apiFetch("/api/v1/adm/company-profiles", {}, jwt).catch(() => ({ profiles: [] })),
        apiFetch("/api/v1/adm/gst-reminders", {}, jwt).catch(() => ({ reminders: [] })),
        apiFetch("/api/v1/adm/whatsapp", {}, jwt).catch(() => ({ templates: [] })),
        apiFetch("/api/v1/adm/job-descriptions", {}, jwt).catch(() => ({ job_descriptions: [] })),
        apiFetch("/api/v1/adm/offer-letters", {}, jwt).catch(() => ({ offer_letters: [] })),
        apiFetch("/api/v1/adm/tasks", {}, jwt).catch(() => ({ tasks: [] })),
      ]);
      setAdmData({
        overview: aOv,
        profiles: aProf.profiles || [],
        gst: aGst.reminders || [],
        wa: aWa.templates || [],
        jds: aJd.job_descriptions || [],
        offers: aOff.offer_letters || [],
        tasks: aTask.tasks || [],
      });
      const [eRev, eOff, eCtr, eMsn, eRoad, eMem, eSkl, ePerf, eCs, eMcp, eKrn, ePt, eWp, eMr] = await Promise.all([
        apiFetch("/api/v1/revenue/command-center", {}, jwt).catch(() => null),
        apiFetch("/api/v1/revenue/offers", {}, jwt).catch(() => ({ offers: [] })),
        apiFetch("/api/v1/revenue/contracts", {}, jwt).catch(() => ({ contracts: [] })),
        apiFetch("/api/v1/enterprise/missions", {}, jwt).catch(() => ({ missions: [] })),
        apiFetch("/api/v1/enterprise/execution-plan", {}, jwt).catch(() => ({ items: [] })),
        apiFetch("/api/v1/enterprise/memory", {}, jwt).catch(() => ({ entries: [] })),
        apiFetch("/api/v1/enterprise/skills", {}, jwt).catch(() => ({ skills: [] })),
        apiFetch("/api/v1/enterprise/performance", {}, jwt).catch(() => ({ agents: [] })),
        apiFetch("/api/v1/enterprise/customer-success", {}, jwt).catch(() => ({ accounts: [] })),
        apiFetch("/api/v1/enterprise/mcp-servers", {}, jwt).catch(() => ({ servers: [] })),
        apiFetch("/api/v1/enterprise/kernel", {}, jwt).catch(() => null),
        apiFetch("/api/v1/enterprise/peer-training/status", {}, jwt).catch(() => null),
        apiFetch("/api/v1/enterprise/workforce-plan", {}, jwt).catch(() => null),
        apiFetch("/api/v1/enterprise/market-research", {}, jwt).catch(() => null),
      ]);
      setEntData({
        revenue: eRev,
        offers: eOff.offers || [],
        contracts: eCtr.contracts || [],
        missions: eMsn.missions || [],
        roadmap: eRoad.items || [],
        memory: eMem.entries || [],
        skills: eSkl.skills || [],
        performance: ePerf.agents || [],
        customerSuccess: eCs.accounts || [],
        mcpServers: eMcp.servers || [],
        kernel: eKrn,
        peerTrainingStatus: ePt,
        workforcePlan: eWp,
        marketResearch: eMr,
      });
      const [pEval, pCli, pChat, pRev, pGw] = await Promise.all([
        apiFetch("/api/v1/paperclip/evals/suites", {}, jwt).catch(() => ({ suites: [], recent_runs: [] })),
        apiFetch("/api/v1/paperclip/cli-harness", {}, jwt).catch(() => ({ jobs: [] })),
        apiFetch("/api/v1/paperclip/chats", {}, jwt).catch(() => ({ threads: [] })),
        apiFetch("/api/v1/paperclip/reviews", {}, jwt).catch(() => ({ comments: [] })),
        apiFetch("/api/v1/paperclip/tool-gateway", {}, jwt).catch(() => ({ rules: [] })),
      ]);
      setPaperclipData({
        evalSuites: pEval.suites || [],
        evalRuns: pEval.recent_runs || [],
        cliJobs: pCli.jobs || [],
        chats: pChat.threads || [],
        reviews: pRev.comments || [],
        gatewayRules: pGw.rules || [],
      });
      if (notifyUser) {
        setStatusMsg(`Live data refreshed at ${new Date().toLocaleTimeString()}`);
      }
    } catch (e: any) {
      const msg = String(e?.message || "Failed to load dashboard data");
      if (e?.status === 401 || /invalid or expired token|authentication required|user inactive/i.test(msg)) {
        window.sessionStorage.removeItem("rks_token");
        setToken(null);
        setCurrentUser(null);
        setNavHistory([]);
        setErrorMsg("Your session expired. Please sign in again to continue.");
      } else {
        setErrorMsg(msg);
      }
    } finally {
      setIsRefreshing(false);
    }
  }, []);

  useEffect(() => {
    const saved = window.sessionStorage.getItem("rks_token");
    if (saved) {
      setToken(saved);
      refreshAll(saved);
    }
  }, [refreshAll]);

  const handleAuth = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg("");
    setStatusMsg("");
    try {
      if (bootstrapMode) {
        await apiFetch("/api/v1/auth/bootstrap-founder", {
          method: "POST",
          body: JSON.stringify({ email, full_name: fullName, password }),
        });
      }
      const res = await apiFetch("/api/v1/auth/login", {
        method: "POST",
        body: JSON.stringify({ identifier: email.trim(), password }),
      });
      window.sessionStorage.setItem("rks_token", res.access_token);
      setToken(res.access_token);
      if (res.user) {
        setCurrentUser(res.user);
        setFirstLoginProfile({
          job_title: res.user.job_title || "",
          profile_summary: res.user.profile_summary || "",
          skills_csv: (res.user.skills || []).join(", "),
        });
        if (
          res.user.default_module &&
          res.user.allowed_modules &&
          !res.user.allowed_modules.includes("*")
        ) {
          setActiveModule(res.user.default_module as ModuleId);
        } else {
          setActiveModule("executive");
        }
      }
      await refreshAll(res.access_token);
    } catch (err: any) {
      setErrorMsg(err.message);
    }
  };

  const handleSelectAgent = async (code: string) => {
    if (!code || !token) {
      setSelectedAgent(null);
      return;
    }
    const profile = await apiFetch(`/api/v1/agents/${code}`, {}, token);
    setSelectedAgent(profile);
  };

  const handleAction = async (action: string, payload?: any) => {
    if (!token) return;
    setErrorMsg("");
    setStatusMsg("");
    try {
      if (action === "run_ceo") {
        const res = await apiFetch("/api/v1/ceo/objectives", { method: "POST", body: JSON.stringify({ objective: ceoObjective, execute_now: true }) }, token);
        setStatusMsg(`AI CEO orchestrated ${res.child_task_ids?.length || 0} tasks in ${res.department_code}`);
        setCeoObjective("");
      } else if (action === "toggle_dept_pause") {
        await apiFetch(`/api/v1/departments/${payload.code}/pause?paused=${payload.paused}`, { method: "POST" }, token);
      } else if (action === "toggle_agent_pause") {
        await apiFetch(`/api/v1/agents/${payload.code}/pause?paused=${payload.paused}`, { method: "POST" }, token);
      } else if (action === "decide_approval") {
        await apiFetch(`/api/v1/approvals/${payload.id}/decide`, { method: "POST", body: JSON.stringify({ decision: payload.decision, comment: "Decided in Command Center" }) }, token);
        setStatusMsg(`Approval ${payload.decision}`);
      } else if (action === "run_sales_to_quotation") {
        const res = await apiFetch("/api/v1/workflows/sales-to-quotation", { method: "POST", body: JSON.stringify(s2qForm) }, token);
        setStatusMsg(`Quotation ${res.quote_number} created (₹${Number(res.total_inr).toLocaleString()}) — Pending Human Approval`);
      } else if (action === "execute_approved_quote") {
        const res = await apiFetch(`/api/v1/workflows/sales-to-quotation/${payload.quotation_id}/execute-approved?approval_id=${payload.approval_id}`, { method: "POST" }, token);
        setStatusMsg(`Approved outreach prepared for ${res.quote_number}`);
      } else if (action === "emergency_stop") {
        await apiFetch("/api/v1/system/emergency-stop", { method: "POST", body: JSON.stringify({ enabled: payload.enabled, reason: "Command Center Toggle" }) }, token);
      } else if (action === "probe_integration") {
        const res = await apiFetch(`/api/v1/integrations/${payload}/health`, { method: "POST" }, token);
        setStatusMsg(`${payload}: ${res.health_status} (${res.detail})`);
      } else if (action === "create_campaign") {
        const qs = new URLSearchParams(payload).toString();
        const res = await apiFetch(`/api/v1/workflows/marketing-content?${qs}`, { method: "POST" }, token);
        setStatusMsg(`Campaign queued for HITL publish approval (${res.approval_id})`);
      } else if (action === "create_project") {
        const qs = new URLSearchParams(payload).toString();
        await apiFetch(`/api/v1/projects?${qs}`, { method: "POST" }, token);
        setStatusMsg(`Project created in ${payload.department_code}`);
      } else if (action === "create_ticket") {
        const qs = new URLSearchParams(payload).toString();
        const res = await apiFetch(`/api/v1/support/tickets?${qs}`, { method: "POST" }, token);
        setStatusMsg(`Ticket classified (${res.category}/${res.priority}) — Pending reply approval`);
      } else if (action === "create_invoice") {
        const res = await apiFetch(`/api/v1/finance/invoices?subtotal_inr=${payload.subtotal_inr}`, { method: "POST" }, token);
        setStatusMsg(`GST Invoice ${res.invoice_number} (₹${res.total_inr}) awaiting human verification`);
      } else if (action === "invoice_followup") {
        const res = await apiFetch(`/api/v1/finance/invoices/${payload}/follow-up`, { method: "POST" }, token);
        setStatusMsg(`AR Payment Follow-up (WF12) queued for HITL approval (${res.approval_id || "pending"})`);
      } else if (action === "onboard_client") {
        const qs = new URLSearchParams(payload).toString();
        const res = await apiFetch(`/api/v1/workflows/client-onboarding?${qs}`, { method: "POST" }, token);
        setStatusMsg(`Client onboarded (${res.customer_id || "created"}) + Delivery Project & Welcome Email queued`);
      } else if (action === "screen_candidate") {
        const qs = new URLSearchParams(payload).toString();
        const res = await apiFetch(`/api/v1/workflows/recruitment?${qs}`, { method: "POST" }, token);
        setStatusMsg(`Candidate scored ${res.score}/100 — Interview invite pending H10/H01 approval`);
      } else if (action === "ingest_kb") {
        const qs = new URLSearchParams(payload).toString();
        const res = await apiFetch(`/api/v1/knowledge/ingest?${qs}`, { method: "POST" }, token);
        setStatusMsg(`Ingested ${res.chunks_created} chunks into Knowledge Center`);
      } else if (action === "search_kb") {
        const res = await apiFetch(`/api/v1/knowledge/search?q=${encodeURIComponent(payload)}`, {}, token);
        setKbResults(res.results || []);
        setStatusMsg(`KB Search returned ${res.results?.length || 0} matching chunks`);
      } else if (action === "create_employee") {
        await apiFetch("/api/v1/auth/users", {
          method: "POST",
          body: JSON.stringify({ email: payload.email, full_name: payload.full_name, password: payload.password, seat_codes: [payload.seat_code] }),
        }, token);
        setStatusMsg(`Added ${payload.full_name} to seat ${payload.seat_code}`);
      } else if (action === "scheduler_tick") {
        const res = await apiFetch("/api/v1/scheduler/tick", { method: "POST" }, token);
        setStatusMsg(`Scheduler checked ${res.checked_schedules} schedules; enqueued ${res.enqueued_agents?.length || 0}`);
      } else if (action === "recover_runs") {
        const res = await apiFetch("/api/v1/tasks/recover", { method: "POST" }, token);
        setStatusMsg(`Recovered ${res.recovered_runs} interrupted runs`);
      }
      await refreshAll(token);
    } catch (err: any) {
      const msg = String(err?.message || "Action failed");
      if (err?.status === 401 || /invalid or expired token|authentication required|user inactive/i.test(msg)) {
        window.sessionStorage.removeItem("rks_token");
        setToken(null);
        setCurrentUser(null);
        setNavHistory([]);
        setErrorMsg("Your session expired. Please sign in again to continue.");
      } else {
        setErrorMsg(msg);
      }
    }
  };

  if (!token) {
    return (
      <div className="flex min-h-screen items-center justify-center p-4">
        <form onSubmit={handleAuth} className="w-full max-w-md space-y-4 rounded-2xl border border-slate-800 bg-slate-900 p-6 shadow-xl">
          <div className="space-y-2">
            <RksBrandLogo />
            <p className="text-xs font-mono uppercase text-indigo-400">RKS Global AI Consulting Pvt. Ltd.</p>
            <h1 className="text-xl font-bold text-white">RKS AI Automation OS</h1>
            <p className="text-xs text-slate-400">Enterprise Data, BI, Agentic AI, SaaS &amp; Training • 100 AI Agents • 10 Seats</p>
          </div>
          {errorMsg && <div className="rounded bg-rose-950/70 p-2 text-xs text-rose-300">{errorMsg}</div>}
          {bootstrapMode && (
            <input value={fullName} onChange={(e) => setFullName(e.target.value)} placeholder="Founder Full Name" required className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white" />
          )}
          <input type="text" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="User ID or Email (e.g. emp.rahul or email)" required className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white" />
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password (min 10 chars)" required className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white" />
          <button type="submit" className="w-full rounded-lg bg-indigo-600 py-2.5 text-sm font-semibold text-white hover:bg-indigo-500">
            {bootstrapMode ? "Bootstrap Founder (H01) & Enter" : "Sign In to Command Center"}
          </button>
          <button type="button" onClick={() => setBootstrapMode(!bootstrapMode)} className="w-full text-center text-xs text-slate-400 hover:text-white">
            {bootstrapMode ? "Already initialized? Sign in" : "First-time setup? Bootstrap Founder (H01)"}
          </button>
        </form>
      </div>
    );
  }

  if (currentUser?.must_reset_password) {
    const handleCompleteOnboarding = async (e: React.FormEvent) => {
      e.preventDefault();
      setErrorMsg("");
      setStatusMsg("");
      if (firstLoginPw.new_password.length < 10) {
        setErrorMsg("New password must be at least 10 characters.");
        return;
      }
      if (firstLoginPw.new_password !== firstLoginPw.confirm_password) {
        setErrorMsg("New password and confirm password must match.");
        return;
      }
      try {
        await apiFetch(
          "/api/v1/auth/reset-password",
          {
            method: "POST",
            body: JSON.stringify({
              current_password: firstLoginPw.current_password,
              new_password: firstLoginPw.new_password,
            }),
          },
          token
        );
        const skills = firstLoginProfile.skills_csv
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean);
        await apiFetch(
          "/api/v1/auth/me/profile",
          {
            method: "PUT",
            body: JSON.stringify({
              job_title: firstLoginProfile.job_title || undefined,
              profile_summary: firstLoginProfile.profile_summary,
              skills,
            }),
          },
          token
        );
        setFirstLoginPw({ current_password: "", new_password: "", confirm_password: "" });
        setStatusMsg("Password reset & profile saved! Welcome to RKS AI Automation OS.");
        await refreshAll(token);
      } catch (err: any) {
        setErrorMsg(err.message || "Failed to complete password reset");
      }
    };

    return (
      <div className="flex min-h-screen items-center justify-center bg-[#090d16] p-4">
        <form onSubmit={handleCompleteOnboarding} className="w-full max-w-lg space-y-4 rounded-2xl border border-indigo-800/60 bg-slate-900 p-6 shadow-xl text-xs">
          <div className="flex items-start justify-between gap-2">
            <div className="space-y-1">
              <RksBrandLogo compact />
              <h1 className="text-lg font-bold text-white pt-1">Reset Your Password &amp; Explain Your Profile</h1>
              <p className="text-slate-400">
                Welcome, <span className="text-white font-semibold">{currentUser.full_name}</span> (@{currentUser.username}) • Role:{" "}
                <span className="uppercase text-indigo-300 font-semibold">{currentUser.org_role}</span> • Dept:{" "}
                <span className="text-emerald-300 font-semibold">{currentUser.department_code}</span>
              </p>
            </div>
            <button
              type="button"
              onClick={() => {
                apiFetch("/api/v1/auth/logout", { method: "POST" }, token).catch(() => {});
                window.sessionStorage.removeItem("rks_token");
                setToken(null);
                setCurrentUser(null);
              }}
              className="rounded border border-slate-700 px-2.5 py-1 text-slate-300 hover:bg-slate-800"
            >
              Sign Out
            </button>
          </div>
          {errorMsg && <div className="rounded bg-rose-950/70 p-2.5 text-rose-300">{errorMsg}</div>}
          <div className="space-y-2 border-t border-slate-800 pt-3">
            <div className="font-semibold text-white">1. Set Your Personal Password</div>
            <input
              type="password"
              value={firstLoginPw.current_password}
              onChange={(e) => setFirstLoginPw({ ...firstLoginPw, current_password: e.target.value })}
              placeholder="Temporary Password assigned by Admin / VP / HR"
              required
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white"
            />
            <div className="grid gap-2 sm:grid-cols-2">
              <input
                type="password"
                value={firstLoginPw.new_password}
                onChange={(e) => setFirstLoginPw({ ...firstLoginPw, new_password: e.target.value })}
                placeholder="New Password (min 10 chars)"
                required
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white"
              />
              <input
                type="password"
                value={firstLoginPw.confirm_password}
                onChange={(e) => setFirstLoginPw({ ...firstLoginPw, confirm_password: e.target.value })}
                placeholder="Confirm New Password"
                required
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white"
              />
            </div>
          </div>
          <div className="space-y-2 border-t border-slate-800 pt-3">
            <div className="font-semibold text-white">2. Explain Your Profile &amp; Skills (Agreed with Management)</div>
            <input
              value={firstLoginProfile.job_title}
              onChange={(e) => setFirstLoginProfile({ ...firstLoginProfile, job_title: e.target.value })}
              placeholder="Your Role / Job Title"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white"
            />
            <textarea
              rows={3}
              value={firstLoginProfile.profile_summary}
              onChange={(e) => setFirstLoginProfile({ ...firstLoginProfile, profile_summary: e.target.value })}
              placeholder="Explain your background, domain strengths, and responsibilities in RKS Global AI..."
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white"
            />
            <input
              value={firstLoginProfile.skills_csv}
              onChange={(e) => setFirstLoginProfile({ ...firstLoginProfile, skills_csv: e.target.value })}
              placeholder="Key Skills (comma-separated, e.g. Sales CRM, Microsoft Fabric, Python)"
              className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white"
            />
          </div>
          <button type="submit" className="w-full rounded-lg bg-indigo-600 py-2.5 text-sm font-semibold text-white hover:bg-indigo-500">
            Save Password &amp; Profile → Start Work
          </button>
        </form>
      </div>
    );
  }

  const allowedModulesList: string[] = currentUser?.allowed_modules || ["*"];
  const hasFullAccess = allowedModulesList.includes("*");
  const allowedSet = new Set(allowedModulesList);
  const visibleDivisions = hasFullAccess
    ? COMMAND_CENTER_DIVISIONS
    : COMMAND_CENTER_DIVISIONS.filter((d) => d.modules.some((m) => allowedSet.has(m)));
  const activeDivision =
    visibleDivisions.find((d) => d.modules.includes(activeModule)) ?? visibleDivisions[0] ?? COMMAND_CENTER_DIVISIONS[0];
  const visibleTabModules = hasFullAccess
    ? activeDivision.modules
    : activeDivision.modules.filter((m) => allowedSet.has(m));
  const pendingApprovalsCount = approvals.filter((a) => a.status === "pending").length;
  const activeSubIndex = Math.max(0, visibleTabModules.indexOf(activeModule));
  const activeModRaw = COMMAND_CENTER_MODULES.find((m) => m.id === activeModule);
  const activeModDisplay = `${activeSubIndex + 1}. ${stripModuleNumber(activeModRaw?.label || activeModule)}`;

  return (
    <div className="flex min-h-screen bg-[#090d16] text-slate-100">
      <aside className={`${mobileMenuOpen ? "fixed inset-y-0 left-0 z-50 block" : "hidden"} w-64 shrink-0 border-r border-slate-800 bg-slate-950 p-4 lg:block`}>
        <div className="flex items-start justify-between pb-4 border-b border-slate-800/80 mb-3">
          <div className="space-y-2">
            <RksBrandLogo compact />
            <div>
              <p className="text-[10px] font-mono text-indigo-400">RKS AI AUTOMATION OS</p>
              <h2 className="text-sm font-bold text-white">
                Command Center ({COMMAND_CENTER_MODULES.length})
              </h2>
              <p className="text-[10px] text-slate-400">{COMMAND_CENTER_DIVISIONS.length} Business Divisions</p>
            </div>
          </div>
          <button onClick={() => setMobileMenuOpen(false)} className="lg:hidden"><X className="h-5 w-5" /></button>
        </div>
        <nav className="space-y-1.5">
          {visibleDivisions.map((div) => {
            const isActiveDiv = activeDivision.id === div.id;
            const firstAllowedInDiv = hasFullAccess
              ? div.modules[0]
              : div.modules.find((m) => allowedSet.has(m)) || div.modules[0];
            const modCount = hasFullAccess
              ? div.modules.length
              : div.modules.filter((m) => allowedSet.has(m)).length;
            return (
              <button
                key={div.id}
                onClick={() => {
                  if (!div.modules.includes(activeModule)) {
                    navigateTo(firstAllowedInDiv);
                  }
                  setMobileMenuOpen(false);
                }}
                className={`w-full rounded-lg px-3 py-2.5 text-left transition ${
                  isActiveDiv
                    ? "bg-indigo-600 font-semibold text-white shadow-sm"
                    : "text-slate-300 hover:bg-slate-900"
                }`}
              >
                <div className="flex items-center justify-between gap-2 text-xs">
                  <span>{div.label}</span>
                  <span className={`rounded px-1.5 py-0.5 text-[10px] font-mono ${isActiveDiv ? "bg-indigo-800/80 text-indigo-100" : "bg-slate-900 text-slate-400"}`}>
                    {modCount}
                  </span>
                </div>
                {div.id === "executive_cmd" && pendingApprovalsCount > 0 && (
                  <p className={`mt-1 text-[10px] ${isActiveDiv ? "text-amber-200" : "text-amber-400"}`}>
                    {pendingApprovalsCount} pending approval{pendingApprovalsCount > 1 ? "s" : ""}
                  </p>
                )}
              </button>
            );
          })}
        </nav>
      </aside>

      <main className="flex-1 p-4 md:p-6 min-w-0">
        <header className="mb-4 flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
          <div className="flex items-center gap-3.5">
            <button onClick={() => setMobileMenuOpen(true)} className="rounded border border-slate-700 p-2 lg:hidden">
              <Menu className="h-4 w-4" />
            </button>
            <div>
              <p className="text-[11px] font-medium uppercase tracking-wider text-indigo-400">
                {activeDivision.label}
              </p>
              <h1 className="text-lg font-bold text-white">
                {activeModDisplay}
              </h1>
              <p className="text-xs text-slate-400">{activeDivision.workflowSummary}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            {budget?.emergency_stop_active && (
              <span className="inline-flex items-center gap-1 rounded bg-rose-700 px-2.5 py-1 text-xs font-semibold text-white">
                <ShieldAlert className="h-3.5 w-3.5" /> EMERGENCY STOP
              </span>
            )}
            <button
              onClick={goBack}
              disabled={navHistory.length === 0}
              title={
                navHistory.length > 0
                  ? `Back to ${stripModuleNumber(COMMAND_CENTER_MODULES.find((m) => m.id === navHistory[navHistory.length - 1])?.label || "")} (${navHistory.length}/10)`
                  : "No previous menu in history (tracks up to 10 steps)"
              }
              className={`inline-flex items-center gap-1.5 rounded border px-3 py-1.5 text-xs font-medium transition ${
                navHistory.length > 0
                  ? "border-slate-600 bg-slate-900 text-white hover:bg-slate-800"
                  : "border-slate-800 bg-slate-950 text-slate-600 cursor-not-allowed"
              }`}
            >
              <ArrowLeft className="h-3.5 w-3.5" />
              <span>Back{navHistory.length > 0 ? ` (${navHistory.length})` : ""}</span>
            </button>
            <button
              onClick={() => refreshAll(token, true)}
              disabled={isRefreshing}
              className="inline-flex items-center gap-1.5 rounded border border-slate-700 px-3 py-1.5 text-xs hover:bg-slate-800 disabled:opacity-60"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${isRefreshing ? "animate-spin" : ""}`} />
              <span>{isRefreshing ? "Refreshing..." : "Refresh"}</span>
            </button>
            {currentUser && (
              <button
                type="button"
                onClick={() => navigateTo("settings")}
                title="Open My Profile, Password Reset & Role Governance"
                className="hidden sm:inline-flex items-center gap-1.5 rounded border border-indigo-700/60 bg-indigo-950/60 px-2.5 py-1.5 text-[11px] text-indigo-200 hover:bg-indigo-900/60"
              >
                <span className="font-mono">@{currentUser.username}</span>
                <span className="uppercase font-semibold text-white">• {currentUser.org_role}</span>
                <span className="text-emerald-300">({currentUser.department_code})</span>
              </button>
            )}
            <button onClick={() => { apiFetch("/api/v1/auth/logout", { method: "POST" }, token).catch(() => {}); window.sessionStorage.removeItem("rks_token"); setToken(null); setCurrentUser(null); setNavHistory([]); }} className="rounded border border-slate-700 px-3 py-1.5 text-xs text-slate-300 hover:bg-slate-800">Sign Out</button>
          </div>
        </header>

        <div className="mb-5 flex flex-wrap gap-1.5 border-b border-slate-800 pb-3" role="tablist" aria-label="Division Submenu Tabs">
          {visibleTabModules.map((modId, idx) => {
            const mod = COMMAND_CENTER_MODULES.find((m) => m.id === modId);
            if (!mod) return null;
            const isTabActive = activeModule === modId;
            return (
              <button
                key={modId}
                role="tab"
                aria-selected={isTabActive}
                onClick={() => navigateTo(modId)}
                className={`inline-flex items-center gap-1.5 rounded-t-lg border-b-2 px-3 py-2 text-xs transition ${
                  isTabActive
                    ? "border-indigo-400 bg-indigo-600/20 font-semibold text-white"
                    : "border-transparent bg-slate-900/60 text-slate-300 hover:bg-slate-800/80 hover:text-white"
                }`}
              >
                <span>{`${idx + 1}. ${stripModuleNumber(mod.label)}`}</span>
                {modId === "approvals" && pendingApprovalsCount > 0 && (
                  <span className="rounded-full bg-amber-500/20 px-1.5 py-0.5 text-[10px] font-semibold text-amber-300">
                    {pendingApprovalsCount}
                  </span>
                )}
              </button>
            );
          })}
        </div>

        {statusMsg && <div className="mb-4 rounded-lg border border-emerald-700/60 bg-emerald-950/50 p-3 text-xs text-emerald-200">{statusMsg}</div>}
        {errorMsg && <div className="mb-4 rounded-lg border border-rose-700/60 bg-rose-950/50 p-3 text-xs text-rose-200">{errorMsg}</div>}

        {activeModule === "training" || activeModule === "training_doc" ? (
          <TrainingWorkspace
            token={token}
            mode={activeModule === "training_doc" ? "document" : "interactive"}
            onNavigate={navigateTo}
          />
        ) : activeModule === "adm" ? (
          <AdminHrWorkspace
            token={token}
            overview={admData.overview}
            profiles={admData.profiles}
            whatsappTemplates={admData.wa}
            admTasks={admData.tasks}
            approvals={approvals}
            onNavigate={navigateTo}
            onRefresh={() => refreshAll(token)}
            setStatusMsg={setStatusMsg}
            setErrorMsg={setErrorMsg}
          />
        ) : (
          <ModuleContent
          active={activeModule}
          token={token}
          currentUser={currentUser}
          execData={execData}
          departments={departments}
          agents={agents}
          tasks={tasks}
          workflows={workflows}
          approvals={approvals}
          leads={leads}
          proposals={proposals}
          quotations={quotations}
          projects={projects}
          campaigns={campaigns}
          customers={customers}
          catalog={catalog}
          products={products}
          opcItems={opcItems}
          tickets={tickets}
          invoices={invoices}
          hrData={hrData}
          integrations={integrations}
          providers={providers}
          modelUsage={modelUsage}
          kbResults={kbResults}
          budget={budget}
          ledger={ledger}
          auditLogs={auditLogs}
          incidents={incidents}
          org={org}
          mediaStatus={mediaStatus}
          sysHealth={sysHealth}
          selectedAgent={selectedAgent}
          onSelectAgent={handleSelectAgent}
          onAction={handleAction}
          deptFilter={deptFilter}
          setDeptFilter={setDeptFilter}
          execFilter={execFilter}
          setExecFilter={setExecFilter}
          ceoObjective={ceoObjective}
          setCeoObjective={setCeoObjective}
          s2qForm={s2qForm}
          setS2qForm={setS2qForm}
          gstReminders={admData.gst}
          jobDescriptions={admData.jds}
          offerLetters={admData.offers}
          entData={entData}
          paperclipData={paperclipData}
          onRefresh={() => refreshAll(token)}
          setStatusMsg={setStatusMsg}
          setErrorMsg={setErrorMsg}
        />
        )}
      </main>
    </div>
  );
}
