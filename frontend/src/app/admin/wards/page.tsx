"use client";

import React, { useEffect, useState } from "react";
import { Plus } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { apiFetch, ApiError } from "@/lib/api";
import type { Ward } from "@/lib/types";

export default function WardManagementPage() {
  const [wards, setWards] = useState<Ward[]>([]);
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [lat, setLat] = useState("");
  const [lng, setLng] = useState("");
  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = () => apiFetch<Ward[]>("/admin/wards").then(setWards).catch(() => {});
  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await apiFetch("/admin/wards", {
        method: "POST",
        body: JSON.stringify({
          code,
          name,
          center_lat: lat ? Number(lat) : null,
          center_lng: lng ? Number(lng) : null,
        }),
      });
      setCode("");
      setName("");
      setLat("");
      setLng("");
      setMsg("Ward created.");
      load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to create ward");
    }
  };

  return (
    <AppShell title="Ward Management" subtitle="Configure municipal wards and map coordinates">
      {msg && <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-sm text-emerald-800">{msg}</div>}
      {err && <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-700">{err}</div>}

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="font-semibold text-slate-900 mb-3">Registered Wards</h2>
          <table className="w-full text-sm text-left">
            <thead className="text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-2 pr-3">Code</th>
                <th className="py-2 pr-3">Name</th>
                <th className="py-2">Center</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {wards.map((w) => (
                <tr key={w.id}>
                  <td className="py-2.5 pr-3 font-mono text-xs">{w.code}</td>
                  <td className="py-2.5 pr-3 font-medium text-slate-900">{w.name}</td>
                  <td className="py-2.5 text-xs text-slate-500">
                    {w.center_lat && w.center_lng ? `${w.center_lat}, ${w.center_lng}` : "—"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <form onSubmit={handleCreate} className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 h-fit">
          <h3 className="font-semibold text-slate-900 text-sm">Add Ward</h3>
          <input type="text" required placeholder="Code (e.g. W-04)" value={code} onChange={(e) => setCode(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
          <input type="text" required placeholder="Ward Name" value={name} onChange={(e) => setName(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
          <div className="grid grid-cols-2 gap-2">
            <input type="number" step="any" placeholder="Center Lat" value={lat} onChange={(e) => setLat(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
            <input type="number" step="any" placeholder="Center Lng" value={lng} onChange={(e) => setLng(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
          </div>
          <button type="submit" className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg bg-teal-700 py-2 text-xs font-semibold text-white hover:bg-teal-800">
            <Plus className="h-3.5 w-3.5" />
            Create Ward
          </button>
        </form>
      </div>
    </AppShell>
  );
}
