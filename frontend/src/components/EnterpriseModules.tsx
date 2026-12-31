"use client";

import React, { useState } from "react";
import { API_BASE } from "@/lib/api";

interface SharedCtx {
  token: string;
  onRefresh: () => Promise<void>;
  setStatusMsg: (m: string) => void;
  setErrorMsg: (m: string) => void;
}

async function postEnterprise(ctx: SharedCtx, path: string, body?: any, method = "POST") {
  ctx.setErrorMsg("");
  ctx.setStatusMsg("");
  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${ctx.token}` },
    body: body !== undefined ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
  await ctx.onRefresh();
  return data;
}

export function RevenueAndMissionControlPanel(
  p: SharedCtx & {
    revenueCenter: any;
    missions: any[];
    roadmap: any[];
  }
) {
  const [missionObj, setMissionObj] = useState("");
  const [missionEng, setMissionEng] = useState("ENG-01");
  const [weekFilter, setWeekFilter] = useState<number>(0);
  const [reinvestPct, setReinvestPct] = useState<number>(50);

  const a = p.revenueCenter?.actuals || {};
  const engines: any[] = p.revenueCenter?.engines || [];
  const y1 = p.revenueCenter?.year1_operating_plan || null;
  const filteredRoadmap = (p.roadmap || []).filter((r) => !weekFilter || r.week_number === weekFilter);
  const cashActual = Number(a.cash_collected_inr ?? 0);
  const angelTarget = Number(y1?.angel_readiness_threshold_inr ?? 5000000);
  const angelPct = Math.min(100, Math.round((cashActual / angelTarget) * 100));
  const simExitArrCr = reinvestPct >= 70 ? 12.0 : reinvestPct >= 50 ? 9.5 : 5.5;
  const simActiveAgents = reinvestPct >= 70 ? 100 : reinvestPct >= 50 ? 65 : 35;
  const simPods = reinvestPct >= 70 ? "5–6 Pods (35–42 Humans)" : reinvestPct >= 50 ? "4 Pods (25 Humans)" : "2–3 Pods (18 Humans)";

  return (
    <div className="space-y-5">
      {/* 50 Crore Revenue Command Center */}
      <div className="rounded-xl border border-indigo-800/60 bg-slate-900/80 p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-white">
              ₹50 Crore 12-Month Revenue Command Center (Real DB Actuals vs Ambition Target)
            </h3>
            <p className="text-[11px] text-amber-300/90">
              {p.revenueCenter?.ambition_label || "Strategic Ambition Target (Actual bookings tracked strictly separately from planning models)"}
            </p>
          </div>
          <span className="rounded bg-indigo-950 px-2.5 py-1 text-xs font-mono text-indigo-300">
            Target: ₹{Number(p.revenueCenter?.annual_target_inr ?? 500000000).toLocaleString()}
          </span>
        </div>

        {/* Strict 6-Bucket Revenue Accounting Separation */}
        <div className="grid grid-cols-2 gap-3 md:grid-cols-6 text-xs">
          <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
            <div className="text-slate-400">1. Open Pipeline</div>
            <div className="mt-1 font-bold text-white">₹{Number(a.pipeline_value_inr ?? 0).toLocaleString()}</div>
            <div className="text-[10px] text-slate-400">Weighted: ₹{Number(a.weighted_pipeline_inr ?? 0).toLocaleString()}</div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
            <div className="text-slate-400">2. Contract TCV</div>
            <div className="mt-1 font-bold text-white">₹{Number(a.signed_contract_tcv_inr ?? 0).toLocaleString()}</div>
            <div className="text-[10px] text-slate-400">Proposals: ₹{Number(a.proposal_value_inr ?? 0).toLocaleString()}</div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
            <div className="text-slate-400">3. Booked (FY1 Cap)</div>
            <div className="mt-1 font-bold text-white">₹{Number(a.booked_sales_fy1_inr ?? 0).toLocaleString()}</div>
            <div className="text-[10px] text-slate-400">Conv: {a.sales_conversion_rate_pct ?? 0}%</div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
            <div className="text-slate-400">4. Recognized Rev</div>
            <div className="mt-1 font-bold text-emerald-300">₹{Number(a.recognized_revenue_inr ?? 0).toLocaleString()}</div>
            <div className="text-[10px] text-slate-400">Margin: {a.gross_margin_pct ?? 0}%</div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
            <div className="text-slate-400">5. Cash Collected</div>
            <div className="mt-1 font-bold text-emerald-400">₹{Number(a.cash_collected_inr ?? 0).toLocaleString()}</div>
            <div className="text-[10px] text-slate-400">MRR: ₹{Number(a.recurring_mrr_inr ?? 0).toLocaleString()}</div>
          </div>
          <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3">
            <div className="text-slate-400">6. Outstanding AR</div>
            <div className="mt-1 font-bold text-amber-300">₹{Number(a.outstanding_receivables_inr ?? 0).toLocaleString()}</div>
            <div className="text-[10px] text-slate-400">Cost: ₹{Number(a.delivery_and_ops_cost_inr ?? 0).toLocaleString()}</div>
          </div>
        </div>

        {/* 3 Revenue Engines + FitNex Isolated */}
        <div className="grid gap-3 md:grid-cols-4 text-xs">
          {engines.map((e) => (
            <div key={e.code} className={`rounded-lg border p-3 ${e.is_incubated ? "border-amber-800/50 bg-amber-950/20" : "border-slate-800 bg-slate-950/60"}`}>
              <div className="flex justify-between font-semibold text-white">
                <span>{e.code}</span>
                <span className="text-indigo-300">{e.is_incubated ? "INCUBATED" : `₹${(e.annual_target_inr / 10000000).toFixed(0)} Cr Target`}</span>
              </div>
              <div className="mt-0.5 font-medium text-slate-200">{e.name}</div>
              <div className="mt-1 text-[11px] text-slate-400">
                Actual Recognized: ₹{Number(e.actual_recognized_inr ?? 0).toLocaleString()} • Signed TCV: ₹{Number(e.actual_signed_tcv_inr ?? 0).toLocaleString()}
              </div>
            </div>
          ))}
        </div>

        {/* Realistic Year-1 Operating Plan Overlay & Reinvestment Compounding */}
        {y1 && (
          <div className="rounded-lg border border-emerald-800/50 bg-slate-950/80 p-4 space-y-3 text-xs">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h4 className="font-semibold text-emerald-300">
                  {y1.plan_label}
                </h4>
                <p className="text-[11px] text-slate-400">
                  Starting Team: {y1.starting_team?.total_humans} Humans (Founder {y1.starting_team?.founder_experience_years}y @ {y1.starting_team?.founder_daily_hours} + {y1.starting_team?.leads_count} Leads + {y1.starting_team?.freshers_count} Freshers) • Preserves ₹50 Cr 3-Yr Ambition
                </p>
              </div>
              <span className="rounded bg-emerald-950 border border-emerald-700/60 px-2 py-0.5 font-mono text-[11px] text-emerald-300">
                Year-1 Base: ₹{(Number(y1.base_case_inr || 20000000) / 10000000).toFixed(1)} Cr ({y1.actual_vs_year1_base_pct ?? 0}% achieved)
              </span>
            </div>

            <div className="grid gap-2.5 md:grid-cols-4">
              <div className="rounded border border-slate-800 bg-slate-900/70 p-2.5">
                <div className="text-slate-400">Year-1 Base Target</div>
                <div className="font-bold text-white">₹1.2 Cr – ₹2.5 Cr</div>
                <div className="text-[10px] text-slate-400">2 Pods • 15–30 Active Agents</div>
              </div>
              <div className="rounded border border-slate-800 bg-slate-900/70 p-2.5">
                <div className="text-slate-400">Year-1 Stretch Target</div>
                <div className="font-bold text-indigo-300">₹3.5 Cr – ₹6.0 Cr</div>
                <div className="text-[10px] text-slate-400">UK/USA/ME Dedicated Pods</div>
              </div>
              <div className="rounded border border-slate-800 bg-slate-900/70 p-2.5">
                <div className="text-slate-400">Angel Readiness Gate</div>
                <div className="font-bold text-amber-300">₹50L Collected ({angelPct}%)</div>
                <div className="text-[10px] text-slate-400">3–5 B2B Clients @ 50%+ Margin</div>
              </div>
              <div className="rounded border border-slate-800 bg-slate-900/70 p-2.5">
                <div className="text-slate-400">3-Year TCS/HCL/IBM Path</div>
                <div className="font-bold text-emerald-300">Y1: ₹2–6Cr → Y2: ₹20Cr → Y3: ₹50Cr+</div>
                <div className="text-[10px] text-slate-400">Pod Replication + 100 AI Agents</div>
              </div>
            </div>

            <div className="rounded border border-slate-800 bg-slate-900/50 p-3 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-semibold text-white">Profit-Reinvestment Compounding Simulator (Reinvested Earnings → Pods + Agents):</span>
                <div className="flex gap-1.5">
                  {[
                    [30, "30% Reinvest"],
                    [50, "50% Reinvest"],
                    [70, "70% Max Compound"],
                  ].map(([pct, label]) => (
                    <button
                      key={pct}
                      type="button"
                      onClick={() => setReinvestPct(Number(pct))}
                      className={`rounded border px-2 py-0.5 text-[11px] ${
                        reinvestPct === Number(pct)
                          ? "border-emerald-500 bg-emerald-600/30 text-white"
                          : "border-slate-700 text-slate-300"
                      }`}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              </div>
              <div className="text-slate-300">
                At <span className="font-semibold text-emerald-300">{reinvestPct}% profit reinvestment</span>: scale from 2 starter pods to{" "}
                <span className="font-semibold text-white">{simPods}</span> supervising{" "}
                <span className="font-semibold text-indigo-300">{simActiveAgents} active AI agents</span> → projected Year-1 Exit Run-Rate:{" "}
                <span className="font-semibold text-emerald-300">~₹{simExitArrCr} Cr/yr</span> (keep AI API budget under ₹50k/mo via free/cache routing; invest profits into Delivery Leads, Sales, and Cloud).
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Durable Mission Control Tower (CEO -> Dept Director -> Specialist + TAO) */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3 text-xs">
        <div className="font-semibold text-white text-sm">
          Durable Mission Control Tower (Hierarchical Delegation + Think–Act–Observe + HITL)
        </div>
        <div className="flex flex-col gap-2 sm:flex-row">
          <select value={missionEng} onChange={(e) => setMissionEng(e.target.value)} className="rounded border border-slate-700 bg-slate-950 px-2.5 py-2">
            <option value="ENG-01">ENG-01 (Enterprise AI)</option>
            <option value="ENG-02">ENG-02 (AI Automation)</option>
            <option value="ENG-03">ENG-03 (AI Media)</option>
          </select>
          <input
            value={missionObj}
            onChange={(e) => setMissionObj(e.target.value)}
            placeholder="Launch strategic mission (e.g., Research UK Fabric enterprise buyers and draft proposal)..."
            className="flex-1 rounded border border-slate-700 bg-slate-950 px-3 py-2 text-white"
          />
          <button
            onClick={async () => {
              const r = await postEnterprise(p, "/api/v1/enterprise/missions", {
                objective: missionObj,
                revenue_engine_code: missionEng,
                require_human_approval: true,
              });
              setMissionObj("");
              p.setStatusMsg(`Mission ${r.mission_code} executed (${r.status}) via ${r.lead_department_code}`);
            }}
            className="rounded bg-indigo-600 px-4 py-2 font-medium text-white hover:bg-indigo-500"
          >
            Launch Mission
          </button>
        </div>
        <div className="space-y-2">
          {(p.missions || []).slice(0, 5).map((m) => (
            <div key={m.id} className="rounded border border-slate-800 bg-slate-950/60 p-3 flex flex-wrap items-center justify-between gap-2">
              <div>
                <span className="font-mono text-indigo-400">{m.mission_code}</span> ({m.lead_department_code}) — <span className="text-white">{m.objective}</span>
                <div className="text-slate-400">
                  Agents: {(m.assigned_agents || []).join(", ")} • Spent: ₹{m.spent_inr} • Steps: {(m.steps || []).length}
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="uppercase text-amber-300 font-semibold">{m.status}</span>
                {m.status === "AWAITING_APPROVAL" && (
                  <>
                    <button
                      onClick={() => postEnterprise(p, `/api/v1/enterprise/missions/${m.id}/decide`, { action: "approve", notes: "Founder approved" })}
                      className="rounded bg-emerald-600 px-2 py-1 text-white"
                    >
                      Approve
                    </button>
                    <button
                      onClick={() => postEnterprise(p, `/api/v1/enterprise/missions/${m.id}/decide`, { action: "revise", notes: "Needs deeper scope" })}
                      className="rounded bg-amber-700 px-2 py-1 text-white"
                    >
                      Revise
                    </button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* 30-Day Execution Control Tower */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="font-semibold text-white text-sm">30-Day Execution Control Tower (Weeks 1–4 Milestones)</div>
          <div className="flex gap-1.5">
            {[0, 1, 2, 3, 4].map((wk) => (
              <button
                key={wk}
                onClick={() => setWeekFilter(wk)}
                className={`rounded px-2.5 py-1 ${weekFilter === wk ? "bg-indigo-600 text-white" : "bg-slate-800 text-slate-300"}`}
              >
                {wk === 0 ? "All Weeks" : `Week ${wk}`}
              </button>
            ))}
          </div>
        </div>
        <div className="space-y-1.5">
          {filteredRoadmap.map((rm) => (
            <div key={rm.id} className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-800 bg-slate-950/60 p-2.5">
              <div>
                <span className="font-mono text-indigo-400">W{rm.week_number} • {rm.code}</span> [{rm.owner_seat_code}/{rm.assigned_agent_code}] —{" "}
                <span className="text-white">{rm.title}</span>
                {rm.evidence_summary && <div className="text-[11px] text-slate-400">Evidence: {rm.evidence_summary}</div>}
              </div>
              <div className="flex items-center gap-2">
                <span className={`uppercase font-semibold ${rm.status === "completed" ? "text-emerald-400" : "text-amber-300"}`}>{rm.status}</span>
                {rm.status !== "completed" && (
                  <button
                    onClick={() =>
                      postEnterprise(
                        p,
                        `/api/v1/enterprise/execution-plan/${rm.id}`,
                        { status: "completed", evidence_summary: "Verified in Command Center" },
                        "PATCH"
                      )
                    }
                    className="rounded bg-emerald-700/80 px-2 py-1 text-[11px] text-white hover:bg-emerald-600"
                  >
                    Mark Done
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function EnterpriseSalesOffersAndContractsPanel(
  p: SharedCtx & {
    offers: any[];
    contracts: any[];
  }
) {
  const [ctrForm, setCtrForm] = useState({
    title: "Enterprise AI Implementation Agreement",
    revenue_engine_code: "ENG-01",
    geography: "India",
    contract_value_inr: "5000000",
    term_months: "12",
  });

  return (
    <div className="space-y-4 text-xs">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
        <div className="font-semibold text-white">5 Productized Enterprise Service Offers (Configurable Planning Bands)</div>
        <div className="grid gap-2 md:grid-cols-2">
          {(p.offers || []).filter((o) => o.code.startsWith("OFFER-")).map((of) => (
            <div key={of.code} className="rounded border border-slate-800 bg-slate-950/60 p-3 space-y-1">
              <div className="flex justify-between font-semibold text-white">
                <span>{of.code}: {of.name}</span>
                <span className="text-indigo-300">₹{of.metadata?.planning_band_inr || Number(of.base_price_inr).toLocaleString()}</span>
              </div>
              <div className="text-slate-400">{of.description}</div>
              {of.metadata?.estimated_gross_margin_pct && (
                <div className="text-[11px] text-emerald-300">
                  Target Margin: {of.metadata.estimated_gross_margin_pct}% • Effort: {of.metadata.estimated_effort_hours}h • {of.metadata.approval_requirement}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
        <div className="font-semibold text-white">Client Contracts (Multi-Year FY1 Proration + Mandatory H01 HITL Gate)</div>
        <div className="grid gap-2 sm:grid-cols-5">
          <input value={ctrForm.title} onChange={(e) => setCtrForm({ ...ctrForm, title: e.target.value })} placeholder="Contract Title" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
          <select value={ctrForm.revenue_engine_code} onChange={(e) => setCtrForm({ ...ctrForm, revenue_engine_code: e.target.value })} className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5">
            <option value="ENG-01">ENG-01 (AI & Data)</option><option value="ENG-02">ENG-02 (Automation)</option><option value="ENG-03">ENG-03 (AI Media)</option>
          </select>
          <select value={ctrForm.geography} onChange={(e) => setCtrForm({ ...ctrForm, geography: e.target.value })} className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5">
            <option value="India">India</option><option value="USA">USA</option><option value="UK">UK</option><option value="Middle East">Middle East</option>
          </select>
          <input value={ctrForm.contract_value_inr} onChange={(e) => setCtrForm({ ...ctrForm, contract_value_inr: e.target.value })} placeholder="TCV INR" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
          <input value={ctrForm.term_months} onChange={(e) => setCtrForm({ ...ctrForm, term_months: e.target.value })} placeholder="Months (12-36)" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
        </div>
        <button
          onClick={async () => {
            const r = await postEnterprise(p, "/api/v1/revenue/contracts", {
              ...ctrForm,
              contract_value_inr: Number(ctrForm.contract_value_inr),
              term_months: Number(ctrForm.term_months),
            });
            p.setStatusMsg(`Contract ${r.contract_number} created (FY1 Cap ₹${Number(r.first_year_recognized_cap_inr).toLocaleString()}) — Pending H01 Approval`);
          }}
          className="rounded bg-indigo-600 px-3 py-1.5 text-white"
        >
          Create Contract Draft (HITL Gate)
        </button>
        {(p.contracts || []).map((c) => (
          <div key={c.id} className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-800 bg-slate-950/60 p-2.5">
            <div>
              <span className="font-mono text-indigo-400">{c.contract_number}</span> ({c.geography}) — {c.title} • TCV: ₹{Number(c.contract_value_inr).toLocaleString()} (FY1 Cap: ₹{Number(c.first_year_recognized_cap_inr).toLocaleString()})
            </div>
            <div className="flex items-center gap-2">
              <span className="uppercase text-amber-300">{c.status}</span>
              {c.status === "pending_approval" && c.approval_id && (
                <button
                  onClick={async () => {
                    try {
                      await postEnterprise(p, `/api/v1/revenue/contracts/${c.id}/execute-sign?approval_id=${c.approval_id}`);
                    } catch (e: any) {
                      p.setErrorMsg(e.message);
                    }
                  }}
                  className="text-emerald-400 hover:underline"
                >
                  Execute Signed Contract
                </button>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function DeliveryMilestonesAndCustomerSuccessPanel(
  p: SharedCtx & {
    mode: "delivery" | "support";
    projects: any[];
    customers: any[];
    customerHealth: any[];
  }
) {
  const [msForm, setMsForm] = useState({ project_id: "", title: "UAT & QA Sign-Off", budget_inr: "150000" });
  const [csForm, setCsForm] = useState({ customer_id: "", health_score: "90", sla_status: "green", active_subscription_mrr_inr: "200000" });

  if (p.mode === "delivery") {
    const firstProjId = msForm.project_id || p.projects[0]?.id || "";
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs space-y-2">
        <div className="font-semibold text-white">Delivery Milestones, Change Requests &amp; Customer Acceptance</div>
        <div className="grid gap-2 sm:grid-cols-3">
          <select value={firstProjId} onChange={(e) => setMsForm({ ...msForm, project_id: e.target.value })} className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5">
            {(p.projects || []).map((pr) => (
              <option key={pr.id} value={pr.id}>{pr.name} ({pr.department_code})</option>
            ))}
          </select>
          <input value={msForm.title} onChange={(e) => setMsForm({ ...msForm, title: e.target.value })} placeholder="Milestone / Change Request Title" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
          <input value={msForm.budget_inr} onChange={(e) => setMsForm({ ...msForm, budget_inr: e.target.value })} placeholder="Budget INR" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
        </div>
        <button
          disabled={!firstProjId}
          onClick={() => postEnterprise(p, `/api/v1/enterprise/projects/${firstProjId}/milestones`, { title: msForm.title, budget_inr: Number(msForm.budget_inr) })}
          className="rounded bg-indigo-600 px-3 py-1.5 text-white disabled:opacity-50"
        >
          Add Delivery Milestone
        </button>
      </div>
    );
  }

  const firstCustId = csForm.customer_id || p.customers[0]?.id || "";
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs space-y-3">
      <div className="font-semibold text-white">Customer Success, SLA Health &amp; Recurring Subscriptions (MRR)</div>
      <div className="grid gap-2 sm:grid-cols-4">
        <select value={firstCustId} onChange={(e) => setCsForm({ ...csForm, customer_id: e.target.value })} className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5">
          {(p.customers || []).map((c) => (
            <option key={c.id} value={c.id}>{c.company_name}</option>
          ))}
        </select>
        <input value={csForm.health_score} onChange={(e) => setCsForm({ ...csForm, health_score: e.target.value })} placeholder="Health Score 0-100" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
        <select value={csForm.sla_status} onChange={(e) => setCsForm({ ...csForm, sla_status: e.target.value })} className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5">
          <option value="green">SLA Green</option><option value="amber">SLA Amber</option><option value="red">SLA Red</option>
        </select>
        <input value={csForm.active_subscription_mrr_inr} onChange={(e) => setCsForm({ ...csForm, active_subscription_mrr_inr: e.target.value })} placeholder="Verified MRR INR" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
      </div>
      <button
        disabled={!firstCustId}
        onClick={() =>
          postEnterprise(p, "/api/v1/enterprise/customer-success", {
            customer_id: firstCustId,
            health_score: Number(csForm.health_score),
            sla_status: csForm.sla_status,
            active_subscription_mrr_inr: Number(csForm.active_subscription_mrr_inr),
          })
        }
        className="rounded bg-indigo-600 px-3 py-1.5 text-white disabled:opacity-50"
      >
        Record Account Health &amp; MRR
      </button>
      {(p.customerHealth || []).map((h) => (
        <div key={h.id} className="rounded border border-slate-800 bg-slate-950/60 p-2 flex justify-between">
          <span>Engine {h.revenue_engine_code} • Health {h.health_score}/100 • SLA: {h.sla_status.toUpperCase()}</span>
          <span className="text-emerald-300">MRR: ₹{Number(h.active_subscription_mrr_inr).toLocaleString()}</span>
        </div>
      ))}
    </div>
  );
}

export function FourLayerMemoryAndSkillsPanel(
  p: SharedCtx & {
    mode: "memory" | "workforce_perf";
    memoryEntries: any[];
    skills: any[];
    performance: any[];
  }
) {
  const [memForm, setMemForm] = useState({ title: "", raw_text: "", layer: "L3_KNOWLEDGE", partition: "decisions", access_scope: "internal", confidence_score: 0.7 });
  const [signalForm, setSignalForm] = useState({ title: "", summary: "", url: "" });
  const [skillDomainFilter, setSkillDomainFilter] = useState<string>("all");
  const [importForm, setImportForm] = useState({ code: "", domain: "marketing", markdown_content: "" });

  if (p.mode === "memory") {
    return (
      <div className="space-y-4 text-xs">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
          <div className="font-semibold text-white">4-Layer Company Memory &amp; Confidence-Scored Learnings (L1–L4)</div>
          <div className="grid gap-2 sm:grid-cols-3">
            <input value={memForm.title} onChange={(e) => setMemForm({ ...memForm, title: e.target.value })} placeholder="Memory / Learning Title" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <select value={memForm.layer} onChange={(e) => setMemForm({ ...memForm, layer: e.target.value })} className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5">
              <option value="L1_SESSION">L1_SESSION</option><option value="L2_ARCHIVE">L2_ARCHIVE</option><option value="L3_KNOWLEDGE">L3_KNOWLEDGE</option><option value="L4_PREFERENCE">L4_PREFERENCE</option>
            </select>
            <select value={memForm.access_scope} onChange={(e) => setMemForm({ ...memForm, access_scope: e.target.value })} className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5">
              <option value="internal">Internal</option><option value="founder_only">Founder Only</option><option value="project_scoped">Project Scoped</option>
            </select>
          </div>
          <textarea value={memForm.raw_text} onChange={(e) => setMemForm({ ...memForm, raw_text: e.target.value })} placeholder="Memory content (auto-deduplicated, versioned, secret-redacted)..." className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" rows={2} />
          <button onClick={() => postEnterprise(p, "/api/v1/enterprise/memory", memForm).catch((e) => p.setErrorMsg(e.message))} className="rounded bg-indigo-600 px-3 py-1.5 text-white">Store Versioned Memory</button>
          <div className="space-y-1.5">
            {(p.memoryEntries || []).slice(0, 12).map((m) => (
              <div key={m.id} className="rounded border border-slate-800 bg-slate-950/60 p-2 flex flex-wrap items-start justify-between gap-2">
                <div className="space-y-0.5 flex-1 min-w-[220px]">
                  <div className="font-mono text-indigo-300">
                    [{m.layer} / {m.partition}] v{m.version} • {m.title} • Conf: {Math.round((m.confidence_score ?? 0.7) * 100)}%
                    {m.ceo_boosted && <span className="ml-2 rounded bg-emerald-900/60 px-1.5 py-0.5 text-[10px] text-emerald-300">CEO Boosted</span>}
                  </div>
                  <div className="text-slate-300">{m.summary}</div>
                </div>
                <div className="flex gap-1.5">
                  <button
                    type="button"
                    onClick={() => postEnterprise(p, `/api/v1/enterprise/memory/${m.id}/learning`, { action: "boost" }).then(() => p.setStatusMsg(`Boosted confidence for "${m.title}"`)).catch((e) => p.setErrorMsg(e.message))}
                    className="rounded border border-emerald-700/60 bg-emerald-950/50 px-2 py-1 text-[11px] text-emerald-300"
                  >
                    Boost +20%
                  </button>
                  <button
                    type="button"
                    onClick={() => postEnterprise(p, `/api/v1/enterprise/memory/${m.id}/learning`, { action: "dismiss" }).then(() => p.setStatusMsg(`Dismissed "${m.title}"`)).catch((e) => p.setErrorMsg(e.message))}
                    className="rounded border border-rose-700/60 bg-rose-950/50 px-2 py-1 text-[11px] text-rose-300"
                  >
                    Dismiss
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
          <div className="font-semibold text-white">₹0 Deterministic Market Signal Pre-Filter (Wakes Paid Agents Only for Qualified Matches)</div>
          <div className="grid gap-2 sm:grid-cols-3">
            <input value={signalForm.title} onChange={(e) => setSignalForm({ ...signalForm, title: e.target.value })} placeholder="Signal Headline (e.g., Enterprise seeking Microsoft Fabric Migration)" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <input value={signalForm.summary} onChange={(e) => setSignalForm({ ...signalForm, summary: e.target.value })} placeholder="Short summary / RFP keywords" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <input value={signalForm.url} onChange={(e) => setSignalForm({ ...signalForm, url: e.target.value })} placeholder="Optional public HTTPS URL" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
          </div>
          <button
            type="button"
            onClick={() =>
              postEnterprise(p, "/api/v1/enterprise/signals/prefilter", { signals: [signalForm], min_score: 0.3, store_qualified: true })
                .then((res) => p.setStatusMsg(`₹0 Pre-Filter: ${res.qualified_count} qualified, ${res.skipped_count} filtered out`))
                .catch((e) => p.setErrorMsg(e.message))
            }
            className="rounded bg-indigo-600 px-3 py-1.5 text-white"
          >
            Run ₹0 Signal Pre-Filter
          </button>
        </div>
      </div>
    );
  }

  const allSkills = p.skills || [];
  const domains = Array.from(new Set(allSkills.map((s) => s.domain))).sort();
  const visibleSkills = skillDomainFilter === "all" ? allSkills : allSkills.filter((s) => s.domain === skillDomainFilter);

  return (
    <div className="space-y-4 text-xs">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="font-semibold text-white">Reusable Enterprise Skill &amp; Tool Registry ({visibleSkills.length} / {allSkills.length})</div>
          <div className="flex flex-wrap gap-1.5">
            <button type="button" onClick={() => setSkillDomainFilter("all")} className={`rounded px-2 py-0.5 text-[11px] border ${skillDomainFilter === "all" ? "border-indigo-500 bg-indigo-600/30 text-white" : "border-slate-700 text-slate-300"}`}>All</button>
            {domains.map((d) => (
              <button key={d} type="button" onClick={() => setSkillDomainFilter(d)} className={`rounded px-2 py-0.5 text-[11px] border ${skillDomainFilter === d ? "border-indigo-500 bg-indigo-600/30 text-white" : "border-slate-700 text-slate-300"}`}>{d}</button>
            ))}
          </div>
        </div>
        <div className="grid gap-2 sm:grid-cols-3">
          {visibleSkills.map((s) => (
            <div key={s.code} className="rounded border border-slate-800 bg-slate-950/60 p-2.5">
              <div className="font-semibold text-white">{s.code} ({s.domain})</div>
              <div className="text-slate-300">{s.name}</div>
              <div className="mt-1 text-[11px] text-slate-400">Risk: {s.risk_tier} • HITL: {s.requires_approval ? "Required" : "Auto"}</div>
            </div>
          ))}
        </div>
        <div className="border-t border-slate-800 pt-3 space-y-2">
          <div className="font-semibold text-indigo-300">Import Portable SKILL.md Playbook (Sandboxed — Shell Commands Auto-Stripped)</div>
          <div className="grid gap-2 sm:grid-cols-2">
            <input value={importForm.code} onChange={(e) => setImportForm({ ...importForm, code: e.target.value })} placeholder="Optional Skill Code (e.g., SKL-MKT-WEBINAR)" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
            <select value={importForm.domain} onChange={(e) => setImportForm({ ...importForm, domain: e.target.value })} className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5">
              <option value="marketing">marketing</option><option value="crm">crm</option><option value="research">research</option><option value="data_analysis">data_analysis</option><option value="coding">coding</option><option value="qa">qa</option>
            </select>
          </div>
          <textarea value={importForm.markdown_content} onChange={(e) => setImportForm({ ...importForm, markdown_content: e.target.value })} placeholder="Paste vetted SKILL.md frontmatter + playbook guidelines..." rows={3} className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
          <button
            type="button"
            onClick={() =>
              postEnterprise(p, "/api/v1/enterprise/skills/import-markdown", {
                markdown_content: importForm.markdown_content,
                code: importForm.code || null,
                domain: importForm.domain,
              })
                .then((res) => {
                  p.setStatusMsg(`Imported ${res.code} cleanly into sandboxed registry & L3 memory`);
                  setImportForm({ code: "", domain: "marketing", markdown_content: "" });
                })
                .catch((e) => p.setErrorMsg(e.message || "Failed to import SKILL.md"))
            }
            className="rounded bg-indigo-600 px-3 py-1.5 text-white"
          >
            Sanitize &amp; Import SKILL.md
          </button>
        </div>
      </div>
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
        <div className="font-semibold text-white">Measured Agent Performance (Persisted Runs &amp; Steps — Zero Synthetic Scores)</div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-slate-400 border-b border-slate-800">
              <tr><th className="p-2">Agent</th><th className="p-2">Assigned</th><th className="p-2">Done</th><th className="p-2">Failed</th><th className="p-2">Success %</th><th className="p-2">Avg ms</th><th className="p-2">Cost ₹</th><th className="p-2">Rejections %</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-800/60">
              {(p.performance || []).slice(0, 15).map((pm) => (
                <tr key={pm.agent_code}>
                  <td className="p-2 font-mono text-indigo-300">{pm.agent_code}</td>
                  <td className="p-2">{pm.assigned_tasks}</td>
                  <td className="p-2 text-emerald-300">{pm.completed_tasks}</td>
                  <td className="p-2 text-rose-300">{pm.failed_tasks}</td>
                  <td className="p-2">{pm.success_rate_pct}%</td>
                  <td className="p-2">{pm.avg_execution_ms}</td>
                  <td className="p-2">₹{pm.total_cost_inr}</td>
                  <td className="p-2">{pm.human_rejection_rate_pct}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
