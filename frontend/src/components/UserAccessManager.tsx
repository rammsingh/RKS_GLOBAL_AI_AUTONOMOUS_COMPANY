"use client";

import React, { useCallback, useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";

interface Props {
  token: string;
  currentUser: any;
  org: any;
  onRefresh: () => Promise<void>;
  setStatusMsg: (msg: string) => void;
  setErrorMsg: (msg: string) => void;
}

const ROLE_BADGE_COLORS: Record<string, string> = {
  admin: "bg-amber-950/80 text-amber-300 border-amber-700/60",
  vp: "bg-purple-950/80 text-purple-300 border-purple-700/60",
  hr: "bg-pink-950/80 text-pink-300 border-pink-700/60",
  manager: "bg-indigo-950/80 text-indigo-300 border-indigo-700/60",
  lead: "bg-cyan-950/80 text-cyan-300 border-cyan-700/60",
  specialist: "bg-emerald-950/80 text-emerald-300 border-emerald-700/60",
  fresher: "bg-sky-950/80 text-sky-300 border-sky-700/60",
  intern: "bg-slate-800 text-slate-300 border-slate-700",
};

const DEPARTMENTS = ["MGT", "SAL", "MKT", "DEV", "DAT", "SUP", "FIN", "HR", "RND", "OPS"];

export function UserAccessManager({
  token,
  currentUser,
  org,
  onRefresh,
  setStatusMsg,
  setErrorMsg,
}: Props) {
  const [roleHistory, setRoleHistory] = useState<any[]>([]);
  const [pwForm, setPwForm] = useState({ current_password: "", new_password: "", confirm_password: "" });
  const [profileForm, setProfileForm] = useState({
    full_name: currentUser?.full_name || "",
    job_title: currentUser?.job_title || "",
    experience_band: currentUser?.experience_band || "2 yr",
    profile_summary: currentUser?.profile_summary || "",
    skills_csv: (currentUser?.skills || []).join(", "),
  });

  useEffect(() => {
    setProfileForm({
      full_name: currentUser?.full_name || "",
      job_title: currentUser?.job_title || "",
      experience_band: currentUser?.experience_band || "2 yr",
      profile_summary: currentUser?.profile_summary || "",
      skills_csv: (currentUser?.skills || []).join(", "),
    });
  }, [currentUser]);

  const loadRoleHistory = useCallback(async () => {
    try {
      const res = await apiFetch("/api/v1/auth/role-history", {}, token);
      setRoleHistory(res.events || []);
    } catch {
      // ignore if viewer lacks read access
    }
  }, [token]);

  useEffect(() => {
    loadRoleHistory();
  }, [loadRoleHistory]);

  const roleCatalog: any[] = org?.role_catalog || [];
  const assignableRoles = roleCatalog.filter((r) => r.assignable_by_me);
  const canManageRoles = Boolean(org?.can_manage_roles);

  const [newEmp, setNewEmp] = useState({
    full_name: "",
    username: "",
    email: "",
    password: "",
    org_role: assignableRoles[0]?.code || "specialist",
    department_code: "SAL",
    job_title: "",
    experience_band: "2 yr",
    seat_code: "",
    profile_summary: "",
    skills_csv: "",
    must_reset_password: true,
  });

  useEffect(() => {
    if (assignableRoles.length > 0 && !assignableRoles.some((r) => r.code === newEmp.org_role)) {
      setNewEmp((prev) => ({ ...prev, org_role: assignableRoles[assignableRoles.length - 1].code }));
    }
  }, [assignableRoles, newEmp.org_role]);

  const [editingRoleUser, setEditingRoleUser] = useState<any>(null);
  const [roleChangeForm, setRoleChangeForm] = useState({
    new_org_role: "lead",
    new_department_code: "DEV",
    new_job_title: "",
    new_experience_band: "5-10 yr (Lead)",
    seat_code: "",
    reason: "",
  });

  const [resetTargetUser, setResetTargetUser] = useState<any>(null);
  const [tempPassword, setTempPassword] = useState("");

  const handleSaveOwnProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg("");
    setStatusMsg("");
    try {
      const skills = profileForm.skills_csv
        .split(",")
        .map((s: string) => s.trim())
        .filter(Boolean);
      await apiFetch(
        "/api/v1/auth/me/profile",
        {
          method: "PUT",
          body: JSON.stringify({
            full_name: profileForm.full_name,
            job_title: profileForm.job_title,
            experience_band: profileForm.experience_band,
            profile_summary: profileForm.profile_summary,
            skills,
          }),
        },
        token
      );
      setStatusMsg("Your profile explanation & skills have been saved.");
      await onRefresh();
      await loadRoleHistory();
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to update profile");
    }
  };

  const handleOwnPasswordReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg("");
    setStatusMsg("");
    if (pwForm.new_password.length < 10) {
      setErrorMsg("New password must be at least 10 characters.");
      return;
    }
    if (pwForm.new_password !== pwForm.confirm_password) {
      setErrorMsg("New password and confirm password do not match.");
      return;
    }
    try {
      await apiFetch(
        "/api/v1/auth/reset-password",
        {
          method: "POST",
          body: JSON.stringify({
            current_password: pwForm.current_password,
            new_password: pwForm.new_password,
          }),
        },
        token
      );
      setPwForm({ current_password: "", new_password: "", confirm_password: "" });
      setStatusMsg("Password updated successfully. You can continue working uninterrupted.");
      await onRefresh();
      await loadRoleHistory();
    } catch (err: any) {
      setErrorMsg(err.message || "Password reset failed");
    }
  };

  const handleCreateEmployee = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMsg("");
    setStatusMsg("");
    try {
      const skills = newEmp.skills_csv
        .split(",")
        .map((s: string) => s.trim())
        .filter(Boolean);
      const res = await apiFetch(
        "/api/v1/auth/users",
        {
          method: "POST",
          body: JSON.stringify({
            full_name: newEmp.full_name,
            username: newEmp.username.trim() || undefined,
            email: newEmp.email,
            password: newEmp.password,
            org_role: newEmp.org_role,
            department_code: newEmp.department_code,
            job_title: newEmp.job_title.trim() || undefined,
            experience_band: newEmp.experience_band,
            profile_summary: newEmp.profile_summary,
            skills,
            seat_codes: newEmp.seat_code ? [newEmp.seat_code] : [],
            must_reset_password: newEmp.must_reset_password,
          }),
        },
        token
      );
      setStatusMsg(
        `Created Login! User ID: "${res.username}" • Role: ${res.org_role.toUpperCase()} • Dept: ${res.department_code} • Landing Module: ${res.default_module}`
      );
      setNewEmp({
        full_name: "",
        username: "",
        email: "",
        password: "",
        org_role: assignableRoles[assignableRoles.length - 1]?.code || "specialist",
        department_code: "SAL",
        job_title: "",
        experience_band: "2 yr",
        seat_code: "",
        profile_summary: "",
        skills_csv: "",
        must_reset_password: true,
      });
      await onRefresh();
      await loadRoleHistory();
    } catch (err: any) {
      setErrorMsg(err.message || "Failed to create employee login");
    }
  };

  const openRoleEditor = (emp: any) => {
    setEditingRoleUser(emp);
    setRoleChangeForm({
      new_org_role: emp.org_role,
      new_department_code: emp.department_code || "MGT",
      new_job_title: emp.job_title || "",
      new_experience_band: emp.experience_band || "2 yr",
      seat_code: (emp.seats || [])[0] || "",
      reason: "",
    });
  };

  const getRank = (code: string) => roleCatalog.find((r) => r.code === code)?.rank ?? 0;

  const handleApplyRoleChange = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingRoleUser) return;
    setErrorMsg("");
    setStatusMsg("");
    try {
      const res = await apiFetch(
        `/api/v1/auth/users/${editingRoleUser.id}/role-change`,
        {
          method: "POST",
          body: JSON.stringify({
            new_org_role: roleChangeForm.new_org_role,
            new_department_code: roleChangeForm.new_department_code,
            new_job_title: roleChangeForm.new_job_title || undefined,
            new_experience_band: roleChangeForm.new_experience_band || undefined,
            seat_codes: roleChangeForm.seat_code ? [roleChangeForm.seat_code] : [],
            reason: roleChangeForm.reason,
          }),
        },
        token
      );
      setStatusMsg(
        `${res.status.toUpperCase()}: ${editingRoleUser.full_name} moved from ${res.old_role.toUpperCase()} -> ${res.new_role.toUpperCase()}`
      );
      setEditingRoleUser(null);
      await onRefresh();
      await loadRoleHistory();
    } catch (err: any) {
      setErrorMsg(err.message || "Role change failed");
    }
  };

  const handleAdminTempReset = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resetTargetUser) return;
    setErrorMsg("");
    setStatusMsg("");
    try {
      await apiFetch(
        `/api/v1/auth/users/${resetTargetUser.id}/reset-password`,
        {
          method: "POST",
          body: JSON.stringify({ temporary_password: tempPassword, require_reset_on_login: true }),
        },
        token
      );
      setStatusMsg(
        `Temporary password set for ${resetTargetUser.full_name} (${resetTargetUser.username}). They will reset it on next login.`
      );
      setResetTargetUser(null);
      setTempPassword("");
      await onRefresh();
      await loadRoleHistory();
    } catch (err: any) {
      setErrorMsg(err.message || "Temporary password reset failed");
    }
  };

  const handleToggleActive = async (emp: any) => {
    setErrorMsg("");
    try {
      await apiFetch(
        `/api/v1/auth/users/${emp.id}/status`,
        {
          method: "POST",
          body: JSON.stringify({
            is_active: !emp.is_active,
            reason: emp.is_active ? "Suspended from Command Center" : "Reactivated from Command Center",
          }),
        },
        token
      );
      setStatusMsg(`${emp.full_name} is now ${emp.is_active ? "Inactive" : "Active"}.`);
      await onRefresh();
      await loadRoleHistory();
    } catch (err: any) {
      setErrorMsg(err.message || "Status change failed");
    }
  };

  const actorRank = currentUser?.role_rank ?? 0;

  return (
    <div className="space-y-5 text-xs">
      {/* 1. Self-Service Profile Explanation & Password Reset (Available to EVERY logged-in user) */}
      <div className="grid gap-4 lg:grid-cols-2">
        <form onSubmit={handleSaveOwnProfile} className="rounded-xl border border-indigo-800/60 bg-slate-900/75 p-4 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h4 className="text-sm font-semibold text-white">My Assigned Profile &amp; Work Explanation</h4>
              <p className="text-slate-400">
                User ID: <span className="font-mono text-indigo-300">{currentUser?.username}</span> • Assigned Role:{" "}
                <span className="font-semibold uppercase text-white">{currentUser?.org_role}</span> • Dept:{" "}
                <span className="font-mono text-emerald-300">{currentUser?.department_code}</span>
              </p>
            </div>
            <span className={`rounded border px-2 py-0.5 text-[10px] uppercase ${ROLE_BADGE_COLORS[currentUser?.org_role] || ROLE_BADGE_COLORS.specialist}`}>
              {currentUser?.role_label || currentUser?.org_role}
            </span>
          </div>
          <div className="grid gap-2 sm:grid-cols-3">
            <input
              value={profileForm.full_name}
              onChange={(e) => setProfileForm({ ...profileForm, full_name: e.target.value })}
              placeholder="Full Name"
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
            />
            <input
              value={profileForm.job_title}
              onChange={(e) => setProfileForm({ ...profileForm, job_title: e.target.value })}
              placeholder="Profile Title (e.g. Sales Lead)"
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
            />
            <input
              value={profileForm.experience_band}
              onChange={(e) => setProfileForm({ ...profileForm, experience_band: e.target.value })}
              placeholder="Experience (e.g. 2 yr)"
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
            />
          </div>
          <textarea
            rows={3}
            value={profileForm.profile_summary}
            onChange={(e) => setProfileForm({ ...profileForm, profile_summary: e.target.value })}
            placeholder="Explain your profile, past experience, responsibilities, and what you handle in RKS Global AI..."
            className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          />
          <input
            value={profileForm.skills_csv}
            onChange={(e) => setProfileForm({ ...profileForm, skills_csv: e.target.value })}
            placeholder="Skills (comma-separated, e.g. Python, Microsoft Fabric, B2B Sales, Power BI)"
            className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          />
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-[11px] text-slate-400">
              Accessible Workspace:{" "}
              {currentUser?.allowed_modules?.includes("*")
                ? "Full Enterprise Access (*)"
                : (currentUser?.allowed_modules || []).join(", ")}
            </span>
            <button type="submit" className="rounded bg-indigo-600 px-3 py-1.5 font-medium text-white hover:bg-indigo-500">
              Save My Profile Explanation
            </button>
          </div>
        </form>

        <form onSubmit={handleOwnPasswordReset} className="rounded-xl border border-slate-800 bg-slate-900/75 p-4 space-y-2.5">
          <div>
            <h4 className="text-sm font-semibold text-white">Reset / Change My Password</h4>
            <p className="text-slate-400">
              Update your personal password anytime after logging in with your Admin/VP/HR assigned credentials.
            </p>
          </div>
          <input
            type="password"
            value={pwForm.current_password}
            onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
            placeholder="Current Password"
            required
            className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          />
          <input
            type="password"
            value={pwForm.new_password}
            onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
            placeholder="New Password (minimum 10 characters)"
            required
            className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          />
          <input
            type="password"
            value={pwForm.confirm_password}
            onChange={(e) => setPwForm({ ...pwForm, confirm_password: e.target.value })}
            placeholder="Confirm New Password"
            required
            className="w-full rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
          />
          <button type="submit" className="rounded bg-emerald-600 px-3 py-1.5 font-medium text-white hover:bg-emerald-500">
            Reset My Password
          </button>
        </form>
      </div>

      {/* 2. Organizational Hierarchy & Governance Banner */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="font-semibold text-white">
            Corporate Authority Hierarchy (Admin → Vice President → HR → Delivery Roles)
          </div>
          <span className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-indigo-300">
            {canManageRoles
              ? `You can assign roles, onboard logins & promote/demote below ${String(org?.actor_effective_role || "").toUpperCase()}`
              : "View-only directory (Contact Admin, VP, or HR for role changes)"}
          </span>
        </div>
        <div className="flex flex-wrap gap-2">
          {roleCatalog.map((rc) => (
            <div
              key={rc.code}
              className={`rounded-lg border px-2.5 py-1.5 ${ROLE_BADGE_COLORS[rc.code] || ROLE_BADGE_COLORS.specialist}`}
            >
              <div className="font-semibold">
                {rc.label} <span className="font-mono text-[10px] opacity-80">(Rank {rc.rank})</span>
              </div>
              <div className="text-[10px] opacity-80">
                {rc.can_manage_users ? "Can Assign Logins + Promote/Demote" : "Operational Profile"}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* 3. Create Multi-User Login & Assign Profile (Admin / VP / HR only) */}
      {canManageRoles && (
        <form onSubmit={handleCreateEmployee} className="rounded-xl border border-slate-800 bg-slate-900/75 p-4 space-y-3">
          <div>
            <h4 className="text-sm font-semibold text-white">
              Assign New Employee Login (User ID + Initial Password + Profile)
            </h4>
            <p className="text-slate-400">
              Admin, Vice President (VP), or HR issues User ID &amp; temporary password. Employee logs in, resets password, explains profile &amp; starts work.
            </p>
          </div>
          <div className="grid gap-2 sm:grid-cols-4">
            <input
              value={newEmp.full_name}
              onChange={(e) => setNewEmp({ ...newEmp, full_name: e.target.value })}
              placeholder="Employee Full Name"
              required
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
            />
            <input
              value={newEmp.username}
              onChange={(e) => setNewEmp({ ...newEmp, username: e.target.value })}
              placeholder="Assigned User ID (e.g. emp.rahul)"
              required
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white font-mono"
            />
            <input
              type="email"
              value={newEmp.email}
              onChange={(e) => setNewEmp({ ...newEmp, email: e.target.value })}
              placeholder="Work Email"
              required
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
            />
            <input
              type="password"
              value={newEmp.password}
              onChange={(e) => setNewEmp({ ...newEmp, password: e.target.value })}
              placeholder="Initial Temp Password (min 10)"
              required
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
            />
          </div>
          <div className="grid gap-2 sm:grid-cols-5">
            <select
              value={newEmp.org_role}
              onChange={(e) => setNewEmp({ ...newEmp, org_role: e.target.value })}
              className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-white"
            >
              {assignableRoles.map((r) => (
                <option key={r.code} value={r.code}>
                  Role: {r.label}
                </option>
              ))}
            </select>
            <select
              value={newEmp.department_code}
              onChange={(e) => setNewEmp({ ...newEmp, department_code: e.target.value })}
              className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-white"
            >
              {DEPARTMENTS.map((d) => (
                <option key={d} value={d}>
                  Dept: {d}
                </option>
              ))}
            </select>
            <input
              value={newEmp.job_title}
              onChange={(e) => setNewEmp({ ...newEmp, job_title: e.target.value })}
              placeholder="Job Title (e.g. Sales Lead)"
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
            />
            <input
              value={newEmp.experience_band}
              onChange={(e) => setNewEmp({ ...newEmp, experience_band: e.target.value })}
              placeholder="Experience (0-1 yr / 2 yr / 5-10 yr)"
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
            />
            <select
              value={newEmp.seat_code}
              onChange={(e) => setNewEmp({ ...newEmp, seat_code: e.target.value })}
              className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-white"
            >
              <option value="">No Supervisory Seat</option>
              {(org?.seats || [])
                .filter((s: any) => s.code !== "H01")
                .map((s: any) => (
                  <option key={s.code} value={s.code}>
                    {s.code} — {s.name}
                  </option>
                ))}
            </select>
          </div>
          <div className="grid gap-2 sm:grid-cols-2">
            <input
              value={newEmp.profile_summary}
              onChange={(e) => setNewEmp({ ...newEmp, profile_summary: e.target.value })}
              placeholder="Initial Agreed Profile / Scope Description"
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
            />
            <input
              value={newEmp.skills_csv}
              onChange={(e) => setNewEmp({ ...newEmp, skills_csv: e.target.value })}
              placeholder="Skills (comma-separated, e.g. Lead Gen, CRM, Python)"
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
            />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <label className="inline-flex items-center gap-2 text-slate-300">
              <input
                type="checkbox"
                checked={newEmp.must_reset_password}
                onChange={(e) => setNewEmp({ ...newEmp, must_reset_password: e.target.checked })}
              />
              Force password reset + profile completion on first login
            </label>
            <button type="submit" className="rounded bg-indigo-600 px-4 py-1.5 font-medium text-white hover:bg-indigo-500">
              Assign User ID, Password &amp; Profile
            </button>
          </div>
        </form>
      )}

      {/* 4. Promotion / Demotion Modal Strip */}
      {editingRoleUser && (
        <form onSubmit={handleApplyRoleChange} className="rounded-xl border border-amber-600/70 bg-amber-950/20 p-4 space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="font-semibold text-amber-200">
              Promote / Demote / Reassign Profile — {editingRoleUser.full_name} (@{editingRoleUser.username})
            </div>
            <button type="button" onClick={() => setEditingRoleUser(null)} className="text-slate-400 hover:text-white">
              Cancel
            </button>
          </div>
          <div className="grid gap-2 sm:grid-cols-4">
            <select
              value={roleChangeForm.new_org_role}
              onChange={(e) => setRoleChangeForm({ ...roleChangeForm, new_org_role: e.target.value })}
              className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-white"
            >
              {assignableRoles.map((r) => (
                <option key={r.code} value={r.code}>
                  {r.label} (Rank {r.rank})
                </option>
              ))}
            </select>
            <select
              value={roleChangeForm.new_department_code}
              onChange={(e) => setRoleChangeForm({ ...roleChangeForm, new_department_code: e.target.value })}
              className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-white"
            >
              {DEPARTMENTS.map((d) => (
                <option key={d} value={d}>
                  Dept: {d}
                </option>
              ))}
            </select>
            <input
              value={roleChangeForm.new_job_title}
              onChange={(e) => setRoleChangeForm({ ...roleChangeForm, new_job_title: e.target.value })}
              placeholder="Updated Job Title"
              className="rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
            />
            <select
              value={roleChangeForm.seat_code}
              onChange={(e) => setRoleChangeForm({ ...roleChangeForm, seat_code: e.target.value })}
              className="rounded border border-slate-700 bg-slate-950 px-2 py-1.5 text-white"
            >
              <option value="">No Supervisory Seat</option>
              {(org?.seats || [])
                .filter((s: any) => s.code !== "H01")
                .map((s: any) => (
                  <option key={s.code} value={s.code}>
                    {s.code} — {s.name}
                  </option>
                ))}
            </select>
          </div>
          <div className="flex flex-wrap gap-2">
            <input
              value={roleChangeForm.reason}
              onChange={(e) => setRoleChangeForm({ ...roleChangeForm, reason: e.target.value })}
              placeholder="Promotion / Demotion Reason (required, e.g. Promoted to Pod Lead for Fabric delivery)"
              required
              className="flex-1 min-w-[260px] rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
            />
            {(() => {
              const oldR = editingRoleUser.role_rank ?? getRank(editingRoleUser.org_role);
              const newR = getRank(roleChangeForm.new_org_role);
              const label =
                newR > oldR
                  ? "↑ Confirm Promotion"
                  : newR < oldR
                  ? "↓ Confirm Demotion"
                  : "⇄ Update Role & Profile";
              const btnColor =
                newR > oldR
                  ? "bg-emerald-600 hover:bg-emerald-500"
                  : newR < oldR
                  ? "bg-rose-700 hover:bg-rose-600"
                  : "bg-indigo-600 hover:bg-indigo-500";
              return (
                <button type="submit" className={`rounded px-4 py-1.5 font-semibold text-white ${btnColor}`}>
                  {label}
                </button>
              );
            })()}
          </div>
        </form>
      )}

      {/* 5. Admin / VP / HR Password Reset Strip */}
      {resetTargetUser && (
        <form onSubmit={handleAdminTempReset} className="rounded-xl border border-cyan-700/70 bg-cyan-950/20 p-4 space-y-2">
          <div className="flex items-center justify-between">
            <span className="font-semibold text-cyan-200">
              Issue Temporary Password Reset for {resetTargetUser.full_name} (@{resetTargetUser.username})
            </span>
            <button type="button" onClick={() => setResetTargetUser(null)} className="text-slate-400 hover:text-white">
              Cancel
            </button>
          </div>
          <div className="flex flex-wrap gap-2">
            <input
              type="password"
              value={tempPassword}
              onChange={(e) => setTempPassword(e.target.value)}
              placeholder="New Temporary Password (min 10 chars)"
              required
              className="flex-1 min-w-[240px] rounded border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
            />
            <button type="submit" className="rounded bg-cyan-600 px-4 py-1.5 font-medium text-white hover:bg-cyan-500">
              Set Temp Password (Force Reset on Next Login)
            </button>
          </div>
        </form>
      )}

      {/* 6. Multi-Employee Login & Role Directory */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h4 className="text-sm font-semibold text-white">
            Registered Team Logins &amp; Profiles ({(org?.employees || []).length} total • {org?.actual_employee_count ?? 0} active)
          </h4>
        </div>
        <div className="space-y-2.5">
          {(org?.employees || []).map((emp: any) => {
            const canModifyThis =
              canManageRoles &&
              emp.id !== currentUser?.user_id &&
              !emp.is_founder &&
              (currentUser?.is_founder || currentUser?.org_role === "admin" || (emp.role_rank ?? 0) < actorRank);
            return (
              <div
                key={emp.id}
                className="rounded-lg border border-slate-800 bg-slate-950/70 p-3 flex flex-wrap items-start justify-between gap-3"
              >
                <div className="space-y-1 max-w-2xl">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-semibold text-white">{emp.full_name}</span>
                    <span className="font-mono text-indigo-300">@{emp.username}</span>
                    <span className={`rounded border px-1.5 py-0.5 text-[10px] uppercase ${ROLE_BADGE_COLORS[emp.org_role] || ROLE_BADGE_COLORS.specialist}`}>
                      {emp.org_role}
                    </span>
                    <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                      {emp.department_code} • {emp.experience_band}
                    </span>
                    {(emp.seats || []).length > 0 && (
                      <span className="rounded bg-indigo-950/80 px-1.5 py-0.5 text-[10px] text-indigo-300">
                        Seats: {(emp.seats || []).join(", ")}
                      </span>
                    )}
                    {emp.must_reset_password && (
                      <span className="rounded bg-amber-950/80 px-1.5 py-0.5 text-[10px] text-amber-300">
                        First-Login PW Reset Pending
                      </span>
                    )}
                    {!emp.is_active && (
                      <span className="rounded bg-rose-950/80 px-1.5 py-0.5 text-[10px] text-rose-300">
                        Inactive
                      </span>
                    )}
                  </div>
                  <div className="text-slate-400">
                    {emp.job_title} • {emp.email}
                  </div>
                  {emp.profile_summary && (
                    <div className="text-slate-300 italic">&ldquo;{emp.profile_summary}&rdquo;</div>
                  )}
                  {(emp.skills || []).length > 0 && (
                    <div className="text-[11px] text-emerald-300">Skills: {(emp.skills || []).join(" • ")}</div>
                  )}
                </div>

                {canModifyThis && (
                  <div className="flex flex-wrap gap-1.5">
                    <button
                      type="button"
                      onClick={() => openRoleEditor(emp)}
                      className="rounded bg-indigo-600 px-2.5 py-1 text-[11px] font-medium text-white hover:bg-indigo-500"
                    >
                      Promote / Demote / Profile
                    </button>
                    <button
                      type="button"
                      onClick={() => {
                        setResetTargetUser(emp);
                        setTempPassword("");
                      }}
                      className="rounded border border-slate-700 bg-slate-900 px-2.5 py-1 text-[11px] text-slate-200 hover:bg-slate-800"
                    >
                      Reset Temp PW
                    </button>
                    <button
                      type="button"
                      onClick={() => handleToggleActive(emp)}
                      className={`rounded px-2.5 py-1 text-[11px] text-white ${
                        emp.is_active ? "bg-rose-800 hover:bg-rose-700" : "bg-emerald-700 hover:bg-emerald-600"
                      }`}
                    >
                      {emp.is_active ? "Deactivate" : "Reactivate"}
                    </button>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* 7. Immutable Promotion / Demotion / Login Audit History */}
      {roleHistory.length > 0 && (
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2">
          <h4 className="text-sm font-semibold text-white">
            Promotion, Demotion &amp; Role Assignment Audit Log ({roleHistory.length})
          </h4>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[11px]">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="p-2">Action</th>
                  <th className="p-2">Details</th>
                  <th className="p-2">Timestamp</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60">
                {roleHistory.slice(0, 20).map((ev: any) => (
                  <tr key={ev.id}>
                    <td className="p-2 font-mono uppercase text-indigo-300">{ev.action}</td>
                    <td className="p-2 text-slate-300">
                      {ev.metadata?.transition
                        ? `${ev.metadata.target_name} (@${ev.metadata.target_username}): ${ev.metadata.old_role} -> ${ev.metadata.new_role} by ${ev.metadata.actor_name} (${ev.metadata.reason})`
                        : ev.metadata?.username
                        ? `Created @${ev.metadata.username} (${ev.metadata.org_role} in ${ev.metadata.department_code})`
                        : JSON.stringify(ev.metadata)}
                    </td>
                    <td className="p-2 text-slate-400">{ev.created_at}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
