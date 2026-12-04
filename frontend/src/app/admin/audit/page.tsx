"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/layout/AppShell";
import { apiFetch } from "@/lib/api";

interface AuditLog {
  id: string;
  actor_user_id?: string | null;
  action: string;
  entity_type: string;
  entity_id: string;
  old_values?: Record<string, unknown> | null;
  new_values?: Record<string, unknown> | null;
  created_at: string;
}

export default function AuditHistoryPage() {
  const [logs, setLogs] = useState<AuditLog[]>([]);
  const [entityFilter, setEntityFilter] = useState("");

  useEffect(() => {
    const qs = entityFilter ? `?entity_type=${encodeURIComponent(entityFilter)}` : "";
    apiFetch<AuditLog[]>(`/admin/audit-logs${qs}`).then(setLogs).catch(() => {});
  }, [entityFilter]);

  return (
    <AppShell
      title="System Audit History"
      subtitle="Immutable trail of authentication, triage overrides, merges, assignments, and closures"
    >
      <div className="bg-white border border-slate-200 rounded-xl p-5">
        <div className="flex items-center justify-between mb-4">
          <h2 className="font-semibold text-slate-900">Audit Events ({logs.length})</h2>
          <select
            value={entityFilter}
            onChange={(e) => setEntityFilter(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs bg-white"
          >
            <option value="">All Entity Types</option>
            <option value="complaint">complaint</option>
            <option value="complaint_merge">complaint_merge</option>
            <option value="duplicate_suggestion">duplicate_suggestion</option>
            <option value="user">user</option>
            <option value="routing_rule">routing_rule</option>
          </select>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-xs text-left">
            <thead className="uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-2 pr-3">Timestamp</th>
                <th className="py-2 pr-3">Action</th>
                <th className="py-2 pr-3">Entity</th>
                <th className="py-2 pr-3">Entity ID</th>
                <th className="py-2">New Values</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="py-2.5 pr-3 text-slate-500 whitespace-nowrap">
                    {new Date(l.created_at).toLocaleString()}
                  </td>
                  <td className="py-2.5 pr-3 font-semibold text-slate-900">{l.action}</td>
                  <td className="py-2.5 pr-3 font-mono text-teal-800">{l.entity_type}</td>
                  <td className="py-2.5 pr-3 font-mono text-slate-500">{l.entity_id.slice(0, 12)}...</td>
                  <td className="py-2.5 font-mono text-[11px] text-slate-600 max-w-md truncate">
                    {l.new_values ? JSON.stringify(l.new_values) : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
