"use client";

import React, { useEffect, useState } from "react";
import { Check, X } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PriorityBadge, StatusBadge } from "@/components/ui/badges";
import { apiFetch, ApiError } from "@/lib/api";
import type { DuplicateSuggestion } from "@/lib/types";

export default function DuplicateVerificationPage() {
  const [suggestions, setSuggestions] = useState<DuplicateSuggestion[]>([]);
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = () => {
    apiFetch<DuplicateSuggestion[]>("/officer/duplicates?status=pending")
      .then(setSuggestions)
      .catch((e) => setErr(e instanceof ApiError ? e.message : "Failed to load duplicates"));
  };

  useEffect(() => {
    load();
  }, []);

  const handleConfirm = async (sug: DuplicateSuggestion) => {
    setMsg("");
    setErr("");
    try {
      await apiFetch(`/officer/duplicates/${sug.id}/confirm`, {
        method: "POST",
        body: JSON.stringify({
          primary_complaint_id: sug.candidate_complaint.id,
          merge_reason: "Officer verified duplicate civic issue",
        }),
      });
      setMsg(`Merged ${sug.source_complaint.reference_code} into ${sug.candidate_complaint.reference_code}.`);
      load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Merge failed");
    }
  };

  const handleReject = async (sug: DuplicateSuggestion) => {
    setMsg("");
    setErr("");
    try {
      await apiFetch(`/officer/duplicates/${sug.id}/reject`, {
        method: "POST",
        body: JSON.stringify({ reason: "Complaints represent distinct civic issues" }),
      });
      setMsg("Duplicate suggestion rejected.");
      load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Reject failed");
    }
  };

  return (
    <AppShell
      title="Duplicate Verification"
      subtitle="Compare potential duplicate complaints side by side. Merging only occurs after explicit officer confirmation."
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

      {suggestions.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-xl p-10 text-center text-sm text-slate-500">
          No pending duplicate suggestions in your ward.
        </div>
      ) : (
        <div className="space-y-6">
          {suggestions.map((sug) => (
            <div key={sug.id} className="bg-white border border-slate-200 rounded-xl p-6">
              <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-200">
                <div>
                  <span className="text-xs font-semibold uppercase tracking-wider text-amber-700 bg-amber-50 border border-amber-200 px-2.5 py-1 rounded-full">
                    Similarity: {(sug.similarity_score * 100).toFixed(0)}%
                    {sug.distance_meters !== null && sug.distance_meters !== undefined
                      ? ` · ${sug.distance_meters}m apart`
                      : ""}
                  </span>
                  <ul className="flex flex-wrap gap-2 mt-2">
                    {sug.match_reasons.map((r, i) => (
                      <li key={i} className="text-xs bg-slate-100 text-slate-700 px-2 py-0.5 rounded">
                        {r}
                      </li>
                    ))}
                  </ul>
                </div>
                <div className="flex items-center gap-2">
                  <button
                    onClick={() => handleConfirm(sug)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-teal-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-teal-800"
                  >
                    <Check className="h-3.5 w-3.5" />
                    Confirm &amp; Merge
                  </button>
                  <button
                    onClick={() => handleReject(sug)}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 px-3.5 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                  >
                    <X className="h-3.5 w-3.5" />
                    Reject
                  </button>
                </div>
              </div>

              <div className="grid md:grid-cols-2 gap-4 mt-4">
                <ComplaintSideCard label="Primary Candidate (Earlier)" complaint={sug.candidate_complaint} />
                <ComplaintSideCard label="Newer Incoming Report" complaint={sug.source_complaint} />
              </div>
            </div>
          ))}
        </div>
      )}
    </AppShell>
  );
}

function ComplaintSideCard({
  label,
  complaint,
}: {
  label: string;
  complaint: DuplicateSuggestion["source_complaint"];
}) {
  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-2">
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-semibold uppercase text-slate-500">{label}</span>
        <span className="font-mono text-xs text-teal-800">{complaint.reference_code}</span>
      </div>
      <h3 className="font-semibold text-slate-900 text-sm">{complaint.title}</h3>
      <div className="flex items-center gap-2">
        <StatusBadge status={complaint.status} />
        <PriorityBadge priority={complaint.priority} />
      </div>
      <p className="text-xs text-slate-700">{complaint.description}</p>
      {complaint.location?.landmark && (
        <div className="text-xs text-slate-500">
          <strong>Landmark:</strong> {complaint.location.landmark}
        </div>
      )}
      <div className="text-[11px] text-slate-400">
        Submissions: {complaint.submissions.length} · Evidence files: {complaint.evidence.length}
      </div>
    </div>
  );
}
