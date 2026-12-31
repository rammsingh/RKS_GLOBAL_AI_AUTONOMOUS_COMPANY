"use client";

import React, { useEffect, useState } from "react";
import { API_BASE, ModuleId } from "@/lib/api";

interface TrainingProps {
  token: string;
  mode?: "interactive" | "document";
  onNavigate: (mod: ModuleId) => void;
}

type TrainingTab = "quickstart" | "workflows" | "workforce" | "governance" | "operations" | "plan15";

function renderCodeAndItalic(text: string): React.ReactNode {
  const parts = text.split(/(`[^`]+`|\*[^*]+\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("`") && part.endsWith("`") && part.length > 2) {
      return <code key={idx} className="rounded bg-slate-800 px-1 py-0.5 font-mono text-[11px] text-indigo-300">{part.slice(1, -1)}</code>;
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return <em key={idx} className="italic text-slate-300">{part.slice(1, -1)}</em>;
    }
    return <React.Fragment key={idx}>{part}</React.Fragment>;
  });
}

function renderInlineMarkdown(text: string): React.ReactNode {
  const parts = text.split(/(\*\*[^*]+\*\*)/g);
  return parts.map((part, idx) => {
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      return <strong key={idx} className="font-semibold text-white">{renderCodeAndItalic(part.slice(2, -2))}</strong>;
    }
    return <React.Fragment key={idx}>{renderCodeAndItalic(part)}</React.Fragment>;
  });
}

function MarkdownDocumentView({ content }: { content: string }) {
  const lines = content.split(/\r?\n/);
  return (
    <div className="space-y-2 text-xs leading-relaxed text-slate-200">
      {lines.map((line, i) => {
        if (line.startsWith("# ")) {
          return <h2 key={i} className="pt-2 text-lg font-bold text-white">{renderInlineMarkdown(line.slice(2))}</h2>;
        }
        if (line.startsWith("## ")) {
          return <h3 key={i} className="pt-4 border-t border-slate-800 text-sm font-bold text-indigo-300">{renderInlineMarkdown(line.slice(3))}</h3>;
        }
        if (line.startsWith("### ")) {
          return <h4 key={i} className="pt-2 text-xs font-semibold uppercase tracking-wide text-amber-300">{renderInlineMarkdown(line.slice(4))}</h4>;
        }
        if (line.trim() === "---") {
          return <hr key={i} className="my-3 border-slate-800" />;
        }
        if (/^\s*\|[-\s|:]+\|\s*$/.test(line)) {
          return null;
        }
        if (line.trim().startsWith("|") && line.trim().endsWith("|")) {
          const cells = line.trim().slice(1, -1).split("|").map((c) => c.trim());
          return (
            <div key={i} className="grid gap-2 rounded border border-slate-800/80 bg-slate-950/60 px-3 py-1.5" style={{ gridTemplateColumns: `repeat(${Math.max(1, cells.length)}, minmax(0, 1fr))` }}>
              {cells.map((cell, ci) => (
                <div key={ci} className="text-slate-200">{renderInlineMarkdown(cell)}</div>
              ))}
            </div>
          );
        }
        if (line.startsWith("- ") || line.startsWith("   - ")) {
          return (
            <div key={i} className={line.startsWith("   ") ? "pl-6 text-slate-300" : "pl-3 text-slate-200"}>
              • {renderInlineMarkdown(line.replace(/^\s*-\s+/, ""))}
            </div>
          );
        }
        if (/^\d+\.\s/.test(line)) {
          return <div key={i} className="pl-3 text-slate-200">{renderInlineMarkdown(line)}</div>;
        }
        if (!line.trim()) {
          return <div key={i} className="h-1" />;
        }
        return <p key={i} className="text-slate-300">{renderInlineMarkdown(line)}</p>;
      })}
    </div>
  );
}

export function TrainingWorkspace({ token, mode = "interactive", onNavigate }: TrainingProps) {
  const [tab, setTab] = useState<TrainingTab>("quickstart");
  const [docData, setDocData] = useState<{ filename: string; title: string; content: string } | null>(null);
  const [docErr, setDocErr] = useState<string>("");
  const [plan15, setPlan15] = useState<any>(null);
  const [planErr, setPlanErr] = useState<string>("");

  useEffect(() => {
    if (tab !== "plan15" && mode === "document") return;
    let active = true;
    fetch(`${API_BASE}/api/v1/enterprise/next-15-days-plan`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then(async (res) => {
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
        if (active) {
          setPlanErr("");
          setPlan15(data);
        }
      })
      .catch((e) => {
        if (active) setPlanErr(e.message || "Unable to load 15-day plan");
      });
    return () => {
      active = false;
    };
  }, [tab, mode, token]);

  useEffect(() => {
    if (mode !== "document") return;
    let active = true;
    fetch(`${API_BASE}/api/v1/adm/training-guide`, {
      headers: { Authorization: `Bearer ${token}` },
    })
      .then(async (res) => {
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
        if (active) {
          setDocErr("");
          setDocData(data);
        }
      })
      .catch((e) => {
        if (active) setDocErr(e.message || "Unable to load training manual");
      });
    return () => {
      active = false;
    };
  }, [mode, token]);

  if (mode === "document") {
    const downloadDoc = async () => {
      const res = await fetch(`${API_BASE}/api/v1/adm/training-guide?download=true`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) return;
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "RKS_Command_Center_Training_Manual.md";
      a.click();
      URL.revokeObjectURL(url);
    };

    return (
      <div className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-indigo-700/50 bg-indigo-950/30 p-4">
          <div>
            <h3 className="text-sm font-semibold text-white">
              Official Training Manual — <code className="text-indigo-300">docs/TRAINING_GUIDE.md</code>
            </h3>
            <p className="text-xs text-slate-300">
              Complete operator handbook covering all 9 Divisions, 26+ modules, workflows, HITL approvals, and the ₹50K hard cap.
            </p>
          </div>
          <div className="flex flex-wrap gap-2 text-xs">
            <button
              onClick={downloadDoc}
              className="rounded bg-indigo-600 px-3 py-1.5 font-medium text-white hover:bg-indigo-500"
            >
              Download Manual (.md)
            </button>
            <button
              onClick={() => window.print()}
              className="rounded border border-slate-700 bg-slate-900 px-3 py-1.5 font-medium text-slate-200 hover:bg-slate-800"
            >
              Print / Save PDF
            </button>
          </div>
        </div>
        {docErr && <div className="rounded border border-rose-700 bg-rose-950/50 p-3 text-xs text-rose-200">{docErr}</div>}
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-6">
          {docData ? (
            <MarkdownDocumentView content={docData.content} />
          ) : (
            <p className="text-xs text-slate-400">Loading training manual from repository (`docs/TRAINING_GUIDE.md`)...</p>
          )}
        </div>
      </div>
    );
  }

  const tabs: readonly [TrainingTab, string][] = [
    ["quickstart", "1. Platform Quick Start & Step-by-Step"],
    ["workflows", "2. Core Business Workflows"],
    ["workforce", "3. 100 Agents & Role Hierarchy"],
    ["governance", "4. Approvals & ₹50K Budget"],
    ["operations", "5. Local Mode vs AWS"],
    ["plan15", "6. Next 15-Day Plan (Always Ahead)"],
  ];

  return (
    <div className="space-y-5 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-indigo-700/50 bg-indigo-950/30 p-4">
        <div>
          <h3 className="text-sm font-semibold text-white">
            Welcome to RKS AI Automation OS — Interactive Training Guide
          </h3>
          <p className="mt-1 text-slate-300">
            Learn each business division, run live workflows, and review human approval &amp; ₹50K budget controls.
          </p>
        </div>
        <button
          onClick={() => onNavigate("training_doc")}
          className="rounded bg-indigo-600 px-3 py-1.5 text-xs font-medium text-white hover:bg-indigo-500"
        >
          Open Full Training Manual Document →
        </button>
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        {tabs.map(([id, label]) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
              tab === id ? "bg-indigo-600 text-white" : "bg-slate-900 text-slate-300 hover:bg-slate-800"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "quickstart" && (
        <div className="space-y-4">
          <div className="grid gap-3 md:grid-cols-3">
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-1.5">
              <p className="font-semibold text-indigo-300">Step 1 — Sign In &amp; Password Reset</p>
              <p className="text-slate-300">
                Sign in with User ID or Email (`480`-min session). New employees automatically reset their temp password &amp; explain their profile/skills on first login.
              </p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-1.5">
              <p className="font-semibold text-indigo-300">Step 2 — Role-Tailored Workspace</p>
              <p className="text-slate-300">
                <strong>Admin → VP → HR</strong> assign roles, departments, and seats (`H01–H10`), and can promote or demote team members with full audit trails.
              </p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-1.5">
              <p className="font-semibold text-indigo-300">Step 3 — Execute, Research &amp; Approve</p>
              <p className="text-slate-300">
                Run Marketing, CRM, 10–15d Hiring Alerts, or <strong>RND-008 Global Market Research</strong>—and clear actions in <strong>Approval Inbox</strong>.
              </p>
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
            <h4 className="text-sm font-semibold text-white">8 Core Business Divisions — Direct Map</h4>
            <div className="grid gap-2 sm:grid-cols-2">
              {[
                { div: "1. Executive Command", desc: "AI CEO objective dispatch & pending human approvals.", mod: "executive" as ModuleId },
                { div: "2. Marketing, Pre-Sales & CRM", desc: "Marketing campaigns FIRST -> Lead CRM -> Proposals -> Commercial Quotations.", mod: "marketing" as ModuleId },
                { div: "3. Delivery & Engineering", desc: "Software Practice, Data/Fabric/BI, Task Ops & WF01–WF15 Workflows.", mod: "dev" as ModuleId },
                { div: "4. Client Support & Service", desc: "SLA Service Desk, Client Onboarding & Sanitized Knowledge Base.", mod: "support" as ModuleId },
                { div: "5. Finance, Billing & GST", desc: "Client Invoices, Payment Follow-up (WF12), GST Calendar & ₹50k FinOps.", mod: "finance" as ModuleId },
                { div: "6. HR & Workforce Ops (RMG)", desc: "Resume screening, Job Descriptions, Offer Letters, 10 Depts & 100 Agents.", mod: "hr" as ModuleId },
                { div: "7. Strategy, R&D & Corp Admin", desc: "Market Research & OPC Legal + Company Profiles & WhatsApp Comms.", mod: "research" as ModuleId },
                { div: "8. Enterprise IT & Security", desc: "Model Router, Integrations, Security Audit Trail, SRE Health & Settings.", mod: "models" as ModuleId },
              ].map((item) => (
                <div key={item.div} className="flex items-center justify-between gap-3 rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                  <div>
                    <div className="font-semibold text-white">{item.div}</div>
                    <div className="text-slate-400">{item.desc}</div>
                  </div>
                  <button
                    onClick={() => onNavigate(item.mod)}
                    className="shrink-0 rounded bg-indigo-600/80 px-2.5 py-1.5 text-[11px] font-medium text-white hover:bg-indigo-500"
                  >
                    Open
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {tab === "workflows" && (
        <div className="space-y-3">
          {[
            {
              title: "Workflow A — Demand Gen (Marketing) -> CRM -> Quote -> Client Onboarding",
              steps: "1. Start in Marketing & Demand Gen to create LinkedIn/Blog/Media campaigns -> 2. Qualify leads in Sales & Lead CRM -> 3. Review Technical Proposal -> 4. Export Commercial Quotation PDF & approve Outreach -> 5. Click Onboard Client (WF09) to spin up Delivery & Support.",
              mod: "marketing" as ModuleId,
              btn: "Open Marketing (Funnel Start)",
            },
            {
              title: "Workflow B — GST Invoice & Return Verification (Finance & GST)",
              steps: "1. Open Finance -> Tab 1 creates client GST invoice draft -> Tab 2 manages GSTR-1/3B/9 schedules, flags overdue filings to H08/H01, and marks verified only after you enter an ARN/doc ref.",
              mod: "finance" as ModuleId,
              btn: "Open Finance & GST",
            },
            {
              title: "Workflow C — Hiring JD, Screening & Offer Letters (HR & Organization)",
              steps: "1. Open HR -> Screen candidate resumes safely -> Draft department Job Descriptions (requires H10 approval to publish) -> Create versioned Offer Letters (restricted to H01/H10 with approval gate).",
              mod: "hr" as ModuleId,
              btn: "Open HR Workspace",
            },
            {
              title: "Workflow D — Corporate Profiles & Bilingual WhatsApp (Corporate Admin)",
              steps: "1. Open Corporate Admin -> Generate verified company introductions (.md export) -> Draft English/Hindi WhatsApp responses with HITL gate -> Manage extensible Admin task templates.",
              mod: "adm" as ModuleId,
              btn: "Open Corporate Admin",
            },
            {
              title: "Workflow E — Customer Inquiry to Resolution (Support & Service)",
              steps: "1. Open Customer Support -> Log inquiry -> Agent auto-classifies ticket and pulls Knowledge Base context -> Draft reply waits for human approval before external send.",
              mod: "support" as ModuleId,
              btn: "Open Customer Support",
            },
            {
              title: "Workflow F — Global Market & SaaS Product Launch Research (RND-008 -> H01)",
              steps: "1. Open Division 7 -> Market Research, R&D & OPC -> 2. Run World-Market Radar Scan or analyze a custom product idea (Voice AI, Fabric Copilot, Algo Trading, Astro AI) -> 3. Inspect Demand Score, Investment Breakdown, M3/M6/M12 Scenarios & Growth Plan -> 4. Executive Director (H01/VP) clicks Approve MVP Product Track (creates Product + HITL Approval).",
              mod: "research" as ModuleId,
              btn: "Open Market Research (RND-008)",
            },
            {
              title: "Workflow G — Multi-User Logins, Profile & Promote/Demote (Admin -> VP -> HR)",
              steps: "1. Open Settings (or HR Tab 5) -> 2. Admin/VP/HR assigns User ID + temp password + department profile -> 3. Employee logs in, resets password & explains profile/skills -> 4. Admin/VP/HR promotes or demotes eligible roles with immutable audit logging.",
              mod: "settings" as ModuleId,
              btn: "Open Access & Role Console",
            },
          ].map((wf) => (
            <div key={wf.title} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 flex flex-wrap items-center justify-between gap-3">
              <div className="space-y-1 max-w-3xl">
                <div className="font-semibold text-white">{wf.title}</div>
                <div className="text-slate-300">{wf.steps}</div>
              </div>
              <button
                onClick={() => onNavigate(wf.mod)}
                className="rounded bg-indigo-600 px-3 py-1.5 font-medium text-white hover:bg-indigo-500"
              >
                {wf.btn}
              </button>
            </div>
          ))}
        </div>
      )}

      {tab === "workforce" && (
        <div className="space-y-4">
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
            <h4 className="text-sm font-semibold text-white">How 100 Agents Operate Without Wasting Money</h4>
            <p className="text-slate-300">
              All <strong>100 specialized agents</strong> are registered in PostgreSQL/SQLite across <strong>10 departments</strong>,
              but the system does <strong>NOT</strong> run 100 continuous LLM processes. A bounded worker pool (default concurrency = <strong>5</strong>) executes tasks on demand:
            </p>
            <div className="grid grid-cols-2 gap-3 pt-2 md:grid-cols-4">
              <div className="rounded border border-slate-800 bg-slate-950 p-3"><div className="text-lg font-bold text-white">10</div><div className="text-slate-400">Always-On Capable</div></div>
              <div className="rounded border border-slate-800 bg-slate-950 p-3"><div className="text-lg font-bold text-white">25</div><div className="text-slate-400">Scheduled (Cron)</div></div>
              <div className="rounded border border-slate-800 bg-slate-950 p-3"><div className="text-lg font-bold text-white">50</div><div className="text-slate-400">On-Demand</div></div>
              <div className="rounded border border-slate-800 bg-slate-950 p-3"><div className="text-lg font-bold text-white">15</div><div className="text-slate-400">Event-Triggered</div></div>
            </div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-2">
            <h4 className="text-sm font-semibold text-white">10 Human Supervisory Seats (H01–H10)</h4>
            <p className="text-slate-300">
              Supervisory seats (H01 Founder, H02 AI Ops, H03 Sales, H04 Marketing, H05 Architect, H06 Dev Lead, H07 Data Lead, H08 Finance/Admin, H09 Customer Success, H10 HR/Quality) can be held by 1 to 10 real employees. One person (e.g., Founder H01) can hold multiple seats while hiring gradually.
            </p>
            <div className="flex gap-2 pt-1">
              <button onClick={() => onNavigate("workforce")} className="rounded bg-slate-800 px-3 py-1.5 text-white hover:bg-slate-700">Browse 100 Agents</button>
              <button onClick={() => onNavigate("settings")} className="rounded bg-slate-800 px-3 py-1.5 text-white hover:bg-slate-700">Manage Seats &amp; Delegation</button>
            </div>
          </div>
        </div>
      )}

      {tab === "governance" && (
        <div className="grid gap-4 md:grid-cols-2">
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
            <h4 className="text-sm font-semibold text-white">Mandatory Human Approval Gates (Backend-Enforced)</h4>
            <ul className="list-disc pl-5 space-y-1 text-slate-300">
              <li>External Sales Emails &amp; Outbound WhatsApp Messages</li>
              <li>Client Proposals, Quotations &amp; Pricing Discounts</li>
              <li>Social Media Publishing &amp; Ad Campaigns</li>
              <li>GST Returns, Statutory Filings, Invoices &amp; Refunds</li>
              <li>Hiring JD Publishing &amp; Employee Offer Letters (H01/H10)</li>
              <li>Production Deployments, Customer Data Exports &amp; Destructive DB Actions</li>
            </ul>
            <button onClick={() => onNavigate("approvals")} className="mt-2 rounded bg-indigo-600 px-3 py-1.5 text-white hover:bg-indigo-500">
              Open Approval Inbox
            </button>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
            <h4 className="text-sm font-semibold text-white">Monthly Budget Protection (₹50,000 Hard Cap)</h4>
            <ul className="list-disc pl-5 space-y-1 text-slate-300">
              <li><strong>₹25,000:</strong> Automated Warning Alert</li>
              <li><strong>₹35,000:</strong> Non-Essential AI Consumption Review</li>
              <li><strong>₹42,500:</strong> Explicit Founder (H01) Override Required</li>
              <li><strong>₹50,000:</strong> Absolute Backend Hard Stop (atomic reservation lock prevents parallel workers from overspending)</li>
            </ul>
            <button onClick={() => onNavigate("cost")} className="mt-2 rounded bg-slate-800 px-3 py-1.5 text-white hover:bg-slate-700">
              View Budget &amp; Cost Ledger
            </button>
          </div>
        </div>
      )}

      {tab === "operations" && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
          <h4 className="text-sm font-semibold text-white">Running Locally on Windows vs. Moving to AWS</h4>
          <p className="text-slate-300">
            Right now you can run the entire 27-module OS locally at <strong>₹0 cloud cost</strong> using SQLite + in-process queue + deterministic execution. External providers (Gemini, OpenAI, DeepSeek, n8n, WhatsApp, SMTP) remain safely disabled until you add keys to <code className="text-indigo-300">.env</code>.
          </p>
          <div className="rounded-lg border border-slate-800 bg-slate-950 p-3 font-mono text-[11px] text-slate-300 space-y-1">
            <div># Start Backend: .\.venv\Scripts\uvicorn.exe backend.main:app --host 127.0.0.1 --port 8000</div>
            <div># Start Frontend: node frontend\.next\standalone\server.js</div>
            <div># Full Training Reference Doc: docs/TRAINING_GUIDE.md</div>
          </div>
        </div>
      )}

      {tab === "plan15" && (
        <div className="space-y-4">
          <div className="rounded-xl border border-emerald-800/60 bg-slate-900/80 p-4 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h4 className="text-sm font-semibold text-white">
                  Rolling Next 15-Day Advance Operating Plan ({plan15?.window_start || "Tomorrow"} → {plan15?.window_end || "Day +15"})
                </h4>
                <p className="text-slate-400">
                  Always shifts forward dynamically from tomorrow through Day +15 using live database counts so your team always stays 15 days ahead.
                </p>
              </div>
              <button
                type="button"
                onClick={() => onNavigate("training_doc")}
                className="rounded bg-indigo-600 px-3 py-1.5 font-medium text-white hover:bg-indigo-500"
              >
                Export Full SOP &amp; Plan (.md)
              </button>
            </div>
            {plan15?.live_context && (
              <div className="grid grid-cols-2 gap-2 pt-2 md:grid-cols-6">
                <div className="rounded border border-slate-800 bg-slate-950 p-2"><div className="text-slate-400">Pending Approvals</div><div className="text-base font-bold text-amber-300">{plan15.live_context.pending_approvals}</div></div>
                <div className="rounded border border-slate-800 bg-slate-950 p-2"><div className="text-slate-400">CRM Leads</div><div className="text-base font-bold text-white">{plan15.live_context.open_leads}</div></div>
                <div className="rounded border border-slate-800 bg-slate-950 p-2"><div className="text-slate-400">Active Projects</div><div className="text-base font-bold text-white">{plan15.live_context.active_projects}</div></div>
                <div className="rounded border border-slate-800 bg-slate-950 p-2"><div className="text-slate-400">10-15d Hires Needed</div><div className="text-base font-bold text-emerald-300">{plan15.live_context.staffing_headcount_needed}</div></div>
                <div className="rounded border border-slate-800 bg-slate-950 p-2"><div className="text-slate-400">RND-008 Briefs</div><div className="text-base font-bold text-indigo-300">{plan15.live_context.research_briefs_count}</div></div>
                <div className="rounded border border-slate-800 bg-slate-950 p-2"><div className="text-slate-400">Active Logins</div><div className="text-base font-bold text-white">{plan15.live_context.active_users}</div></div>
              </div>
            )}
          </div>
          {planErr && <div className="rounded border border-rose-700 bg-rose-950/50 p-3 text-rose-200">{planErr}</div>}
          <div className="space-y-3">
            {(plan15?.blocks || []).map((blk: any) => (
              <div key={blk.window} className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-mono text-emerald-300 font-semibold">{blk.window}</span>
                    <span className="ml-2 font-semibold text-white">• {blk.phase}</span>
                    <div className="text-[11px] text-slate-400">Owner: {blk.owner}</div>
                  </div>
                  <button
                    type="button"
                    onClick={() => onNavigate(blk.target_module as ModuleId)}
                    className="rounded bg-indigo-600/80 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-indigo-500"
                  >
                    Open Module →
                  </button>
                </div>
                <ol className="list-decimal pl-5 space-y-1 text-slate-300">
                  {(blk.steps || []).map((st: string, i: number) => (
                    <li key={i}>{st}</li>
                  ))}
                </ol>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
