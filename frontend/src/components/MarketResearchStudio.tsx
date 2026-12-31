"use client";

import React, { useState } from "react";
import { apiFetch } from "@/lib/api";

interface Props {
  token: string;
  currentUser?: any;
  marketData: any;
  rndAgents: any[];
  opcItems: any[];
  onRefresh: () => Promise<void>;
  setStatusMsg: (m: string) => void;
  setErrorMsg: (m: string) => void;
}

const PRESET_TOPICS = [
  { label: "AI Voice Multi-Calling SaaS", type: "AI Voice Agent SaaS", budget: 100000 },
  { label: "Microsoft Fabric & BI Copilot", type: "Enterprise Data Software", budget: 100000 },
  { label: "WhatsApp + AI CRM for SMBs", type: "SaaS Platform", budget: 75000 },
  { label: "Astro AI Consumer App", type: "Consumer AI SaaS", budget: 100000 },
  { label: "Algo Trading Strategy Copilot", type: "FinTech AI SaaS", budget: 150000 },
  { label: "AI Companion / Spoken-English Tutor", type: "Consumer AI SaaS", budget: 120000 },
  { label: "Faceless AI Video & Reels SaaS", type: "Creator & Agency SaaS", budget: 60000 },
];

export function MarketResearchStudio({
  token,
  currentUser,
  marketData,
  rndAgents,
  opcItems,
  onRefresh,
  setStatusMsg,
  setErrorMsg,
}: Props) {
  const [subTab, setSubTab] = useState<"radar" | "agents" | "opc">("radar");
  const [topic, setTopic] = useState("");
  const [productType, setProductType] = useState("SaaS / AI Agent");
  const [targetBudget, setTargetBudget] = useState(100000);
  const [targetMarket, setTargetMarket] = useState("Global (India + USA + UK)");
  const [running, setRunning] = useState(false);

  const assigned = marketData?.assigned_agent || {};
  const reports: any[] = marketData?.saved_reports || [];
  const radarCatalog: any[] = marketData?.global_radar_catalog || [];

  const isExecutiveDecider = Boolean(
    currentUser?.is_founder ||
      (currentUser?.seats || []).includes("H01") ||
      ["admin", "vp"].includes(String(currentUser?.org_role || "").toLowerCase())
  );

  const runResearch = async (opts: { runGlobalRadar: boolean; customTopic?: string; customType?: string; customBudget?: number }) => {
    setRunning(true);
    setErrorMsg("");
    setStatusMsg("");
    try {
      const res = await apiFetch(
        "/api/v1/enterprise/market-research/run",
        {
          method: "POST",
          body: JSON.stringify({
            run_global_radar: opts.runGlobalRadar,
            topic: (opts.customTopic ?? topic).trim(),
            product_type: opts.customType ?? productType,
            target_budget_inr: Number(opts.customBudget ?? targetBudget) || 100000,
            target_market: targetMarket,
          }),
        },
        token
      );
      setStatusMsg(
        `RND-008 (${assigned.supervisor_seat_code || "H01"}) completed ${res.reports_created} global market research brief(s) and notified Executive Director.`
      );
      await onRefresh();
    } catch (err: any) {
      setErrorMsg(err.message || "Market research execution failed");
    } finally {
      setRunning(false);
    }
  };

  const handleDecision = async (reportId: string, decision: "approve_mvp_track" | "hold_monitor" | "reject") => {
    setErrorMsg("");
    setStatusMsg("");
    try {
      const res = await apiFetch(
        `/api/v1/enterprise/market-research/${reportId}/decide`,
        {
          method: "POST",
          body: JSON.stringify({
            decision,
            comment: `Executive decision (${decision}) via Command Center by ${currentUser?.full_name || "H01"}`,
          }),
        },
        token
      );
      setStatusMsg(
        decision === "approve_mvp_track"
          ? `Authorized Product Track ${res.linked_product_code} + queued H01 HITL Approval (${res.linked_approval_id})`
          : `Updated research opportunity status to: ${res.status}`
      );
      await onRefresh();
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to record Executive Director decision");
    }
  };

  return (
    <div className="space-y-4 text-xs">
      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        {[
          ["radar", "1. Global Market & Product Launch Radar (RND-008 -> H01)"],
          ["agents", `2. R&D Squad (${rndAgents.length} Agents)`],
          ["opc", `3. OPC Corporate Legal & Governance (${opcItems.length})`],
        ].map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => setSubTab(id as "radar" | "agents" | "opc")}
            className={`rounded-lg px-3 py-1.5 font-medium ${
              subTab === id ? "bg-indigo-600 text-white" : "bg-slate-900 text-slate-300 hover:bg-slate-800"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {subTab === "radar" && (
        <div className="space-y-5">
          {/* 1. Dedicated Agent Card: RND-008 -> H01 / Executive Director */}
          <div className="rounded-xl border border-indigo-700/60 bg-slate-900/80 p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="rounded bg-indigo-950 border border-indigo-700/60 px-2 py-0.5 font-mono font-semibold text-indigo-300">
                    {assigned.agent_code || "RND-008"}
                  </span>
                  <span className="rounded bg-amber-950/80 border border-amber-700/60 px-2 py-0.5 font-mono text-amber-300">
                    Supervisor: {assigned.supervisor_seat_code || "H01"} (Executive Director / Founder)
                  </span>
                  <span className="rounded bg-emerald-950/80 px-2 py-0.5 text-emerald-300">
                    {assigned.execution_type || "scheduled"} • Auto-Monitor: {assigned.schedule_enabled ? "ON" : "STANDBY"}
                  </span>
                </div>
                <h3 className="mt-1.5 text-sm font-semibold text-white">
                  {assigned.name || "Global Market & Product Research Agent"}
                </h3>
                <p className="text-slate-400">
                  Continuously analyzes global demand for AI Agents, Software &amp; SaaS products (Voice AI, Algo Trading, Astro AI, Fabric Copilots, SMB CRM), investment needed, scenario revenue &amp; growth playbooks for Executive Director decisioning.
                </p>
              </div>
              <button
                type="button"
                disabled={running}
                onClick={() => runResearch({ runGlobalRadar: true })}
                className="rounded-lg bg-emerald-600 px-3.5 py-2 font-semibold text-white hover:bg-emerald-500 disabled:opacity-60"
              >
                {running ? "Scanning Global Market..." : "Run World-Market Radar Scan (RND-008)"}
              </button>
            </div>
          </div>

          {/* 2. Research Any Product Idea / Niche */}
          <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4 space-y-3">
            <div className="font-semibold text-white">
              Analyze Custom Product / AI Agent / SaaS Idea (Investment, Revenue, Demand &amp; Growth)
            </div>
            <div className="flex flex-wrap gap-1.5">
              {PRESET_TOPICS.map((pt) => (
                <button
                  key={pt.label}
                  type="button"
                  onClick={() => {
                    setTopic(pt.label);
                    setProductType(pt.type);
                    setTargetBudget(pt.budget);
                  }}
                  className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1 text-[11px] text-slate-300 hover:border-indigo-500 hover:text-white"
                >
                  {pt.label}
                </button>
              ))}
            </div>
            <div className="grid gap-2 sm:grid-cols-4">
              <input
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="Enter product/niche (e.g. AI Voice Calling, Algo Trading, Astro AI...)"
                className="sm:col-span-2 rounded border border-slate-700 bg-slate-950 px-3 py-2 text-white"
              />
              <select
                value={productType}
                onChange={(e) => setProductType(e.target.value)}
                className="rounded border border-slate-700 bg-slate-950 px-2.5 py-2 text-white"
              >
                <option value="SaaS / AI Agent">SaaS / AI Agent</option>
                <option value="AI Voice Calling SaaS">AI Voice Calling SaaS</option>
                <option value="Enterprise B2B Software">Enterprise B2B Software</option>
                <option value="Consumer AI App">Consumer AI App</option>
                <option value="FinTech AI Tool">FinTech AI Tool</option>
              </select>
              <select
                value={targetBudget}
                onChange={(e) => setTargetBudget(Number(e.target.value))}
                className="rounded border border-slate-700 bg-slate-950 px-2.5 py-2 text-white"
              >
                <option value={50000}>Max Launch Budget: ₹50,000</option>
                <option value={100000}>Max Launch Budget: ₹1,00,000</option>
                <option value={250000}>Max Launch Budget: ₹2,50,000</option>
                <option value={500000}>Max Launch Budget: ₹5,00,000</option>
              </select>
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2">
              <input
                value={targetMarket}
                onChange={(e) => setTargetMarket(e.target.value)}
                placeholder="Target Markets (e.g. Global - India + USA + UK)"
                className="flex-1 min-w-[240px] rounded border border-slate-700 bg-slate-950 px-3 py-1.5 text-white"
              />
              <button
                type="button"
                disabled={running}
                onClick={() => runResearch({ runGlobalRadar: !topic.trim() })}
                className="rounded-lg bg-indigo-600 px-4 py-2 font-semibold text-white hover:bg-indigo-500 disabled:opacity-60"
              >
                {running ? "Analyzing..." : "Research Investment, Revenue & Growth (RND-008)"}
              </button>
            </div>
          </div>

          {/* 3. Saved RND-008 Market Briefs + Executive Director Decision Controls */}
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h4 className="text-sm font-semibold text-white">
                Executive Research Briefs &amp; Product Launch Decisions ({reports.length})
              </h4>
              <span className="text-[11px] text-slate-400">
                Planning Benchmark Intelligence (Not guaranteed revenue; H01 approval gates MVP spend)
              </span>
            </div>

            {reports.length === 0 && (
              <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-slate-400">
                No saved RND-008 reports yet. Click <strong>Run World-Market Radar Scan (RND-008)</strong> or analyze any product idea above.
              </div>
            )}

            {reports.map((rep: any) => {
              const rev = rep.revenue_scenarios || {};
              return (
                <div key={rep.report_id} className="rounded-xl border border-slate-800 bg-slate-900/75 p-4 space-y-3">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-indigo-300 font-semibold">{rep.code}</span>
                        <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] text-slate-300">{rep.product_type}</span>
                        <span
                          className={`rounded px-2 py-0.5 text-[10px] font-semibold ${
                            rep.fits_rks_budget
                              ? "bg-emerald-950/80 text-emerald-300 border border-emerald-700/50"
                              : "bg-amber-950/80 text-amber-300 border border-amber-700/50"
                          }`}
                        >
                          {rep.fits_rks_budget ? "FITS RKS BUDGET" : "HIGHER CAPITAL NEEDED"}
                        </span>
                        <span className="rounded bg-indigo-950/80 px-2 py-0.5 text-[10px] text-indigo-300">
                          Demand: {rep.demand_score}/100 • {rep.yoy_growth_pct}
                        </span>
                      </div>
                      <h5 className="mt-1 text-sm font-bold text-white">{rep.title}</h5>
                    </div>
                    <span className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1 text-[10px] uppercase font-semibold text-amber-300">
                      Status: {String(rep.decision_status || "awaiting_director_decision").replace(/_/g, " ")}
                    </span>
                  </div>

                  <p className="text-slate-300">{rep.global_market_scenario}</p>

                  <div className="grid gap-3 md:grid-cols-3">
                    <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 space-y-1">
                      <div className="font-semibold text-amber-300">Investment Required</div>
                      <div>MVP Build: ₹{Number(rep.mvp_build_cost_inr || 0).toLocaleString()}</div>
                      <div>Monthly Running: ₹{Number(rep.monthly_running_cost_inr || 0).toLocaleString()}/mo</div>
                      <div>GTM Launch: ₹{Number(rep.gtm_launch_budget_inr || 0).toLocaleString()}</div>
                      <div className="font-bold text-white pt-1">
                        Total Initial: ₹{Number(rep.total_initial_investment_inr || 0).toLocaleString()}
                      </div>
                    </div>

                    <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 space-y-1">
                      <div className="font-semibold text-emerald-300">Revenue Scenarios (Model)</div>
                      <div>Month 3 MRR: ₹{Number(rev.month_3_mrr_inr || 0).toLocaleString()}/mo</div>
                      <div>Month 6 MRR: ₹{Number(rev.month_6_mrr_inr || 0).toLocaleString()}/mo</div>
                      <div className="font-bold text-emerald-200">
                        Month 12 MRR: ₹{Number(rev.month_12_mrr_inr || 0).toLocaleString()}/mo
                      </div>
                      <div className="text-slate-400">Est. Break-even: {rev.break_even_months ?? "-"} mo • {rep.recommended_pricing}</div>
                    </div>

                    <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 space-y-1">
                      <div className="font-semibold text-indigo-300">How to Grow</div>
                      {(rep.growth_playbook || []).slice(0, 4).map((g: string, i: number) => (
                        <div key={i} className="text-slate-300">• {g}</div>
                      ))}
                    </div>
                  </div>

                  {rep.risk_and_compliance && (
                    <div className="rounded border border-amber-800/60 bg-amber-950/20 px-3 py-2 text-amber-200">
                      <strong>Risk &amp; Regulatory Gate:</strong> {rep.risk_and_compliance}
                    </div>
                  )}

                  {rep.linked_product_code && (
                    <div className="text-[11px] text-emerald-300">
                      Registered Product Track: <strong>{rep.linked_product_code}</strong> • H01 HITL Approval:{" "}
                      <span className="font-mono">{rep.linked_approval_id || "Created"}</span>
                    </div>
                  )}

                  {isExecutiveDecider && (
                    <div className="flex flex-wrap items-center gap-2 pt-1 border-t border-slate-800">
                      <span className="text-slate-400 mr-1">Executive Director (H01) Decision:</span>
                      <button
                        type="button"
                        onClick={() => handleDecision(rep.report_id, "approve_mvp_track")}
                        className="rounded bg-emerald-600 px-3 py-1.5 font-medium text-white hover:bg-emerald-500"
                      >
                        Approve MVP Product Track (Create Product + H01 HITL)
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDecision(rep.report_id, "hold_monitor")}
                        className="rounded bg-slate-800 px-3 py-1.5 text-slate-200 hover:bg-slate-700"
                      >
                        Hold &amp; Monitor
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDecision(rep.report_id, "reject")}
                        className="rounded bg-rose-800 px-3 py-1.5 text-white hover:bg-rose-700"
                      >
                        Reject
                      </button>
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* 4. Global Opportunity Radar Benchmarks */}
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-3">
            <h4 className="text-sm font-semibold text-white">
              Global SaaS &amp; AI Agent Demand Radar ({radarCatalog.length} Benchmarked Tracks)
            </h4>
            <div className="grid gap-3 md:grid-cols-2">
              {radarCatalog.map((item: any) => (
                <div key={item.code} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 space-y-1.5">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-white">{item.title}</span>
                    <span className="font-mono text-indigo-300">{item.demand_score}/100 ({item.yoy_growth_pct})</span>
                  </div>
                  <div className="text-slate-400">
                    Init Investment: ₹{Number(item.total_initial_investment_inr).toLocaleString()} • M12 Scenario: ₹
                    {Number(item.revenue_scenarios?.month_12_mrr_inr || 0).toLocaleString()}/mo
                  </div>
                  <button
                    type="button"
                    disabled={running}
                    onClick={() =>
                      runResearch({
                        runGlobalRadar: false,
                        customTopic: item.title,
                        customType: item.product_type,
                        customBudget: targetBudget,
                      })
                    }
                    className="rounded bg-slate-800 px-2.5 py-1 text-[11px] text-indigo-300 hover:bg-slate-700"
                  >
                    Generate Executive Brief via RND-008
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {subTab === "agents" && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
          <h3 className="text-sm font-semibold text-white">Research &amp; Innovation Workforce ({rndAgents.length} Agents)</h3>
          <div className="grid gap-2.5 md:grid-cols-2">
            {rndAgents.map((ag: any) => (
              <div key={ag.agent_code} className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 flex items-center justify-between">
                <div>
                  <div className="font-mono text-indigo-300">
                    {ag.agent_code} • {ag.execution_type} • Supervisor: {ag.supervisor_seat_code}
                  </div>
                  <div className="font-medium text-white">{ag.name}</div>
                  <div className="text-slate-400">Model: {ag.model_preference} • Cap: ₹{ag.monthly_budget_inr}/mo</div>
                </div>
                <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] uppercase text-emerald-300">
                  {ag.is_paused ? "paused" : ag.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {subTab === "opc" && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
          <h3 className="text-sm font-semibold text-white">OPC Corporate Structure &amp; Compliance Workstream ({opcItems.length})</h3>
          {opcItems.map((opc: any) => (
            <div key={opc.code || opc.id} className="rounded border border-slate-800 bg-slate-950/70 p-2.5 flex items-center justify-between">
              <div>
                <div className="font-semibold text-white">{opc.code} — {opc.title}</div>
                <div className="text-slate-400">{opc.description}</div>
              </div>
              <span className="rounded bg-amber-950/60 border border-amber-700/50 px-2 py-0.5 text-[10px] uppercase text-amber-300">
                {opc.status}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
