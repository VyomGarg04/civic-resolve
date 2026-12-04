import React from "react";
import type { ComplaintStatus, PriorityLevel } from "@/lib/types";

export function StatusBadge({ status }: { status: ComplaintStatus }) {
  const styles: Record<ComplaintStatus, string> = {
    Submitted: "bg-slate-100 text-slate-700 border-slate-300",
    "Under Review": "bg-amber-50 text-amber-800 border-amber-200",
    Assigned: "bg-sky-50 text-sky-800 border-sky-200",
    "In Progress": "bg-blue-50 text-blue-800 border-blue-200",
    "Resolution Submitted": "bg-teal-50 text-teal-800 border-teal-200",
    "Awaiting Verification": "bg-amber-100 text-amber-900 border-amber-300",
    Resolved: "bg-emerald-50 text-emerald-800 border-emerald-200",
    Rejected: "bg-rose-50 text-rose-800 border-rose-200",
    Reopened: "bg-orange-50 text-orange-800 border-orange-200",
    "On Hold": "bg-neutral-100 text-neutral-700 border-neutral-300",
  };

  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium ${
        styles[status] || "bg-slate-100 text-slate-700 border-slate-300"
      }`}
    >
      {status}
    </span>
  );
}

export function PriorityBadge({ priority }: { priority: PriorityLevel }) {
  const styles: Record<PriorityLevel, string> = {
    low: "bg-slate-100 text-slate-700 border-slate-200",
    medium: "bg-amber-50 text-amber-800 border-amber-200",
    high: "bg-orange-100 text-orange-900 border-orange-300",
    critical: "bg-red-100 text-red-800 border-red-300",
  };

  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-semibold uppercase tracking-wide ${
        styles[priority] || styles.medium
      }`}
    >
      {priority}
    </span>
  );
}
