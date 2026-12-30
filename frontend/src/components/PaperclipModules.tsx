"use client";

import React, { useState } from "react";
import { API_BASE } from "@/lib/api";

interface SharedCtx {
  token: string;
  onRefresh: () => Promise<void>;
  setStatusMsg: (m: string) => void;
  setErrorMsg: (m: string) => void;
}

async function paperclipReq(ctx: SharedCtx, path: string, body?: any, method = "POST") {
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

export function AgentChatAndReviewsPanel(
  p: SharedCtx & {
    mode: "chat" | "reviews";
    threads?: any[];
    reviews?: any[];
    proposals?: any[];
  }
) {
  const [agentCode, setAgentCode] = useState("SAL-011");
  const [chatTitle, setChatTitle] = useState("Enterprise Q1 Strategy Thread");
  const [selectedThread, setSelectedThread] = useState<string>("");
  const [chatMsg, setChatMsg] = useState("");
  const [messages, setMessages] = useState<any[]>([]);
  const [reviewForm, setReviewForm] = useState({
    target_type: "proposal",
    target_id: "",
    section_anchor: "pricing_and_scope",
    comment: "",
  });

  const loadMsgs = async (tid: string) => {
    setSelectedThread(tid);
    const res = await fetch(`${API_BASE}/api/v1/paperclip/chats/${tid}/messages`, {
      headers: { Authorization: `Bearer ${p.token}` },
    });
    const data = await res.json().catch(() => ({}));
    setMessages(data.messages || []);
  };

  if (p.mode === "reviews") {
    const firstTarget = reviewForm.target_id || (p.proposals?.[0]?.id ?? "general-doc");
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs space-y-3">
        <div className="font-semibold text-white">Anchored Document Reviews (Proposals / Quotations / Profiles)</div>
        <div className="grid gap-2 sm:grid-cols-3">
          <select
            value={reviewForm.target_type}
            onChange={(e) => setReviewForm({ ...reviewForm, target_type: e.target.value })}
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          >
            <option value="proposal">Proposal</option>
            <option value="quotation">Quotation</option>
            <option value="company_profile">Company Profile</option>
          </select>
          <input
            value={reviewForm.section_anchor}
            onChange={(e) => setReviewForm({ ...reviewForm, section_anchor: e.target.value })}
            placeholder="Section Anchor (e.g. pricing)"
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          />
          <input
            value={reviewForm.comment}
            onChange={(e) => setReviewForm({ ...reviewForm, comment: e.target.value })}
            placeholder="Inline feedback..."
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          />
        </div>
        <button
          onClick={async () => {
            try {
              await paperclipReq(p, "/api/v1/paperclip/reviews", { ...reviewForm, target_id: firstTarget });
              setReviewForm({ ...reviewForm, comment: "" });
              p.setStatusMsg("Anchored review comment saved.");
            } catch (e: any) {
              p.setErrorMsg(e.message);
            }
          }}
          className="rounded bg-indigo-600 px-3 py-1.5 text-white hover:bg-indigo-500"
        >
          Add Anchored Feedback
        </button>
        <div className="space-y-1.5">
          {(p.reviews || []).map((r) => (
            <div key={r.id} className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-800 bg-slate-950/70 p-2">
              <div>
                <span className="font-mono text-indigo-300">[{r.target_type}:{r.section_anchor}]</span> {r.comment} ({r.author_seat_code})
              </div>
              <div className="flex items-center gap-2">
                <span className="uppercase text-amber-300">{r.status}</span>
                {r.status === "open" && (
                  <button
                    onClick={() => paperclipReq(p, `/api/v1/paperclip/reviews/${r.id}/resolve`).catch((e: any) => p.setErrorMsg(e.message))}
                    className="rounded bg-emerald-700 px-2 py-0.5 text-white"
                  >
                    Resolve
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="rounded-xl border border-indigo-800/50 bg-slate-900/70 p-5 text-xs space-y-3">
      <div className="font-semibold text-white">Interactive Agent Chat & One-Click Mission Hand-off</div>
      <div className="grid gap-2 sm:grid-cols-3">
        <input value={agentCode} onChange={(e) => setAgentCode(e.target.value)} placeholder="Agent Code (e.g. SAL-011)" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
        <input value={chatTitle} onChange={(e) => setChatTitle(e.target.value)} placeholder="Thread Title" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
        <button
          onClick={async () => {
            try {
              const d = await paperclipReq(p, "/api/v1/paperclip/chats", { agent_code: agentCode, title: chatTitle });
              await loadMsgs(d.id);
              p.setStatusMsg(`Started chat with ${d.agent_code}`);
            } catch (e: any) {
              p.setErrorMsg(e.message);
            }
          }}
          className="rounded bg-indigo-600 px-3 py-1.5 text-white hover:bg-indigo-500"
        >
          New Agent Chat
        </button>
      </div>
      <div className="flex flex-wrap gap-2">
        {(p.threads || []).slice(0, 6).map((t) => (
          <button
            key={t.id}
            onClick={() => loadMsgs(t.id)}
            className={`rounded border px-2.5 py-1 ${selectedThread === t.id ? "border-indigo-400 bg-indigo-950 text-white" : "border-slate-700 bg-slate-950 text-slate-300"}`}
          >
            {t.agent_code}: {t.title}
          </button>
        ))}
      </div>
      {selectedThread && (
        <div className="space-y-2 rounded border border-slate-800 bg-slate-950 p-3">
          <div className="max-h-40 overflow-y-auto space-y-1.5">
            {messages.map((m) => (
              <div key={m.id} className="text-slate-200">
                <span className="font-mono text-indigo-400">[{m.sender_id}]</span> {m.body}
              </div>
            ))}
          </div>
          <div className="flex flex-wrap gap-2">
            <input value={chatMsg} onChange={(e) => setChatMsg(e.target.value)} placeholder="Ask agent or refine plan..." className="flex-1 rounded border border-slate-700 bg-slate-900 px-2 py-1.5" />
            <button
              onClick={async () => {
                try {
                  await paperclipReq(p, `/api/v1/paperclip/chats/${selectedThread}/messages`, { message: chatMsg });
                  setChatMsg("");
                  await loadMsgs(selectedThread);
                } catch (e: any) {
                  p.setErrorMsg(e.message);
                }
              }}
              className="rounded bg-indigo-600 px-3 py-1.5 text-white"
            >
              Send
            </button>
            <button
              onClick={async () => {
                try {
                  const res = await paperclipReq(p, `/api/v1/paperclip/chats/${selectedThread}/handoff`);
                  p.setStatusMsg(`Handed off to Mission ${res.mission_code} (${res.status})`);
                  await loadMsgs(selectedThread);
                } catch (e: any) {
                  p.setErrorMsg(e.message);
                }
              }}
              className="rounded bg-emerald-700 px-3 py-1.5 text-white"
            >
              Hand off to Mission
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export function EvalKernelAndToolGatewayPanel(
  p: SharedCtx & {
    evalSuites: any[];
    evalRuns: any[];
    gatewayRules: any[];
  }
) {
  const [gwForm, setGwForm] = useState({ agent_code: "SAL-009", tool_name: "external_email_send", policy: "ask_first", notes: "" });

  return (
    <div className="grid gap-4 md:grid-cols-2 text-xs">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
        <div className="font-semibold text-white">Agent Eval Kernel ({p.evalSuites.length} Suites • {p.evalRuns.length} Runs)</div>
        {p.evalSuites.map((s) => (
          <div key={s.id} className="flex items-center justify-between rounded border border-slate-800 bg-slate-950 p-2">
            <div>
              <span className="font-mono text-indigo-300">{s.code}</span> ({s.agent_code}) — {s.name} [{s.case_count} cases]
            </div>
            <button
              onClick={async () => {
                try {
                  const r = await paperclipReq(p, `/api/v1/paperclip/evals/suites/${s.id}/run`);
                  p.setStatusMsg(`Eval ${s.code} v${r.agent_version}: ${r.pass_rate_pct}% (${r.passed ? "PASSED" : "FAILED"})`);
                } catch (e: any) {
                  p.setErrorMsg(e.message);
                }
              }}
              className="rounded bg-indigo-600 px-2.5 py-1 text-white"
            >
              Run Eval
            </button>
          </div>
        ))}
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
        <div className="font-semibold text-white">Tool Gateway Rules (Allowed / Ask First / Off)</div>
        <div className="grid grid-cols-3 gap-2">
          <input value={gwForm.agent_code} onChange={(e) => setGwForm({ ...gwForm, agent_code: e.target.value })} placeholder="Agent (* or ID)" className="rounded border border-slate-700 bg-slate-950 px-2 py-1" />
          <input value={gwForm.tool_name} onChange={(e) => setGwForm({ ...gwForm, tool_name: e.target.value })} placeholder="Tool/Skill Name" className="rounded border border-slate-700 bg-slate-950 px-2 py-1" />
          <select value={gwForm.policy} onChange={(e) => setGwForm({ ...gwForm, policy: e.target.value })} className="rounded border border-slate-700 bg-slate-950 px-2 py-1">
            <option value="allowed">Allowed</option>
            <option value="ask_first">Ask First (HITL)</option>
            <option value="off">Off (Blocked)</option>
          </select>
        </div>
        <button
          onClick={() => paperclipReq(p, "/api/v1/paperclip/tool-gateway", gwForm, "PUT").catch((e: any) => p.setErrorMsg(e.message))}
          className="rounded bg-amber-700 px-3 py-1 text-white"
        >
          Save Gateway Rule
        </button>
        <div className="space-y-1">
          {p.gatewayRules.map((g) => (
            <div key={g.id} className="flex justify-between border-b border-slate-800 py-1">
              <span><span className="font-mono text-indigo-300">{g.agent_code}</span> → {g.tool_name}</span>
              <span className="uppercase text-amber-300">{g.policy}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export function CliHarnessWorktreePanel(p: SharedCtx & { cliJobs: any[] }) {
  const [form, setForm] = useState({ agent_code: "DEV-005", harness_type: "git_diff_review", branch_name: "feature/stage-qa", objective: "Verify isolated diff & worktree readiness" });

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 text-xs space-y-3">
      <div className="font-semibold text-white">CLI Coding Harness & Isolated Git Worktrees (DEV Safe Sandbox)</div>
      <div className="grid gap-2 sm:grid-cols-4">
        <input value={form.agent_code} onChange={(e) => setForm({ ...form, agent_code: e.target.value })} placeholder="Agent (DEV-005)" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
        <select value={form.harness_type} onChange={(e) => setForm({ ...form, harness_type: e.target.value })} className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5">
          <option value="git_diff_review">Git Diff Review (Local Safe)</option>
          <option value="pytest_verifier">Pytest Verifier</option>
          <option value="tsc_verifier">TypeScript Verifier</option>
          <option value="gemini_cli">Gemini CLI Harness</option>
          <option value="claude_code">Claude Code Harness</option>
          <option value="codex">OpenAI Codex Harness</option>
        </select>
        <input value={form.branch_name} onChange={(e) => setForm({ ...form, branch_name: e.target.value })} placeholder="Branch Name" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
        <button
          onClick={async () => {
            try {
              const r = await paperclipReq(p, "/api/v1/paperclip/cli-harness/run", form);
              p.setStatusMsg(`CLI Harness (${r.branch_name}): ${r.status}`);
            } catch (e: any) {
              p.setErrorMsg(e.message);
            }
          }}
          className="rounded bg-indigo-600 px-3 py-1.5 text-white"
        >
          Run Sandboxed Harness
        </button>
      </div>
      {p.cliJobs.map((j) => (
        <div key={j.id} className="rounded border border-slate-800 bg-slate-950 p-2">
          <div className="font-semibold text-white">{j.agent_code} • {j.harness_type} • {j.branch_name} → <span className="text-amber-300">{j.status}</span></div>
          {j.output_excerpt && <pre className="mt-1 overflow-x-auto text-[11px] text-slate-400">{j.output_excerpt}</pre>}
        </div>
      ))}
    </div>
  );
}

export function AtomicTaskCheckoutPanel(p: SharedCtx & { tasks: any[] }) {
  const [wakeForm, setWakeForm] = useState({ agent_code: "SAL-002", coalesce_key: "lead-sweep-daily", objective: "Discover qualified global AI leads", is_private: false });

  return (
    <div className="space-y-4 text-xs">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
        <div className="font-semibold text-white">Coalesced Agent Wakeup & Private Task Scope</div>
        <div className="grid gap-2 sm:grid-cols-4">
          <input value={wakeForm.agent_code} onChange={(e) => setWakeForm({ ...wakeForm, agent_code: e.target.value })} placeholder="Agent Code" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
          <input value={wakeForm.coalesce_key} onChange={(e) => setWakeForm({ ...wakeForm, coalesce_key: e.target.value })} placeholder="Coalesce Key" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
          <input value={wakeForm.objective} onChange={(e) => setWakeForm({ ...wakeForm, objective: e.target.value })} placeholder="Objective" className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5" />
          <label className="flex items-center gap-2 text-slate-300">
            <input type="checkbox" checked={wakeForm.is_private} onChange={(e) => setWakeForm({ ...wakeForm, is_private: e.target.checked })} />
            Private Task
          </label>
        </div>
        <button
          onClick={async () => {
            try {
              const r = await paperclipReq(p, "/api/v1/paperclip/wakeups/coalesce", wakeForm);
              p.setStatusMsg(r.coalesced ? `Coalesced into active task ${r.task_id}` : `Created queued task ${r.task_id}`);
            } catch (e: any) {
              p.setErrorMsg(e.message);
            }
          }}
          className="rounded bg-indigo-600 px-3 py-1.5 text-white"
        >
          Trigger Coalesced Wakeup
        </button>
      </div>
      <div className="space-y-2">
        {p.tasks.map((t) => (
          <div key={t.id} className="rounded border border-slate-800 bg-slate-900/60 p-3 flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="font-semibold text-white">{t.title} {t.is_private && <span className="ml-1 rounded bg-rose-900/60 px-1.5 py-0.5 text-[10px] text-rose-200">PRIVATE</span>}</div>
              <div className="text-slate-400">Status: {t.status} • Worker Lock: {t.checkout_worker_id || "unlocked"}</div>
            </div>
            {!t.checkout_run_id && !["completed", "cancelled"].includes(t.status) && (
              <button
                onClick={() => paperclipReq(p, `/api/v1/paperclip/tasks/${t.id}/checkout`, { worker_id: "cmd-center-ui", ttl_seconds: 120 }).catch((e: any) => p.setErrorMsg(e.message))}
                className="rounded bg-slate-800 px-2.5 py-1 text-indigo-300 hover:bg-slate-700"
              >
                Acquire Atomic Lock
              </button>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
