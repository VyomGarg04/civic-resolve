"use client";

import React, { useEffect, useState } from "react";
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  FolderKanban,
  RotateCcw,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/layout/AppShell";
import { apiFetch } from "@/lib/api";

interface AdminAnalytics {
  total_volume: number;
  open_cases: number;
  resolved_cases: number;
  reopened_cases: number;
  pending_verification: number;
  by_ward: { name: string; count: number }[];
  by_category: { name: string; count: number }[];
  department_performance: { name: string; total: number; resolved: number; open: number }[];
  trends: { date: string; count: number }[];
}

export default function AdminDashboardPage() {
  const [data, setData] = useState<AdminAnalytics | null>(null);

  useEffect(() => {
    apiFetch<AdminAnalytics>("/analytics/admin").then(setData).catch(() => {});
  }, []);

  return (
    <AppShell
      title="Administrator Dashboard"
      subtitle="System-wide municipal grievance volume, department performance, and trends"
    >
      <div className="grid grid-cols-2 lg:grid-cols-5 gap-4 mb-6">
        <Kpi label="Total Volume" value={data?.total_volume ?? 0} icon={<FolderKanban className="h-4 w-4 text-teal-700" />} />
        <Kpi label="Open Cases" value={data?.open_cases ?? 0} icon={<Clock className="h-4 w-4 text-amber-600" />} />
        <Kpi label="Resolved Cases" value={data?.resolved_cases ?? 0} icon={<CheckCircle2 className="h-4 w-4 text-emerald-600" />} />
        <Kpi label="Reopened Cases" value={data?.reopened_cases ?? 0} icon={<RotateCcw className="h-4 w-4 text-orange-600" />} />
        <Kpi label="Pending Verify" value={data?.pending_verification ?? 0} icon={<AlertCircle className="h-4 w-4 text-sky-700" />} />
      </div>

      <div className="grid lg:grid-cols-2 gap-6 mb-6">
        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="font-semibold text-slate-900 text-sm mb-4">Department Performance (Open vs Resolved)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.department_performance || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="open" fill="#d97706" name="Open" radius={[4, 4, 0, 0]} />
                <Bar dataKey="resolved" fill="#16a34a" name="Resolved" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="font-semibold text-slate-900 text-sm mb-4">Complaint Trends Over Time</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data?.trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="count" stroke="#0f766e" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="font-semibold text-slate-900 text-sm mb-4">Ward-wise Complaint Distribution</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.by_ward || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0284c7" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="font-semibold text-slate-900 text-sm mb-4">Category Distribution</h2>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.by_category || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" tick={{ fontSize: 10 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="count" fill="#0f766e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </AppShell>
  );
}

function Kpi({ label, value, icon }: { label: string; value: number; icon: React.ReactNode }) {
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
