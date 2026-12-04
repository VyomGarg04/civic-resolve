"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/layout/AppShell";
import { PriorityBadge, StatusBadge } from "@/components/ui/badges";
import { apiFetch, ApiError } from "@/lib/api";
import type { ComplaintSummary, Department } from "@/lib/types";

export default function DepartmentAssignmentPage() {
  const [complaints, setComplaints] = useState<ComplaintSummary[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);
  const [selectedDept, setSelectedDept] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = async () => {
    try {
      const [cList, dList] = await Promise.all([
        apiFetch<ComplaintSummary[]>("/complaints"),
        apiFetch<Department[]>("/officer/departments"),
      ]);
      setComplaints(cList.filter((c) => !c.merged_into_id));
      setDepartments(dList);
      const defaults: Record<string, string> = {};
      cList.forEach((c) => {
        defaults[c.id] = c.department_id || c.suggested_department_id || (dList[0]?.id ?? "");
      });
      setSelectedDept(defaults);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to load assignments");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const assignNow = async (complaintId: string) => {
    setMsg("");
    setErr("");
    try {
      await apiFetch(`/officer/complaints/${complaintId}/assign`, {
        method: "POST",
        body: JSON.stringify({
          department_id: selectedDept[complaintId],
          reason: "Officer assignment from triage queue",
        }),
      });
      setMsg("Department assignment updated.");
      load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Assignment failed");
    }
  };

  return (
    <AppShell
      title="Department Assignment"
      subtitle="Confirm auto-suggested departments or manually reassign complaints"
    >
      {msg && (
        <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-800">
          {msg}
        </div>
      )}
      {err && (
        <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-700">
          {err}
        </div>
      )}

      <div className="bg-white border border-slate-200 rounded-xl p-5 overflow-x-auto">
        <table className="w-full text-sm text-left">
          <thead className="text-xs uppercase text-slate-500 border-b border-slate-200">
            <tr>
              <th className="py-2.5 pr-3">Ref</th>
              <th className="py-2.5 pr-3">Issue</th>
              <th className="py-2.5 pr-3">Priority</th>
              <th className="py-2.5 pr-3">Status</th>
              <th className="py-2.5 pr-3">Target Department</th>
              <th className="py-2.5">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {complaints.map((c) => (
              <tr key={c.id}>
                <td className="py-3 pr-3 font-mono text-xs">{c.reference_code}</td>
                <td className="py-3 pr-3 max-w-xs truncate">
                  <Link href={`/officer/complaints/${c.id}`} className="font-medium text-slate-900 hover:underline">
                    {c.title}
                  </Link>
                </td>
                <td className="py-3 pr-3"><PriorityBadge priority={c.priority} /></td>
                <td className="py-3 pr-3"><StatusBadge status={c.status} /></td>
                <td className="py-3 pr-3">
                  <select
                    value={selectedDept[c.id] || ""}
                    onChange={(e) => setSelectedDept({ ...selectedDept, [c.id]: e.target.value })}
                    className="rounded-md border border-slate-300 px-2 py-1.5 text-xs bg-white"
                  >
                    {departments.map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.name} {c.suggested_department_id === d.id ? "(Suggested)" : ""}
                      </option>
                    ))}
                  </select>
                </td>
                <td className="py-3">
                  <button
                    onClick={() => assignNow(c.id)}
                    className="rounded-md bg-teal-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-800"
                  >
                    Assign
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </AppShell>
  );
}
