"use client";

import React, { useState } from "react";
import { API_BASE, ModuleId } from "@/lib/api";

interface SharedActionProps {
  token: string;
  onRefresh: () => Promise<void>;
  setStatusMsg: (m: string) => void;
  setErrorMsg: (m: string) => void;
}

function useAdmRequest({ token, onRefresh, setStatusMsg, setErrorMsg }: SharedActionProps) {
  return async (url: string, body?: any, method = "POST") => {
    setErrorMsg("");
    setStatusMsg("");
    const res = await fetch(`${API_BASE}${url}`, {
      method,
      headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `HTTP ${res.status}`);
    await onRefresh();
    return data;
  };
}

export function GstCalendarSection(p: SharedActionProps & { gstReminders: any[] }) {
  const postJson = useAdmRequest(p);
  const [gstForm, setGstForm] = useState({
    return_type: "GSTR-3B",
    filing_period: "2027-01",
    due_date: "2027-01-20T18:00:00Z",
    notes: "",
  });
  const [gstVerifyRef, setGstVerifyRef] = useState("ARN-RKS-2026-001");

  return (
    <div className="space-y-4 text-xs">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
        <div className="font-semibold text-white">
          GST Return Filing Calendar (Finance Compliance • Human H08/H01 Verification Required)
        </div>
        <div className="grid gap-2 sm:grid-cols-4">
          <select
            value={gstForm.return_type}
            onChange={(e) => setGstForm({ ...gstForm, return_type: e.target.value })}
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          >
            <option value="GSTR-1">GSTR-1</option>
            <option value="GSTR-3B">GSTR-3B</option>
            <option value="GSTR-9">GSTR-9</option>
          </select>
          <input
            value={gstForm.filing_period}
            onChange={(e) => setGstForm({ ...gstForm, filing_period: e.target.value })}
            placeholder="YYYY-MM"
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          />
          <input
            value={gstVerifyRef}
            onChange={(e) => setGstVerifyRef(e.target.value)}
            placeholder="ARN / Supporting Doc Ref"
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          />
          <button
            onClick={() => postJson("/api/v1/adm/gst-reminders/check-escalations")}
            className="rounded bg-amber-700 px-3 py-1.5 text-white hover:bg-amber-600"
          >
            Run Escalation Check
          </button>
        </div>
        <button
          onClick={() => postJson("/api/v1/adm/gst-reminders", gstForm)}
          className="rounded bg-indigo-600 px-3 py-1.5 text-white hover:bg-indigo-500"
        >
          Add Filing Schedule
        </button>
      </div>
      {p.gstReminders.map((g) => (
        <div
          key={g.id}
          className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-800 bg-slate-900/60 p-3"
        >
          <div>
            <span className="font-semibold text-white">
              {g.return_type} ({g.filing_period})
            </span>{" "}
            • Due: {g.due_date.slice(0, 10)} • Status:{" "}
            <span className="uppercase text-amber-300">{g.status}</span>{" "}
            {g.supporting_doc_ref && `• Ref: ${g.supporting_doc_ref}`}
          </div>
          {g.status !== "verified_filed" && (
            <button
              onClick={() =>
                postJson(`/api/v1/adm/gst-reminders/${g.id}/verify-filed`, {
                  supporting_doc_ref: gstVerifyRef,
                  notes: "Human verified by Finance/Founder",
                })
              }
              className="rounded bg-emerald-600 px-2.5 py-1 text-white hover:bg-emerald-500"
            >
              Verify Filed (H08/H01)
            </button>
          )}
        </div>
      ))}
    </div>
  );
}

export function HiringJdSection(p: SharedActionProps & { jobDescriptions: any[] }) {
  const postJson = useAdmRequest(p);
  const [jdForm, setJdForm] = useState({
    title: "",
    department_code: "DEV",
    compensation: "",
    location: "Remote / India",
    skills: "",
  });

  return (
    <div className="space-y-4 text-xs">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
        <div className="font-semibold text-white">
          Hiring Job Descriptions (Reuses `job_openings` • Requires HR H10 Approval to Publish)
        </div>
        <div className="grid gap-2 sm:grid-cols-4">
          <input
            value={jdForm.title}
            onChange={(e) => setJdForm({ ...jdForm, title: e.target.value })}
            placeholder="Role Title (e.g. Python Developer, Data Engineer)"
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          />
          <select
            value={jdForm.department_code}
            onChange={(e) => setJdForm({ ...jdForm, department_code: e.target.value })}
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          >
            <option value="DEV">DEV — Software Development</option>
            <option value="DAT">DAT — Data Engineering & BI</option>
            <option value="SAL">SAL — Sales & Business Dev</option>
            <option value="MKT">MKT — Marketing</option>
            <option value="SUP">SUP — Customer Support</option>
            <option value="FIN">FIN — Finance & Accounting</option>
            <option value="HR">HR — Human Resources</option>
            <option value="RND">RND — Research & Innovation</option>
            <option value="OPS">OPS — Operations & Admin</option>
            <option value="MGT">MGT — Management</option>
          </select>
          <input
            value={jdForm.compensation}
            onChange={(e) => setJdForm({ ...jdForm, compensation: e.target.value })}
            placeholder="Compensation (e.g. INR 8–12 LPA)"
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          />
          <input
            value={jdForm.skills}
            onChange={(e) => setJdForm({ ...jdForm, skills: e.target.value })}
            placeholder="Key Skills"
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          />
        </div>
        <button
          onClick={() => postJson("/api/v1/adm/job-descriptions", jdForm)}
          className="rounded bg-indigo-600 px-3 py-1.5 text-white hover:bg-indigo-500"
        >
          Generate JD (Pending HR Approval)
        </button>
      </div>
      {p.jobDescriptions.map((j) => (
        <div key={j.id} className="rounded border border-slate-800 bg-slate-900/60 p-3 space-y-1">
          <div className="flex justify-between font-semibold text-white">
            <span>
              {j.title} ({j.department_code})
            </span>
            <span className="uppercase text-amber-300">{j.status}</span>
          </div>
          <pre className="whitespace-pre-wrap text-slate-300">{j.jd_markdown}</pre>
        </div>
      ))}
    </div>
  );
}

export function OfferLettersSection(p: SharedActionProps & { offerLetters: any[] }) {
  const postJson = useAdmRequest(p);
  const [offerForm, setOfferForm] = useState({
    candidate_name: "",
    candidate_email: "",
    designation: "",
    annual_ctc_inr: "600000",
    joining_date: "2027-01-05",
    employment_terms: "Standard full-time / probation employment terms with confidentiality agreement.",
  });

  return (
    <div className="space-y-4 text-xs">
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
        <div className="font-semibold text-white">
          Offer Letter Management (Restricted H01/H10 • Versioned • HITL Gate)
        </div>
        <div className="grid gap-2 sm:grid-cols-3">
          <input
            value={offerForm.candidate_name}
            onChange={(e) => setOfferForm({ ...offerForm, candidate_name: e.target.value })}
            placeholder="Candidate Name"
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          />
          <input
            value={offerForm.candidate_email}
            onChange={(e) => setOfferForm({ ...offerForm, candidate_email: e.target.value })}
            placeholder="Candidate Email"
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          />
          <input
            value={offerForm.designation}
            onChange={(e) => setOfferForm({ ...offerForm, designation: e.target.value })}
            placeholder="Designation"
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          />
          <input
            value={offerForm.annual_ctc_inr}
            onChange={(e) => setOfferForm({ ...offerForm, annual_ctc_inr: e.target.value })}
            placeholder="Annual CTC INR"
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          />
          <input
            value={offerForm.joining_date}
            onChange={(e) => setOfferForm({ ...offerForm, joining_date: e.target.value })}
            placeholder="Joining Date (YYYY-MM-DD)"
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          />
          <input
            value={offerForm.employment_terms}
            onChange={(e) => setOfferForm({ ...offerForm, employment_terms: e.target.value })}
            placeholder="Terms"
            className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
          />
        </div>
        <button
          onClick={() =>
            postJson("/api/v1/adm/offer-letters", {
              ...offerForm,
              annual_ctc_inr: Number(offerForm.annual_ctc_inr),
            })
          }
          className="rounded bg-indigo-600 px-3 py-1.5 text-white hover:bg-indigo-500"
        >
          Create Offer Letter (Pending Approval)
        </button>
      </div>
      {p.offerLetters.map((o) => (
        <div
          key={o.id}
          className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-800 bg-slate-900/60 p-3"
        >
          <div>
            <span className="font-semibold text-white">
              {o.candidate_name} — {o.designation}
            </span>{" "}
            (v{o.version} • ₹{Number(o.annual_ctc_inr).toLocaleString()} • Joining {o.joining_date}) •{" "}
            <span className="uppercase text-amber-300">{o.status}</span>
          </div>
          {o.approval_id && o.status !== "issued" && (
            <button
              onClick={async () => {
                try {
                  await postJson(`/api/v1/adm/offer-letters/${o.id}/issue?approval_id=${o.approval_id}`);
                } catch (e: any) {
                  p.setErrorMsg(e.message);
                }
              }}
              className="rounded bg-emerald-600 px-2.5 py-1 text-white hover:bg-emerald-500"
            >
              Issue Approved Offer
            </button>
          )}
        </div>
      ))}
    </div>
  );
}

interface AdmProps extends SharedActionProps {
  overview: any;
  profiles: any[];
  whatsappTemplates: any[];
  admTasks: any[];
  approvals: any[];
  onNavigate?: (mod: ModuleId) => void;
}

type AdmTab = "overview" | "intro" | "whatsapp" | "registry";

export function AdminHrWorkspace(p: AdmProps) {
  const [tab, setTab] = useState<AdmTab>("overview");
  const postJson = useAdmRequest(p);

  const [profForm, setProfForm] = useState({
    profile_type: "short",
    title: "RKS Global AI Executive Profile",
    custom_focus: "",
  });
  const [waForm, setWaForm] = useState({
    name: "Client Follow-up",
    audience: "customer",
    language: "en",
    tone: "professional",
    context: "",
  });
  const [newTaskForm, setNewTaskForm] = useState({
    code: "",
    title: "",
    category: "admin_corporate",
    assigned_agent_code: "OPS-004",
    description: "",
  });

  const admApprovals = p.approvals.filter((a) =>
    ["whatsapp_outbound", "hr_jd_publish", "offer_letter_issue"].includes(a.action_category)
  );

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        {[
          ["overview", "1. Overview & Approvals"],
          ["intro", "2. Company Intro Writer"],
          ["whatsapp", "3. Official WhatsApp Writer (EN/HI)"],
          ["registry", "4. Admin Tasks & Show More"],
        ].map(([id, label]) => (
          <button
            key={id}
            onClick={() => setTab(id as AdmTab)}
            className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
              tab === id ? "bg-indigo-600 text-white" : "bg-slate-900 text-slate-300 hover:bg-slate-800"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "overview" && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <p className="text-xs text-slate-400">Company Profiles</p>
              <p className="text-2xl font-semibold text-white">{p.overview?.profiles_count ?? 0}</p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <p className="text-xs text-slate-400">WhatsApp Templates</p>
              <p className="text-2xl font-semibold text-white">{p.overview?.whatsapp_templates_count ?? 0}</p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <p className="text-xs text-slate-400">Admin Task Registry</p>
              <p className="text-2xl font-semibold text-white">{p.admTasks.length}</p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
              <p className="text-xs text-slate-400">Pending Corporate Approvals</p>
              <p className="text-2xl font-semibold text-amber-300">{p.overview?.pending_adm_approvals ?? 0}</p>
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
            <h4 className="text-sm font-semibold text-white mb-2">Workspace Shortcuts (Organized by Department)</h4>
            <div className="flex flex-wrap gap-2 text-xs">
              <button onClick={() => setTab("intro")} className="rounded bg-slate-800 px-3 py-1.5 hover:bg-slate-700">
                New Company Profile
              </button>
              <button onClick={() => setTab("whatsapp")} className="rounded bg-slate-800 px-3 py-1.5 hover:bg-slate-700">
                Draft WhatsApp (EN/HI)
              </button>
              {p.onNavigate && (
                <>
                  <button
                    onClick={() => p.onNavigate?.("finance")}
                    className="rounded border border-indigo-700/60 bg-indigo-950/50 px-3 py-1.5 text-indigo-200 hover:bg-indigo-900/60"
                  >
                    Go to Finance → GST Filing Calendar
                  </button>
                  <button
                    onClick={() => p.onNavigate?.("hr")}
                    className="rounded border border-indigo-700/60 bg-indigo-950/50 px-3 py-1.5 text-indigo-200 hover:bg-indigo-900/60"
                  >
                    Go to HR → Job Descriptions & Offer Letters
                  </button>
                </>
              )}
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-2 text-xs">
            <h4 className="text-sm font-semibold text-white">Corporate & Comms Approval Queue ({admApprovals.length})</h4>
            {admApprovals.map((a) => (
              <div key={a.id} className="flex flex-wrap items-center justify-between gap-2 rounded border border-slate-800 p-2">
                <div>
                  <span className="font-mono text-amber-400">{a.action_category}</span> —{" "}
                  <span className="text-white">{a.requested_action}</span>
                </div>
                <div className="flex items-center gap-2">
                  <span className="uppercase">{a.status}</span>
                  {a.status === "pending" && (
                    <>
                      <button
                        onClick={() => postJson(`/api/v1/approvals/${a.id}/decide`, { decision: "approved", comment: "Approved" })}
                        className="rounded bg-emerald-600 px-2 py-1 text-white"
                      >
                        Approve
                      </button>
                      <button
                        onClick={() => postJson(`/api/v1/approvals/${a.id}/decide`, { decision: "rejected", comment: "Rejected" })}
                        className="rounded bg-rose-700 px-2 py-1 text-white"
                      >
                        Reject
                      </button>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === "intro" && (
        <div className="space-y-4 text-xs">
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
            <div className="font-semibold text-white">Company Introduction Writer (Verified RKS Global AI Facts)</div>
            <div className="grid gap-2 sm:grid-cols-3">
              <select
                value={profForm.profile_type}
                onChange={(e) => setProfForm({ ...profForm, profile_type: e.target.value })}
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
              >
                <option value="short">Short Profile</option>
                <option value="detailed">Detailed Profile</option>
                <option value="proposal">Proposal Intro</option>
                <option value="email">Email Intro</option>
                <option value="website">Website About</option>
                <option value="presentation">Presentation Slide</option>
              </select>
              <input
                value={profForm.title}
                onChange={(e) => setProfForm({ ...profForm, title: e.target.value })}
                placeholder="Title"
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
              />
              <input
                value={profForm.custom_focus}
                onChange={(e) => setProfForm({ ...profForm, custom_focus: e.target.value })}
                placeholder="Focus (e.g. Microsoft Fabric)"
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
              />
            </div>
            <button
              onClick={async () => {
                const r = await postJson("/api/v1/adm/company-profiles", profForm);
                p.setStatusMsg(`Generated profile v${r.version}`);
              }}
              className="rounded bg-indigo-600 px-3 py-1.5 text-white hover:bg-indigo-500"
            >
              Generate & Save Profile
            </button>
          </div>
          {p.profiles.map((pr) => (
            <div key={pr.id} className="rounded-xl border border-slate-800 bg-slate-900/60 p-3 space-y-1">
              <div className="flex justify-between font-semibold text-white">
                <span>
                  {pr.title} ({pr.profile_type} • v{pr.version})
                </span>
                <button
                  onClick={async () => {
                    const res = await fetch(`${API_BASE}/api/v1/adm/company-profiles/${pr.id}/export`, {
                      headers: { Authorization: `Bearer ${p.token}` },
                    });
                    window.open(URL.createObjectURL(await res.blob()), "_blank");
                  }}
                  className="text-indigo-400 hover:underline"
                >
                  Export .md
                </button>
              </div>
              <pre className="whitespace-pre-wrap text-slate-300">{pr.content}</pre>
            </div>
          ))}
        </div>
      )}

      {tab === "whatsapp" && (
        <div className="space-y-4 text-xs">
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
            <div className="font-semibold text-white">WhatsApp Response Writer (EN / HI + Tone + Mandatory HITL Gate)</div>
            <div className="grid gap-2 sm:grid-cols-4">
              <input
                value={waForm.name}
                onChange={(e) => setWaForm({ ...waForm, name: e.target.value })}
                placeholder="Template Name"
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
              />
              <select
                value={waForm.audience}
                onChange={(e) => setWaForm({ ...waForm, audience: e.target.value })}
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
              >
                <option value="customer">Customer</option>
                <option value="employee">Employee</option>
                <option value="vendor">Vendor</option>
                <option value="partner">Business Partner</option>
              </select>
              <select
                value={waForm.language}
                onChange={(e) => setWaForm({ ...waForm, language: e.target.value })}
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
              >
                <option value="en">English</option>
                <option value="hi">Hindi (English Script)</option>
              </select>
              <select
                value={waForm.tone}
                onChange={(e) => setWaForm({ ...waForm, tone: e.target.value })}
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
              >
                <option value="professional">Professional</option>
                <option value="polite">Polite</option>
                <option value="follow_up">Follow-up</option>
                <option value="persuasive">Persuasive</option>
              </select>
            </div>
            <textarea
              value={waForm.context}
              onChange={(e) => setWaForm({ ...waForm, context: e.target.value })}
              placeholder="Conversation context..."
              className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
              rows={2}
            />
            <button
              onClick={() => postJson("/api/v1/adm/whatsapp", waForm)}
              className="rounded bg-indigo-600 px-3 py-1.5 text-white hover:bg-indigo-500"
            >
              Generate & Submit for Approval
            </button>
          </div>
          {p.whatsappTemplates.map((w) => (
            <div key={w.id} className="rounded border border-slate-800 bg-slate-900/60 p-3 space-y-1">
              <div className="flex justify-between font-semibold text-white">
                <span>
                  {w.name} ({w.audience} • {w.language} • {w.tone})
                </span>
                <span className="uppercase text-amber-300">{w.status}</span>
              </div>
              <div className="text-slate-300">{w.template_body}</div>
              {w.status === "pending_approval" && w.approval_id && (
                <button
                  onClick={async () => {
                    try {
                      await postJson(`/api/v1/adm/whatsapp/${w.id}/execute-send?approval_id=${w.approval_id}`);
                    } catch (e: any) {
                      p.setErrorMsg(e.message);
                    }
                  }}
                  className="text-emerald-400 hover:underline"
                >
                  Execute Approved Send
                </button>
              )}
            </div>
          ))}
        </div>
      )}

      {tab === "registry" && (
        <div className="space-y-4 text-xs">
          <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
            <div className="font-semibold text-white">
              Extensible Corporate Task Registry (&quot;Show More&quot; Discovery Slot + Custom Tasks)
            </div>
            <div className="grid gap-2 sm:grid-cols-4">
              <input
                value={newTaskForm.code}
                onChange={(e) => setNewTaskForm({ ...newTaskForm, code: e.target.value })}
                placeholder="Code (e.g. ADM-07-NDA)"
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
              />
              <input
                value={newTaskForm.title}
                onChange={(e) => setNewTaskForm({ ...newTaskForm, title: e.target.value })}
                placeholder="Task Title"
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
              />
              <input
                value={newTaskForm.assigned_agent_code}
                onChange={(e) => setNewTaskForm({ ...newTaskForm, assigned_agent_code: e.target.value })}
                placeholder="Agent (e.g. OPS-004)"
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
              />
              <input
                value={newTaskForm.description}
                onChange={(e) => setNewTaskForm({ ...newTaskForm, description: e.target.value })}
                placeholder="Description"
                className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5"
              />
            </div>
            <button
              onClick={() => postJson("/api/v1/adm/tasks", newTaskForm)}
              className="rounded bg-indigo-600 px-3 py-1.5 text-white hover:bg-indigo-500"
            >
              Register New Admin Task
            </button>
          </div>
          {p.admTasks.map((t) => (
            <div key={t.code} className="rounded border border-slate-800 bg-slate-900/60 p-3">
              <div className="flex justify-between font-semibold text-white">
                <span>
                  {t.code} — {t.title} (Agent: {t.assigned_agent_code})
                </span>
                <span className="uppercase text-amber-300">{t.status}</span>
              </div>
              <div className="text-slate-400 mt-1">{t.description}</div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
