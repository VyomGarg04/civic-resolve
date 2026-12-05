"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Search } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PriorityBadge, StatusBadge } from "@/components/ui/badges";
import { apiFetch } from "@/lib/api";
import type { ComplaintSummary } from "@/lib/types";

export default function CitizenTrackPage() {
  const [complaints, setComplaints] = useState<ComplaintSummary[]>([]);
  const [query, setQuery] = useState("");

  useEffect(() => {
    apiFetch<ComplaintSummary[]>("/complaints").then(setComplaints).catch(() => {});
  }, []);

  const filtered = complaints.filter(
    (c) =>
      c.reference_code.toLowerCase().includes(query.toLowerCase()) ||
      c.title.toLowerCase().includes(query.toLowerCase())
  );

  return (
    <AppShell
      title="Track Complaints"
      subtitle="Search by reference code or title to inspect live resolution progress"
    >
      <div className="mb-5 rounded-xl border border-slate-200 bg-white p-4 text-xs text-slate-600">
        <strong className="text-slate-900">Status Lifecycle Guide:</strong>{" "}
        <span className="font-medium text-slate-800">Submitted</span> &rarr;{" "}
        <span className="font-medium text-amber-800">Under Review</span> (Officer verifies AI details) &rarr;{" "}
        <span className="font-medium text-sky-800">Assigned</span> &rarr;{" "}
        <span className="font-medium text-blue-800">In Progress</span> (Field crew working) &rarr;{" "}
        <span className="font-medium text-amber-900">Awaiting Verification</span> (Proof uploaded) &rarr;{" "}
        <span className="font-medium text-emerald-800">Resolved</span> (Verified closed).
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-5">
        <div className="relative max-w-md mb-5">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search reference (e.g. CR-2026-) or keyword..."
            className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-2 text-sm"
          />
        </div>

        <div className="space-y-3">
          {filtered.map((c) => (
            <div
              key={c.id}
              className="border border-slate-200 rounded-lg p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-3 hover:bg-slate-50"
            >
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-mono text-xs font-semibold text-teal-800">
                    {c.reference_code}
                  </span>
                  <StatusBadge status={c.status} />
                  <PriorityBadge priority={c.priority} />
                </div>
                <h3 className="font-medium text-slate-900 mt-1">{c.title}</h3>
                <p className="text-xs text-slate-500 mt-0.5">
                  Updated: {new Date(c.updated_at).toLocaleString()}
                </p>
              </div>
              <Link
                href={`/citizen/complaints/${c.id}`}
                className="inline-flex items-center justify-center rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-white"
              >
                Open Timeline &rarr;
              </Link>
            </div>
          ))}
        </div>
      </div>
    </AppShell>
  );
}
