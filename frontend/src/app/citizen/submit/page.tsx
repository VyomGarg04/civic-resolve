"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { FileAudio, ImagePlus, MapPin, Send } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { ComplaintMap } from "@/components/map/ComplaintMap";
import { apiFetch, ApiError } from "@/lib/api";
import type { Category, ComplaintDetail, Ward } from "@/lib/types";

export default function SubmitComplaintPage() {
  const router = useRouter();
  const [categories, setCategories] = useState<Category[]>([]);
  const [wards, setWards] = useState<Ward[]>([]);

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [categorySlug, setCategorySlug] = useState("");
  const [wardId, setWardId] = useState("");
  const [language, setLanguage] = useState<"en" | "kn" | "hi">("en");
  const [addressText, setAddressText] = useState("");
  const [landmark, setLandmark] = useState("");
  const [coords, setCoords] = useState<[number, number] | null>(null);
  const [images, setImages] = useState<FileList | null>(null);
  const [audio, setAudio] = useState<File | null>(null);

  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    Promise.all([
      apiFetch<Category[]>("/complaints/categories"),
      apiFetch<Ward[]>("/auth/wards"),
    ])
      .then(([cats, wList]) => {
        setCategories(cats);
        setWards(wList);
        if (wList.length > 0) setWardId(wList[0].id);
      })
      .catch(() => {});
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      const fd = new FormData();
      if (title.trim()) fd.append("title", title.trim());
      if (description.trim()) fd.append("description", description.trim());
      if (categorySlug) fd.append("category_slug", categorySlug);
      if (wardId) fd.append("ward_id", wardId);
      if (addressText.trim()) fd.append("address_text", addressText.trim());
      if (landmark.trim()) fd.append("landmark", landmark.trim());
      if (coords) {
        fd.append("latitude", String(coords[0]));
        fd.append("longitude", String(coords[1]));
      }
      fd.append("language", language);

      if (images) {
        Array.from(images).forEach((file) => fd.append("images", file));
      }
      if (audio) {
        fd.append("audio", audio);
      }

      const created = await apiFetch<ComplaintDetail>(
        "/complaints",
        { method: "POST", body: fd },
        true
      );
      router.push(`/citizen/complaints/${created.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to submit complaint");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <AppShell
      title="Submit Civic Complaint"
      subtitle="Report an issue using typed text, photographs, and/or regional-language voice recordings"
    >
      <div className="mb-6 rounded-xl border border-sky-200 bg-sky-50/70 p-4 text-xs text-slate-700 grid sm:grid-cols-3 gap-3">
        <div>
          <strong className="text-slate-900 block">Step 1: Describe or Attach</strong>
          Type a description, upload photos, or attach a Kannada/Hindi/English voice note (any one is enough).
        </div>
        <div>
          <strong className="text-slate-900 block">Step 2: Pin Location</strong>
          Select your Ward, add a nearby landmark, and click the map on the right to drop a pin.
        </div>
        <div>
          <strong className="text-slate-900 block">Step 3: AI Triage &amp; Routing</strong>
          CIVICRESOLVE classifies your issue, checks for duplicates, and routes it to your Ward Officer.
        </div>
      </div>

      <form onSubmit={handleSubmit} className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-6 space-y-5">
          {error && (
            <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Category (Optional — AI will classify if blank)
              </label>
              <select
                value={categorySlug}
                onChange={(e) => setCategorySlug(e.target.value)}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
              >
                <option value="">Auto-detect via Nexus AI</option>
                {categories.map((c) => (
                  <option key={c.id} value={c.slug}>
                    {c.name}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 mb-1">
                Input Language
              </label>
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value as "en" | "kn" | "hi")}
                className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
              >
                <option value="en">English</option>
                <option value="kn">Kannada (ಕನ್ನಡ)</option>
                <option value="hi">Hindi (हिन्दी)</option>
              </select>
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Short Title (Optional)
            </label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g. Drain overflowing near 5th Cross"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">
              Complaint Description
            </label>
            <textarea
              rows={4}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe the civic issue, exact spot, and urgency (optional if uploading photo or voice)..."
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="grid sm:grid-cols-2 gap-4">
            <div className="rounded-lg border border-dashed border-slate-300 p-4 bg-slate-50">
              <label className="flex items-center gap-2 text-sm font-medium text-slate-800 mb-2">
                <ImagePlus className="h-4 w-4 text-teal-700" />
                Photographs (JPG, PNG, WEBP)
              </label>
              <input
                type="file"
                multiple
                accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
                onChange={(e) => setImages(e.target.files)}
                className="block w-full text-xs text-slate-600"
              />
            </div>

            <div className="rounded-lg border border-dashed border-slate-300 p-4 bg-slate-50">
              <label className="flex items-center gap-2 text-sm font-medium text-slate-800 mb-2">
                <FileAudio className="h-4 w-4 text-teal-700" />
                Voice Recording (WAV, MP3, M4A)
              </label>
              <input
                type="file"
                accept=".wav,.mp3,.m4a,audio/*"
                onChange={(e) => setAudio(e.target.files?.[0] || null)}
                className="block w-full text-xs text-slate-600"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 rounded-lg bg-teal-700 px-5 py-2.5 text-sm font-semibold text-white hover:bg-teal-800 disabled:opacity-50"
          >
            <Send className="h-4 w-4" />
            {submitting ? "Processing Multimodal Intake..." : "Submit Complaint"}
          </button>
        </div>

        <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4">
          <div className="flex items-center gap-2 font-semibold text-slate-900 text-sm">
            <MapPin className="h-4 w-4 text-teal-700" />
            Confirm Location
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Ward</label>
            <select
              value={wardId}
              onChange={(e) => setWardId(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm bg-white"
            >
              <option value="">Select Ward</option>
              {wards.map((w) => (
                <option key={w.id} value={w.id}>
                  {w.name}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Landmark</label>
            <input
              type="text"
              value={landmark}
              onChange={(e) => setLandmark(e.target.value)}
              placeholder="e.g. 5th Cross Junction"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Street / Address</label>
            <input
              type="text"
              value={addressText}
              onChange={(e) => setAddressText(e.target.value)}
              placeholder="Optional street details"
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>
          <div>
            <p className="text-xs text-slate-600 mb-2">
              Click on the map to pin exact coordinates (never fabricated automatically):
            </p>
            <ComplaintMap
              height="240px"
              selectable
              selectedPosition={coords}
              onSelectPosition={(lat, lng) => setCoords([lat, lng])}
            />
            {coords && (
              <p className="text-xs font-mono text-teal-800 mt-1.5">
                Pinned: {coords[0]}, {coords[1]}
              </p>
            )}
          </div>
        </div>
      </form>
    </AppShell>
  );
}
