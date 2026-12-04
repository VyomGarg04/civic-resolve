"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { RotateCcw } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PriorityBadge, StatusBadge } from "@/components/ui/badges";
import { apiFetch, ApiError, mediaUrl } from "@/lib/api";
import type { ComplaintDetail } from "@/lib/types";

export default function CitizenComplaintDetailPage() {
  const params = useParams<{ id: string }>();
  const [complaint, setComplaint] = useState<ComplaintDetail | null>(null);
  const [reopenReason, setReopenReason] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const load = () => {
    apiFetch<ComplaintDetail>(`/complaints/${params.id}`)
      .then(setComplaint)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load complaint"));
  };

  useEffect(() => {
    if (params.id) load();
  }, [params.id]);

  const handleReopen = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setMessage("");
    try {
      const updated = await apiFetch<ComplaintDetail>(`/complaints/${params.id}/reopen`, {
        method: "POST",
        body: JSON.stringify({ reason: reopenReason }),
      });
      setComplaint(updated);
      setReopenReason("");
      setMessage("Complaint reopened for officer review.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to reopen complaint");
    }
  };

  return (
    <AppShell
      title={complaint ? `${complaint.reference_code} — ${complaint.title}` : "Complaint Details"}
      subtitle="View your original submission, AI triage summary, timeline, and resolution evidence"
    >
      {error && (
        <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}
      {message && (
        <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {message}
        </div>
      )}

      {!complaint ? (
        <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-sm text-slate-500">
          Loading complaint details...
        </div>
      ) : (
        <div className="grid lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-6">
            <div className="bg-white border border-slate-200 rounded-xl p-6">
              <div className="flex flex-wrap items-center gap-2 mb-3">
                <StatusBadge status={complaint.status} />
                <PriorityBadge priority={complaint.priority} />
                {complaint.officer_verified && (
                  <span className="text-xs font-medium text-teal-700 bg-teal-50 border border-teal-200 rounded-full px-2.5 py-0.5">
                    Officer Verified
                  </span>
                )}
              </div>
              <p className="text-sm text-slate-700 leading-relaxed">{complaint.description}</p>
              {complaint.location && (
                <div className="mt-4 pt-4 border-t border-slate-100 text-xs text-slate-600 space-y-1">
                  <div>
                    <strong>Landmark:</strong> {complaint.location.landmark || "—"}
                  </div>
                  <div>
                    <strong>Address:</strong> {complaint.location.address_text || "—"}
                  </div>
                </div>
              )}
            </div>

            {/* Submissions & Evidence */}
            <div className="bg-white border border-slate-200 rounded-xl p-6">
              <h2 className="font-semibold text-slate-900 mb-3">Submitted Evidence &amp; Transcripts</h2>
              <div className="space-y-3">
                {complaint.submissions.map((s) => (
                  <div key={s.id} className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs space-y-1">
                    <div className="font-semibold text-slate-800 uppercase">
                      {s.source_type} · Language: {s.detected_language}
                    </div>
                    {s.raw_text && <p className="text-slate-700">{s.raw_text}</p>}
                    {s.original_transcript && (
                      <p className="text-teal-900 bg-teal-50 p-2 rounded border border-teal-100">
                        <strong>Voice Transcript:</strong> {s.original_transcript}
                      </p>
                    )}
                  </div>
                ))}
                {complaint.evidence.map((ev) => (
                  <div key={ev.id} className="rounded-lg border border-slate-200 p-3 text-xs">
                    <div className="font-medium text-slate-800">{ev.original_filename}</div>
                    {ev.evidence_type === "image" && (
                      <img
                        src={mediaUrl(ev.file_url)}
                        alt={ev.original_filename}
                        className="mt-2 max-h-56 rounded border border-slate-200"
                      />
                    )}
                    {ev.evidence_type === "audio" && (
                      <audio controls src={mediaUrl(ev.file_url)} className="mt-2 w-full" />
                    )}
                    {ev.ai_visual_notes && (
                      <p className="mt-2 text-slate-600">
                        <strong>AI Visual Notes:</strong> {ev.ai_visual_notes}
                      </p>
                    )}
                  </div>
                ))}
              </div>
            </div>

            {/* Resolution Evidence */}
            {complaint.resolution_evidence.length > 0 && (
              <div className="bg-white border border-slate-200 rounded-xl p-6">
                <h2 className="font-semibold text-slate-900 mb-3">Resolution Evidence</h2>
                <div className="space-y-3">
                  {complaint.resolution_evidence.map((rev) => (
                    <div key={rev.id} className="rounded-lg border border-slate-200 p-4 text-sm space-y-2">
                      <div className="flex items-center justify-between">
                        <span className="font-medium text-slate-900">{rev.description}</span>
                        <span className="text-xs uppercase font-semibold px-2 py-0.5 rounded bg-slate-100">
                          {rev.verification_status}
                        </span>
                      </div>
                      <a
                        href={mediaUrl(rev.file_url)}
                        target="_blank"
                        rel="noreferrer"
                        className="text-xs font-semibold text-teal-700 hover:underline inline-block"
                      >
                        View Uploaded Resolution File &rarr;
                      </a>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>

          {/* Timeline & Reopen */}
          <div className="space-y-6">
            <div className="bg-white border border-slate-200 rounded-xl p-5">
              <h2 className="font-semibold text-slate-900 mb-4 text-sm">Status Timeline</h2>
              <ol className="space-y-4 border-l-2 border-teal-200 pl-4">
                {complaint.status_history.map((h) => (
                  <li key={h.id} className="text-xs">
                    <div className="font-semibold text-slate-900">{h.to_status}</div>
                    {h.remarks && <div className="text-slate-600 mt-0.5">{h.remarks}</div>}
                    <div className="text-[11px] text-slate-400 mt-0.5">
                      {new Date(h.created_at).toLocaleString()}
                    </div>
                  </li>
                ))}
              </ol>
            </div>

            {(complaint.status === "Resolved" || complaint.status === "Rejected") && (
              <form onSubmit={handleReopen} className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
                <h3 className="font-semibold text-slate-900 text-sm flex items-center gap-1.5">
                  <RotateCcw className="h-4 w-4 text-orange-600" />
                  Request Review / Reopen
                </h3>
                <textarea
                  required
                  minLength={5}
                  rows={3}
                  value={reopenReason}
                  onChange={(e) => setReopenReason(e.target.value)}
                  placeholder="Explain why this issue needs re-inspection..."
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
                />
                <button
                  type="submit"
                  className="w-full rounded-lg bg-orange-600 py-2 text-xs font-semibold text-white hover:bg-orange-700"
                >
                  Reopen Complaint
                </button>
              </form>
            )}
          </div>
        </div>
      )}
    </AppShell>
  );
}
