"use client";

import React, { useEffect, useState } from "react";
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
import { ComplaintMap } from "@/components/map/ComplaintMap";
import { apiFetch } from "@/lib/api";
import type { Category, Department, MapMarker, Ward } from "@/lib/types";

interface AdminAnalytics {
  total_volume: number;
  open_cases: number;
  resolved_cases: number;
  reopened_cases: number;
  pending_verification: number;
  by_ward: { name: string; count: number }[];
  by_category: { name: string; count: number }[];
}

export default function AdminAnalyticsPage() {
  const [wards, setWards] = useState<Ward[]>([]);
  const [depts, setDepts] = useState<Department[]>([]);
  const [cats, setCats] = useState<Category[]>([]);
  const [markers, setMarkers] = useState<MapMarker[]>([]);
  const [data, setData] = useState<AdminAnalytics | null>(null);

  const [wardId, setWardId] = useState("");
  const [deptId, setDeptId] = useState("");
  const [catId, setCatId] = useState("");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");

  useEffect(() => {
    Promise.all([
      apiFetch<Ward[]>("/admin/wards"),
      apiFetch<Department[]>("/admin/departments"),
      apiFetch<Category[]>("/complaints/categories"),
      apiFetch<MapMarker[]>("/complaints/map"),
    ])
      .then(([w, d, c, m]) => {
        setWards(w);
        setDepts(d);
        setCats(c);
        setMarkers(m);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    const params = new URLSearchParams();
    if (wardId) params.set("ward_id", wardId);
    if (deptId) params.set("department_id", deptId);
    if (catId) params.set("category_id", catId);
    if (status) params.set("status", status);
    if (priority) params.set("priority", priority);
    const qs = params.toString();
    apiFetch<AdminAnalytics>(`/analytics/admin${qs ? `?${qs}` : ""}`)
      .then(setData)
      .catch(() => {});
  }, [wardId, deptId, catId, status, priority]);

  return (
    <AppShell
      title="System Analytics & Reports"
      subtitle="Filter municipal grievance metrics by ward, department, category, status, and priority"
    >
      <div className="bg-white border border-slate-200 rounded-xl p-4 mb-6 grid grid-cols-2 md:grid-cols-5 gap-3">
        <select value={wardId} onChange={(e) => setWardId(e.target.value)} className="rounded-lg border border-slate-300 px-2.5 py-2 text-xs bg-white">
          <option value="">All Wards</option>
          {wards.map((w) => (
            <option key={w.id} value={w.id}>{w.name}</option>
          ))}
        </select>
        <select value={deptId} onChange={(e) => setDeptId(e.target.value)} className="rounded-lg border border-slate-300 px-2.5 py-2 text-xs bg-white">
          <option value="">All Departments</option>
          {depts.map((d) => (
            <option key={d.id} value={d.id}>{d.name}</option>
          ))}
        </select>
        <select value={catId} onChange={(e) => setCatId(e.target.value)} className="rounded-lg border border-slate-300 px-2.5 py-2 text-xs bg-white">
          <option value="">All Categories</option>
          {cats.map((c) => (
            <option key={c.id} value={c.id}>{c.name}</option>
          ))}
        </select>
        <select value={status} onChange={(e) => setStatus(e.target.value)} className="rounded-lg border border-slate-300 px-2.5 py-2 text-xs bg-white">
          <option value="">All Statuses</option>
          <option value="Submitted">Submitted</option>
          <option value="Under Review">Under Review</option>
          <option value="Assigned">Assigned</option>
          <option value="In Progress">In Progress</option>
          <option value="Awaiting Verification">Awaiting Verification</option>
          <option value="Resolved">Resolved</option>
          <option value="Reopened">Reopened</option>
        </select>
        <select value={priority} onChange={(e) => setPriority(e.target.value)} className="rounded-lg border border-slate-300 px-2.5 py-2 text-xs bg-white">
          <option value="">All Priorities</option>
          <option value="low">Low</option>
          <option value="medium">Medium</option>
          <option value="high">High</option>
          <option value="critical">Critical</option>
        </select>
      </div>

      <div className="grid lg:grid-cols-2 gap-6 mb-6">
        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="font-semibold text-slate-900 text-sm mb-3">
            Filtered Category Breakdown (Total: {data?.total_volume ?? 0})
          </h2>
          <div className="h-64">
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

        <div className="bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="font-semibold text-slate-900 text-sm mb-3">City-wide Grievance Map</h2>
          <ComplaintMap markers={markers} height="256px" />
        </div>
      </div>
    </AppShell>
  );
}
