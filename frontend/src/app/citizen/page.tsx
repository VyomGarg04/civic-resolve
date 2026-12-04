"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CheckCircle2, Clock, FilePlus2, ListChecks } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { ComplaintMap } from "@/components/map/ComplaintMap";
import { PriorityBadge, StatusBadge } from "@/components/ui/badges";
import { apiFetch } from "@/lib/api";
import type { Category, ComplaintSummary, MapMarker } from "@/lib/types";

interface CitizenAnalytics {
  total: number;
  active: number;
  resolved: number;
}

export default function CitizenDashboardPage() {
  const [stats, setStats] = useState<CitizenAnalytics>({ total: 0, active: 0, resolved: 0 });
  const [complaints, setComplaints] = useState<ComplaintSummary[]>([]);
  const [markers, setMarkers] = useState<MapMarker[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [selectedCat, setSelectedCat] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      apiFetch<CitizenAnalytics>("/analytics/citizen"),
      apiFetch<ComplaintSummary[]>("/complaints"),
      apiFetch<MapMarker[]>("/complaints/map"),
      apiFetch<Category[]>("/complaints/categories"),
    ])
      .then(([s, c, m, cats]) => {
        setStats(s);
        setComplaints(c);
        setMarkers(m);
        setCategories(cats);
      })
      .finally(() => setLoading(false));
  }, []);

  const filteredMarkers = selectedCat
    ? markers.filter((m) => m.category_id === selectedCat)
    : markers;

  return (
    <AppShell
      title="Citizen Dashboard"
      subtitle="Track your submitted civic grievances and view neighborhood complaint locations"
    >
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-6">
        <KpiCard
          label="Total Submitted"
          value={stats.total}
          icon={<ListChecks className="h-5 w-5 text-teal-700" />}
        />
        <KpiCard
          label="Active Complaints"
          value={stats.active}
          icon={<Clock className="h-5 w-5 text-amber-600" />}
        />
        <KpiCard
          label="Verified Resolved"
          value={stats.resolved}
          icon={<CheckCircle2 className="h-5 w-5 text-emerald-600" />}
        />
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-5">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold text-slate-900">My Complaints</h2>
            <Link
              href="/citizen/submit"
              className="inline-flex items-center gap-1.5 rounded-lg bg-teal-700 px-3 py-1.5 text-xs font-semibold text-white hover:bg-teal-800"
            >
              <FilePlus2 className="h-3.5 w-3.5" />
              New Complaint
            </Link>
          </div>

          {loading ? (
            <p className="text-sm text-slate-500 py-8 text-center">Loading complaints...</p>
          ) : complaints.length === 0 ? (
            <div className="text-center py-10 text-sm text-slate-500">
              You have not submitted any complaints yet.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs uppercase text-slate-500 border-b border-slate-200">
                  <tr>
                    <th className="py-2.5 pr-3">Ref</th>
                    <th className="py-2.5 pr-3">Issue</th>
                    <th className="py-2.5 pr-3">Priority</th>
                    <th className="py-2.5 pr-3">Status</th>
                    <th className="py-2.5">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {complaints.map((c) => (
                    <tr key={c.id} className="hover:bg-slate-50">
                      <td className="py-3 pr-3 font-mono text-xs text-slate-600">
                        {c.reference_code}
                      </td>
                      <td className="py-3 pr-3 font-medium text-slate-900 max-w-xs truncate">
                        {c.title}
                      </td>
                      <td className="py-3 pr-3">
                        <PriorityBadge priority={c.priority} />
                      </td>
                      <td className="py-3 pr-3">
                        <StatusBadge status={c.status} />
                      </td>
                      <td className="py-3">
                        <Link
                          href={`/citizen/complaints/${c.id}`}
                          className="text-xs font-semibold text-teal-700 hover:underline"
                        >
                          View Details
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <div className="flex items-center justify-between gap-2 mb-3">
            <h2 className="font-semibold text-slate-900 text-sm">Complaint Locations</h2>
            <select
              value={selectedCat}
              onChange={(e) => setSelectedCat(e.target.value)}
              className="rounded-md border border-slate-300 px-2 py-1 text-xs bg-white"
            >
              <option value="">All Categories</option>
              {categories.map((cat) => (
                <option key={cat.id} value={cat.id}>
                  {cat.name}
                </option>
              ))}
            </select>
          </div>
          <ComplaintMap markers={filteredMarkers} height="340px" />
          <p className="text-[11px] text-slate-500 mt-2">
            Showing {filteredMarkers.length} geo-located municipal complaints (citizen PII excluded).
          </p>
        </div>
      </div>
    </AppShell>
  );
}

function KpiCard({
  label,
  value,
  icon,
}: {
  label: string;
  value: number;
  icon: React.ReactNode;
}) {
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-5 flex items-center justify-between">
      <div>
        <div className="text-xs font-medium text-slate-500 uppercase tracking-wider">{label}</div>
        <div className="text-2xl font-bold text-slate-900 mt-1">{value}</div>
      </div>
      <div className="h-10 w-10 rounded-lg bg-slate-50 border border-slate-200 flex items-center justify-center">
        {icon}
      </div>
    </div>
  );
}
