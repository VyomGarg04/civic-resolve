"use client";

import React, { useEffect, useState } from "react";
import { UserPlus } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { apiFetch, ApiError } from "@/lib/api";
import type { Department, RoleName, UserProfile, Ward } from "@/lib/types";

export default function UserManagementPage() {
  const [users, setUsers] = useState<UserProfile[]>([]);
  const [wards, setWards] = useState<Ward[]>([]);
  const [depts, setDepts] = useState<Department[]>([]);
  const [roleFilter, setRoleFilter] = useState("");

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<RoleName>("officer");
  const [wardId, setWardId] = useState("");
  const [deptId, setDeptId] = useState("");
  const [designation, setDesignation] = useState("Ward Grievance Officer");

  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = async () => {
    const qs = roleFilter ? `?role=${roleFilter}` : "";
    const [uList, wList, dList] = await Promise.all([
      apiFetch<UserProfile[]>(`/admin/users${qs}`),
      apiFetch<Ward[]>("/admin/wards"),
      apiFetch<Department[]>("/admin/departments"),
    ]);
    setUsers(uList);
    setWards(wList);
    setDepts(dList);
    if (!wardId && wList[0]) setWardId(wList[0].id);
  };

  useEffect(() => {
    load().catch(() => {});
  }, [roleFilter]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await apiFetch("/admin/users", {
        method: "POST",
        body: JSON.stringify({
          full_name: fullName,
          email,
          password,
          role,
          ward_id: role === "officer" ? wardId || null : null,
          department_id: role === "officer" ? deptId || null : null,
          designation,
        }),
      });
      setFullName("");
      setEmail("");
      setPassword("");
      setMsg("User account created.");
      load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to create user");
    }
  };

  const toggleActive = async (u: UserProfile) => {
    await apiFetch(`/admin/users/${u.id}`, {
      method: "PATCH",
      body: JSON.stringify({ is_active: !u.is_active }),
    });
    load();
  };

  return (
    <AppShell title="User & Officer Management" subtitle="Manage citizens, ward officers, and administrators">
      {msg && <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-sm text-emerald-800">{msg}</div>}
      {err && <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-700">{err}</div>}

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-5 overflow-x-auto">
          <div className="flex items-center justify-between mb-3">
            <h2 className="font-semibold text-slate-900">Accounts ({users.length})</h2>
            <select value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)} className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-xs bg-white">
              <option value="">All Roles</option>
              <option value="citizen">Citizen</option>
              <option value="staff">Department Staff</option>
              <option value="officer">Officer</option>
              <option value="admin">Admin</option>
            </select>
          </div>

          <table className="w-full text-xs text-left">
            <thead className="uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-2 pr-3">Name</th>
                <th className="py-2 pr-3">Email</th>
                <th className="py-2 pr-3">Role</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5 pr-3 font-medium text-slate-900">{u.full_name}</td>
                  <td className="py-2.5 pr-3 text-slate-600">{u.email}</td>
                  <td className="py-2.5 pr-3 uppercase font-semibold text-teal-800">{u.role}</td>
                  <td className="py-2.5 pr-3">
                    {u.is_active ? (
                      <span className="text-emerald-700 font-medium">Active</span>
                    ) : (
                      <span className="text-rose-700 font-medium">Disabled</span>
                    )}
                  </td>
                  <td className="py-2.5">
                    <button
                      onClick={() => toggleActive(u)}
                      className="rounded border border-slate-300 px-2 py-1 text-[11px] font-medium hover:bg-slate-50"
                    >
                      {u.is_active ? "Deactivate" : "Activate"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <form onSubmit={handleCreate} className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 h-fit">
          <h3 className="font-semibold text-slate-900 text-sm">Provision Officer / Admin</h3>
          <input type="text" required placeholder="Full Name" value={fullName} onChange={(e) => setFullName(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
          <input type="email" required placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
          <input type="password" required minLength={8} placeholder="Password (min 8)" value={password} onChange={(e) => setPassword(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
          <select value={role} onChange={(e) => setRole(e.target.value as RoleName)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white">
            <option value="officer">Ward Grievance Officer</option>
            <option value="staff">Department Field Staff</option>
            <option value="admin">Administrator</option>
            <option value="citizen">Citizen</option>
          </select>
          {(role === "officer" || role === "staff") && (
            <>
              <select value={wardId} onChange={(e) => setWardId(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white">
                {wards.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
              </select>
              <select value={deptId} onChange={(e) => setDeptId(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white">
                <option value="">All Departments (Ward Officer)</option>
                {depts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
              </select>
              <input type="text" placeholder="Designation" value={designation} onChange={(e) => setDesignation(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
            </>
          )}
          <button type="submit" className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg bg-teal-700 py-2 text-xs font-semibold text-white hover:bg-teal-800">
            <UserPlus className="h-3.5 w-3.5" /> Create Account
          </button>
        </form>
      </div>
    </AppShell>
  );
}
