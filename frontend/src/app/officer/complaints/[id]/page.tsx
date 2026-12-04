"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { AppShell } from "@/components/layout/AppShell";
import { PriorityBadge, StatusBadge } from "@/components/ui/badges";
import { apiFetch, ApiError, mediaUrl } from "@/lib/api";
import type { Category, ComplaintDetail, ComplaintStatus, Department, PriorityLevel } from "@/lib/types";

export default function OfficerComplaintReviewPage() {
  const params = useParams<{ id: string }>();
  const [complaint, setComplaint] = useState<ComplaintDetail | null>(null);
  const [categories, setCategories] = useState<Category[]>([]);
  const [departments, setDepartments] = useState<Department[]>([]);

  // Review form
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [priority, setPriority] = useState<PriorityLevel>("medium");
  const [landmark, setLandmark] = useState("");

  // Assign form
  const [deptId, setDeptId] = useState("");
  const [staffName, setStaffName] = useState("");
  const [assignReason, setAssignReason] = useState("Confirmed by Ward Officer");

  // Status form
  const [toStatus, setToStatus] = useState<ComplaintStatus>("In Progress");
  const [remarks, setRemarks] = useState("");
  const [isInternal, setIsInternal] = useState(false);

  // Resolution evidence upload
  const [resDesc, setResDesc] = useState("");
  const [resFile, setResFile] = useState<File | null>(null);

  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const loadAll = async () => {
    try {
      const [c, cats, depts] = await Promise.all([
        apiFetch<ComplaintDetail>(`/complaints/${params.id}`),
        apiFetch<Category[]>("/complaints/categories"),
        apiFetch<Department[]>("/officer/departments"),
      ]);
      setComplaint(c);
      setCategories(cats);
      setDepartments(depts);
      setTitle(c.title);
      setDescription(c.description);
      setCategoryId(c.category_id);
      setPriority(c.priority);
      setLandmark(c.location?.landmark || "");
      setDeptId(c.department_id || c.suggested_department_id || (depts[0]?.id ?? ""));
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to load complaint");
    }
  };

  useEffect(() => {
    if (params.id) loadAll();
  }, [params.id]);

  const handleReview = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const updated = await apiFetch<ComplaintDetail>(`/officer/complaints/${params.id}/review`, {
        method: "PATCH",
        body: JSON.stringify({
          title,
          description,
          category_id: categoryId,
          priority,
          landmark: landmark || null,
          officer_verified: true,
        }),
      });
      setComplaint(updated);
      setMsg("AI extraction reviewed and verified.");
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Review failed");
    }
  };

  const handleAssign = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const updated = await apiFetch<ComplaintDetail>(`/officer/complaints/${params.id}/assign`, {
        method: "POST",
        body: JSON.stringify({
          department_id: deptId,
          staff_name: staffName || null,
          reason: assignReason,
        }),
      });
      setComplaint(updated);
      setMsg("Department assignment recorded.");
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Assignment failed");
    }
  };

  const handleStatusUpdate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      const updated = await apiFetch<ComplaintDetail>(`/officer/complaints/${params.id}/status`, {
        method: "POST",
        body: JSON.stringify({
          to_status: toStatus,
          remarks,
          is_internal: isInternal,
        }),
      });
      setComplaint(updated);
      setRemarks("");
      setMsg(`Status updated to ${updated.status}.`);
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Status update failed");
    }
  };

  const handleResolutionUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!resFile) return;
    setMsg("");
    setErr("");
    try {
      const fd = new FormData();
      fd.append("description", resDesc);
      fd.append("evidence_file", resFile);
      const updated = await apiFetch<ComplaintDetail>(
        `/officer/complaints/${params.id}/resolution-evidence`,
        { method: "POST", body: fd },
        true
      );
      setComplaint(updated);
      setResDesc("");
      setResFile(null);
      setMsg("Resolution evidence uploaded; awaiting verification.");
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Upload failed");
    }
  };

  return (
    <AppShell
      title={complaint ? `Review ${complaint.reference_code}` : "Complaint Review"}
      subtitle="Verify AI-extracted fields, assign department, update progress, and upload resolution evidence"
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

      {!complaint ? (
        <div className="bg-white border border-slate-200 rounded-xl p-8 text-center text-sm text-slate-500">
          Loading complaint...
        </div>
      ) : (
        <div className="grid lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 space-y-6">
            {/* Edit / Verify AI Extraction */}
            <form onSubmit={handleReview} className="bg-white border border-slate-200 rounded-xl p-6 space-y-4">
              <div className="flex items-center justify-between">
                <h2 className="font-semibold text-slate-900">1. Review &amp; Verify AI Extraction</h2>
                <div className="flex items-center gap-2">
                  <StatusBadge status={complaint.status} />
                  <PriorityBadge priority={complaint.priority} />
                </div>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Title</label>
                <input
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-600 mb-1">Description</label>
                <textarea
                  rows={3}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
                />
              </div>
              <div className="grid sm:grid-cols-3 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">Category</label>
                  <select
                    value={categoryId}
                    onChange={(e) => setCategoryId(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs bg-white"
                  >
                    {categories.map((c) => (
                      <option key={c.id} value={c.id}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">Priority</label>
                  <select
                    value={priority}
                    onChange={(e) => setPriority(e.target.value as PriorityLevel)}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs bg-white"
                  >
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                    <option value="critical">Critical</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">Landmark</label>
                  <input
                    type="text"
                    value={landmark}
                    onChange={(e) => setLandmark(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-2.5 py-2 text-xs"
                  />
                </div>
              </div>
              <button
                type="submit"
                className="rounded-lg bg-teal-700 px-4 py-2 text-xs font-semibold text-white hover:bg-teal-800"
              >
                Save &amp; Verify Details
              </button>
            </form>

            {/* Citizen Evidence */}
            <div className="bg-white border border-slate-200 rounded-xl p-6 space-y-3">
              <h2 className="font-semibold text-slate-900">Original Citizen Submissions &amp; Evidence</h2>
              {complaint.submissions.map((s) => (
                <div key={s.id} className="rounded-lg bg-slate-50 border border-slate-200 p-3 text-xs space-y-1">
                  <div className="font-semibold uppercase text-slate-700">
                    {s.source_type} ({s.detected_language})
                  </div>
                  {s.raw_text && <p>{s.raw_text}</p>}
                  {s.original_transcript && (
                    <p className="bg-teal-50 text-teal-900 p-2 rounded border border-teal-100">
                      <strong>Original Transcript:</strong> {s.original_transcript}
                    </p>
                  )}
                </div>
              ))}
              {complaint.evidence.map((ev) => (
                <div key={ev.id} className="border border-slate-200 rounded-lg p-3 text-xs">
                  <div className="font-medium">{ev.original_filename}</div>
                  {ev.evidence_type === "image" && (
                    <img src={mediaUrl(ev.file_url)} alt={ev.original_filename} className="mt-2 max-h-48 rounded" />
                  )}
                  {ev.evidence_type === "audio" && (
                    <audio controls src={mediaUrl(ev.file_url)} className="mt-2 w-full" />
                  )}
                </div>
              ))}
            </div>
          </div>

          {/* Right Column: Assign, Status, Resolution Upload */}
          <div className="space-y-5">
            <form onSubmit={handleAssign} className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
              <h3 className="font-semibold text-slate-900 text-sm">2. Assign Department</h3>
              <select
                value={deptId}
                onChange={(e) => setDeptId(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white"
              >
                {departments.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} {complaint.suggested_department_id === d.id ? "(Suggested)" : ""}
                  </option>
                ))}
              </select>
              <input
                type="text"
                value={staffName}
                onChange={(e) => setStaffName(e.target.value)}
                placeholder="Municipal staff / crew name"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
              <input
                type="text"
                required
                value={assignReason}
                onChange={(e) => setAssignReason(e.target.value)}
                placeholder="Assignment reason"
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
              <button
                type="submit"
                className="w-full rounded-lg bg-sky-700 py-2 text-xs font-semibold text-white hover:bg-sky-800"
              >
                Confirm / Reassign Department
              </button>
            </form>

            <form onSubmit={handleStatusUpdate} className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
              <h3 className="font-semibold text-slate-900 text-sm">3. Update Status &amp; Remarks</h3>
              <select
                value={toStatus}
                onChange={(e) => setToStatus(e.target.value as ComplaintStatus)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white"
              >
                <option value="Under Review">Under Review</option>
                <option value="Assigned">Assigned</option>
                <option value="In Progress">In Progress</option>
                <option value="On Hold">On Hold</option>
                <option value="Rejected">Rejected</option>
              </select>
              <textarea
                required
                minLength={3}
                rows={2}
                value={remarks}
                onChange={(e) => setRemarks(e.target.value)}
                placeholder="Progress remarks..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
              <label className="flex items-center gap-2 text-xs text-slate-700">
                <input
                  type="checkbox"
                  checked={isInternal}
                  onChange={(e) => setIsInternal(e.target.checked)}
                />
                Internal officer remark (hidden from citizen)
              </label>
              <button
                type="submit"
                className="w-full rounded-lg border border-slate-300 py-2 text-xs font-semibold text-slate-800 hover:bg-slate-50"
              >
                Update Status
              </button>
            </form>

            <form onSubmit={handleResolutionUpload} className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
              <h3 className="font-semibold text-slate-900 text-sm">4. Submit Resolution Evidence</h3>
              <textarea
                required
                minLength={5}
                rows={2}
                value={resDesc}
                onChange={(e) => setResDesc(e.target.value)}
                placeholder="Describe repair work completed..."
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs"
              />
              <input
                type="file"
                required
                accept=".jpg,.jpeg,.png,.webp,.pdf"
                onChange={(e) => setResFile(e.target.files?.[0] || null)}
                className="block w-full text-xs"
              />
              <button
                type="submit"
                className="w-full rounded-lg bg-emerald-700 py-2 text-xs font-semibold text-white hover:bg-emerald-800"
              >
                Upload Resolution Evidence
              </button>
            </form>
          </div>
        </div>
      )}
    </AppShell>
  );
}
