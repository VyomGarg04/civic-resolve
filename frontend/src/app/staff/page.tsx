"use client";

import React, { useEffect, useState } from "react";
import { Play, Send } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { PriorityBadge, StatusBadge } from "@/components/ui/badges";
import { apiFetch, ApiError } from "@/lib/api";
import type { ComplaintSummary } from "@/lib/types";

export default function StaffDepartmentQueuePage() {
  const [complaints, setComplaints] = useState<ComplaintSummary[]>([]);
  const [descriptions, setDescriptions] = useState<Record<string, string>>({});
  const [files, setFiles] = useState<Record<string, File | null>>({});
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = () => {
    apiFetch<ComplaintSummary[]>("/complaints")
      .then((list) => setComplaints(list.filter((c) => !c.merged_into_id)))
      .catch((e) => setErr(e instanceof ApiError ? e.message : "Failed to load department queue"));
  };

  useEffect(() => {
    load();
  }, []);

  const startWork = async (id: string) => {
    setMsg("");
    setErr("");
    try {
      await apiFetch(`/staff/complaints/${id}/start-work`, {
        method: "POST",
        body: JSON.stringify({
          to_status: "In Progress",
          remarks: "Department field crew started resolution work",
        }),
      });
      setMsg("Complaint marked In Progress.");
      load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to start work");
    }
  };

  const sendVerificationRequest = async (e: React.FormEvent, id: string) => {
    e.preventDefault();
    const file = files[id];
    const desc = descriptions[id] || "";
    if (!file) {
      setErr("Please attach a resolution evidence photo or PDF.");
      return;
    }
    setMsg("");
    setErr("");
    try {
      const fd = new FormData();
      fd.append("description", desc);
      fd.append("evidence_file", file);
      await apiFetch(`/staff/complaints/${id}/resolution-evidence`, { method: "POST", body: fd }, true);
      setMsg("Verification request sent to Ward Grievance Officer.");
      setDescriptions((prev) => ({ ...prev, [id]: "" }));
      setFiles((prev) => ({ ...prev, [id]: null }));
      load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to send verification request");
    }
  };

  return (
    <AppShell
      title="Department Field Staff Queue"
      subtitle="Execute assigned work, upload resolution proof, and send verification requests to the Ward Officer"
    >
      {msg && (
        <div className="mb-4 rounded-md border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-sm text-emerald-900">
          {msg}
        </div>
      )}
      {err && (
        <div className="mb-4 rounded-md border border-red-200 bg-red-50 px-4 py-2.5 text-sm text-red-800">
          {err}
        </div>
      )}

      {complaints.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-lg p-10 text-center text-sm text-slate-500">
          No complaints are currently assigned to your department.
        </div>
      ) : (
        <div className="space-y-4">
          {complaints.map((c) => {
            const canStart = c.status === "Assigned" || c.status === "Reopened";
            const canSubmitProof =
              c.status === "Assigned" ||
              c.status === "In Progress" ||
              c.status === "Reopened";

            return (
              <div key={c.id} className="bg-white border border-slate-200 rounded-lg p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-semibold text-teal-800">
                        {c.reference_code}
                      </span>
                      <StatusBadge status={c.status} />
                      <PriorityBadge priority={c.priority} />
                    </div>
                    <h2 className="font-semibold text-slate-900 mt-1">{c.title}</h2>
                    <p className="text-xs text-slate-600 mt-1">{c.description}</p>
                    {c.location?.landmark && (
                      <p className="text-xs text-slate-500 mt-1">
                        <strong>Landmark:</strong> {c.location.landmark}
                      </p>
                    )}
                  </div>

                  {canStart && (
                    <button
                      onClick={() => startWork(c.id)}
                      className="inline-flex items-center gap-1.5 rounded-md bg-sky-700 px-3.5 py-2 text-xs font-semibold text-white hover:bg-sky-800"
                    >
                      <Play className="h-3.5 w-3.5" />
                      Start Work (In Progress)
                    </button>
                  )}
                </div>

                {canSubmitProof && (
                  <form
                    onSubmit={(e) => sendVerificationRequest(e, c.id)}
                    className="pt-4 border-t border-slate-200 grid md:grid-cols-12 gap-3 items-center"
                  >
                    <input
                      type="text"
                      required
                      minLength={5}
                      value={descriptions[c.id] || ""}
                      onChange={(e) =>
                        setDescriptions({ ...descriptions, [c.id]: e.target.value })
                      }
                      placeholder="Describe repair work completed..."
                      className="md:col-span-5 rounded-md border border-slate-300 px-3 py-2 text-xs"
                    />
                    <input
                      type="file"
                      required
                      accept=".jpg,.jpeg,.png,.webp,.pdf"
                      onChange={(e) =>
                        setFiles({ ...files, [c.id]: e.target.files?.[0] || null })
                      }
                      className="md:col-span-4 text-xs text-slate-600"
                    />
                    <button
                      type="submit"
                      className="md:col-span-3 inline-flex items-center justify-center gap-1.5 rounded-md bg-teal-700 px-3 py-2 text-xs font-semibold text-white hover:bg-teal-800"
                    >
                      <Send className="h-3.5 w-3.5" />
                      Send Verification Request
                    </button>
                  </form>
                )}
              </div>
            );
          })}
        </div>
      )}
    </AppShell>
  );
}
