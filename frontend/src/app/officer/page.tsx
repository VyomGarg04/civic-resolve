"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  CheckCircle2,
  ClipboardList,
  CopyCheck,
  Inbox,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/layout/AppShell";
import { PriorityBadge, StatusBadge } from "@/components/ui/badges";
import { apiFetch } from "@/lib/api";
import type { ComplaintSummary } from "@/lib/types";

interface OfficerAnalytics {
  total_received: number;
  pending_count: number;
  unassigned_count: number;
  pending_duplicates: number;
  awaiting_verification: number;
  by_category: { name: string; count: number }[];
  by_priority: { name: string; count: number }[];
  by_department: { name: string; count: number }[];
}

export default function OfficerDashboardPage() {
  const [analytics, setAnalytics] = useState<OfficerAnalytics | null>(null);
  const [complaints, setComplaints] = useState<ComplaintSummary[]>([]);
  const [statusFilter, setStatusFilter] = useState("");

  useEffect(() => {
    Promise.all([
      apiFetch<OfficerAnalytics>("/analytics/officer"),
      apiFetch<ComplaintSummary[]>("/complaints"),
    ])
      .then(([a, c]) => {
        setAnalytics(a);
        setComplaints(c);
      })
      .catch(() => {});
  }, []);

  const visible = statusFilter
    ? complaints.filter((c) => c.status === statusFilter)
    : complaints;

  return (
    <AppShell
      title="Ward Officer Dashboard"
      subtitle="Monitor ward grievances, verify AI triage, resolve duplicates, and approve closures"
    >
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4 mb-6">
        <MetricCard label="Total Received" value={analytics?.total_received ?? 0} icon={<Inbox className="h-4 w-4 text-teal-700" />} />
        <MetricCard label="Pending Cases" value={analytics?.pending_count ?? 0} icon={<ClipboardList className="h-4 w-4 text-amber-600" />} />
        <MetricCard label="Unassigned" value={analytics?.unassigned_count ?? 0} icon={<AlertTriangle className="h-4 w-4 text-orange-600" />} />
        <MetricCard label="Potential Duplicates" value={analytics?.pending_duplicates ?? 0} icon={<CopyCheck className="h-4 w-4 text-sky-700" />} />
        <MetricCard label="Awaiting Verify" value={analytics?.awaiting_verification ?? 0} icon={<CheckCircle2 className="h-4 w-4 text-emerald-600" />} />
      </div>

      <div className="grid lg:grid-cols-2 gap-6 mb-6">
        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="font-semibold text-slate-900 text-sm mb-4">Complaints by Category</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.by_category || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0f766e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="font-semibold text-slate-900 text-sm mb-4">Department Workload</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.by_department || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0284c7" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <h2 className="font-semibold text-slate-900">Ward Complaint Queue</h2>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs bg-white"
          >
            <option value="">All Statuses</option>
            <option value="Submitted">Submitted</option>
            <option value="Under Review">Under Review</option>
            <option value="Assigned">Assigned</option>
            <option value="In Progress">In Progress</option>
            <option value="Awaiting Verification">Awaiting Verification</option>
            <option value="Resolved">Resolved</option>
            <option value="Reopened">Reopened</option>
          </select>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-2.5 pr-3">Ref</th>
                <th className="py-2.5 pr-3">Title</th>
                <th className="py-2.5 pr-3">Priority</th>
                <th className="py-2.5 pr-3">Status</th>
                <th className="py-2.5 pr-3">Verified</th>
                <th className="py-2.5">Review</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {visible.map((c) => (
                <tr key={c.id} className="hover:bg-slate-50">
                  <td className="py-3 pr-3 font-mono text-xs text-slate-600">{c.reference_code}</td>
                  <td className="py-3 pr-3 font-medium text-slate-900 max-w-xs truncate">{c.title}</td>
                  <td className="py-3 pr-3"><PriorityBadge priority={c.priority} /></td>
                  <td className="py-3 pr-3"><StatusBadge status={c.status} /></td>
                  <td className="py-3 pr-3 text-xs">
                    {c.officer_verified ? (
                      <span className="text-emerald-700 font-medium">Yes</span>
                    ) : (
                      <span className="text-amber-700 font-medium">Pending</span>
                    )}
                  </td>
                  <td className="py-3">
                    <Link
                      href={`/officer/complaints/${c.id}`}
                      className="text-xs font-semibold text-teal-700 hover:underline"
                    >
                      Open Review &rarr;
                    </Link>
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

function MetricCard({ label, value, icon }: { label: string; value: number; icon: React.ReactNode }) {
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-4">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-medium text-slate-500 uppercase">{label}</span>
        {icon}
      </div>
      <div className="text-2xl font-bold text-slate-900 mt-1">{value}</div>
    </div>
  );
}
