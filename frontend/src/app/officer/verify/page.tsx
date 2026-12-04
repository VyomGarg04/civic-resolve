"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CheckCircle2, XCircle } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { StatusBadge } from "@/components/ui/badges";
import { apiFetch, ApiError, mediaUrl } from "@/lib/api";
import type { ComplaintDetail, ComplaintSummary } from "@/lib/types";

export default function ResolutionVerificationPage() {
  const [cases, setCases] = useState<ComplaintDetail[]>([]);
  const [rejectionReasons, setRejectionReasons] = useState<Record<string, string>>({});
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = async () => {
    try {
      const list = await apiFetch<ComplaintSummary[]>("/complaints");
      const awaiting = list.filter(
        (c) => c.status === "Awaiting Verification" || c.status === "Resolution Submitted"
      );
      const details = await Promise.all(
        awaiting.map((c) => apiFetch<ComplaintDetail>(`/complaints/${c.id}`))
      );
      setCases(details);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to load verification queue");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const verify = async (complaintId: string, evidenceId: string | undefined, approve: boolean) => {
    setMsg("");
    setErr("");
    try {
      await apiFetch(`/officer/complaints/${complaintId}/verify-resolution`, {
        method: "POST",
        body: JSON.stringify({
          resolution_evidence_id: evidenceId || null,
          approve,
          rejection_reason: approve ? null : rejectionReasons[complaintId] || "Insufficient evidence",
          remarks: approve ? "Verified and closed by Ward Officer" : undefined,
        }),
      });
      setMsg(approve ? "Resolution verified and complaint closed." : "Resolution evidence rejected.");
      load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Verification action failed");
    }
  };

  return (
    <AppShell
      title="Resolution Verification"
      subtitle="Inspect submitted resolution evidence before approving final closure"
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

      {cases.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-xl p-10 text-center text-sm text-slate-500">
          No complaints are currently awaiting resolution verification.
        </div>
      ) : (
        <div className="space-y-5">
          {cases.map((c) => {
            const latestEv = c.resolution_evidence[c.resolution_evidence.length - 1];
            return (
              <div key={c.id} className="bg-white border border-slate-200 rounded-xl p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <span className="font-mono text-xs text-teal-800 mr-2">{c.reference_code}</span>
                    <Link href={`/officer/complaints/${c.id}`} className="font-semibold text-slate-900 hover:underline">
                      {c.title}
                    </Link>
                  </div>
                  <StatusBadge status={c.status} />
                </div>

                {latestEv && (
                  <div className="rounded-lg bg-slate-50 border border-slate-200 p-4 text-sm space-y-2">
                    <div className="font-medium text-slate-900">{latestEv.description}</div>
                    <a
                      href={mediaUrl(latestEv.file_url)}
                      target="_blank"
                      rel="noreferrer"
                      className="text-xs font-semibold text-teal-700 hover:underline inline-block"
                    >
                      Open Submitted Evidence File &rarr;
                    </a>
                  </div>
                )}

                <div className="flex flex-col sm:flex-row gap-3 items-stretch sm:items-center">
                  <button
                    onClick={() => verify(c.id, latestEv?.id, true)}
                    className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-emerald-700 px-4 py-2 text-xs font-semibold text-white hover:bg-emerald-800"
                  >
                    <CheckCircle2 className="h-4 w-4" />
                    Approve &amp; Mark Resolved
                  </button>
                  <input
                    type="text"
                    value={rejectionReasons[c.id] || ""}
                    onChange={(e) =>
                      setRejectionReasons({ ...rejectionReasons, [c.id]: e.target.value })
                    }
                    placeholder="Reason if rejecting evidence..."
                    className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-xs"
                  />
                  <button
                    onClick={() => verify(c.id, latestEv?.id, false)}
                    className="inline-flex items-center justify-center gap-1.5 rounded-lg border border-red-300 bg-red-50 px-4 py-2 text-xs font-semibold text-red-700 hover:bg-red-100"
                  >
                    <XCircle className="h-4 w-4" />
                    Reject Evidence
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      )}
    </AppShell>
  );
}
