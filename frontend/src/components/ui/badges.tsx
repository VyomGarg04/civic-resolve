import React from "react";
import type { ComplaintStatus, PriorityLevel } from "@/lib/types";

export function StatusBadge({ status }: { status: ComplaintStatus }) {
  const styles: Record<ComplaintStatus, string> = {
    Submitted: "bg-slate-100 text-slate-800 border-slate-300",
    "Under Review": "bg-amber-50 text-amber-900 border-amber-300",
    Assigned: "bg-sky-50 text-sky-900 border-sky-300",
    "In Progress": "bg-blue-50 text-blue-900 border-blue-300",
    "Resolution Submitted": "bg-teal-50 text-teal-900 border-teal-300",
    "Awaiting Verification": "bg-amber-100 text-amber-950 border-amber-400",
    Resolved: "bg-emerald-50 text-emerald-900 border-emerald-300",
    Rejected: "bg-rose-50 text-rose-900 border-rose-300",
    Reopened: "bg-orange-50 text-orange-900 border-orange-300",
    "On Hold": "bg-neutral-100 text-neutral-800 border-neutral-300",
  };

  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-xs font-medium ${
        styles[status] || "bg-slate-100 text-slate-800 border-slate-300"
      }`}
    >
      {status}
    </span>
  );
}

export function PriorityBadge({ priority }: { priority: PriorityLevel }) {
  const styles: Record<PriorityLevel, string> = {
    low: "bg-slate-100 text-slate-700 border-slate-300",
    medium: "bg-amber-50 text-amber-900 border-amber-300",
    high: "bg-orange-100 text-orange-950 border-orange-300",
    critical: "bg-red-100 text-red-900 border-red-300",
  };

  return (
    <span
      className={`inline-flex items-center rounded-md border px-2 py-0.5 text-[11px] font-semibold uppercase tracking-wide ${
        styles[priority] || styles.medium
      }`}
    >
      {priority}
    </span>
  );
}
