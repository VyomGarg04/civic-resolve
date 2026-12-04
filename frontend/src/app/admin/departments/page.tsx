"use client";

import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { apiFetch, ApiError } from "@/lib/api";
import type { Department } from "@/lib/types";

export default function DepartmentManagementPage() {
  const [depts, setDepts] = useState<Department[]>([]);
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [slaHours, setSlaHours] = useState("48");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = () => apiFetch<Department[]>("/admin/departments").then(setDepts).catch(() => {});
  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await apiFetch("/admin/departments", {
        method: "POST",
        body: JSON.stringify({ code, name, sla_hours: Number(slaHours) || 48 }),
      });
      setCode("");
      setName("");
      setMsg("Department created.");
      load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to create department");
    }
  };

  return (
    <AppShell title="Department Management" subtitle="Configure municipal departments and resolution SLAs">
      {msg && <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-sm text-emerald-800">{msg}</div>}
      {err && <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-700">{err}</div>}

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="font-semibold text-slate-900 mb-3">Active Municipal Departments</h2>
          <table className="w-full text-sm text-left">
            <thead className="text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-2 pr-3">Code</th>
                <th className="py-2 pr-3">Name</th>
                <th className="py-2">SLA Target</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {depts.map((d) => (
                <tr key={d.id}>
                  <td className="py-2.5 pr-3 font-mono text-xs">{d.code}</td>
                  <td className="py-2.5 pr-3 font-medium text-slate-900">{d.name}</td>
                  <td className="py-2.5 text-xs text-slate-600">{d.sla_hours} hours</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <form onSubmit={handleCreate} className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 h-fit">
          <h3 className="font-semibold text-slate-900 text-sm">Add Department</h3>
          <input type="text" required placeholder="Code (e.g. PARK)" value={code} onChange={(e) => setCode(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
          <input type="text" required placeholder="Department Name" value={name} onChange={(e) => setName(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
          <input type="number" min={1} max={720} placeholder="SLA Hours" value={slaHours} onChange={(e) => setSlaHours(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
          <button type="submit" className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg bg-teal-700 py-2 text-xs font-semibold text-white hover:bg-teal-800">
            <Plus className="h-3.5 w-3.5" />
            Create Department
          </button>
        </form>
      </div>
    </AppShell>
  );
}
