"use client";

import React, { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { apiFetch, ApiError } from "@/lib/api";
import type { Category, Department, PriorityLevel, Ward } from "@/lib/types";

interface RoutingRule {
  id: string;
  category_id: string;
  ward_id?: string | null;
  department_id: string;
  priority_override?: PriorityLevel | null;
  rule_priority: number;
  is_active: boolean;
}

interface UrgencyRule {
  id: string;
  name: string;
  keywords: string[];
  category_id?: string | null;
  resulting_priority: PriorityLevel;
}

export default function RoutingConfigurationPage() {
  const [rules, setRules] = useState<RoutingRule[]>([]);
  const [urgencyRules, setUrgencyRules] = useState<UrgencyRule[]>([]);
  const [cats, setCats] = useState<Category[]>([]);
  const [depts, setDepts] = useState<Department[]>([]);
  const [wards, setWards] = useState<Ward[]>([]);

  const [catId, setCatId] = useState("");
  const [wardId, setWardId] = useState("");
  const [deptId, setDeptId] = useState("");
  const [rulePrio, setRulePrio] = useState("100");

  const [uName, setUName] = useState("");
  const [uKeywords, setUKeywords] = useState("");
  const [uPrio, setUPrio] = useState<PriorityLevel>("high");

  const [msg, setMsg] = useState("");
  const [err, setErr] = useState("");

  const load = async () => {
    const [r, u, c, d, w] = await Promise.all([
      apiFetch<RoutingRule[]>("/admin/routing-rules"),
      apiFetch<UrgencyRule[]>("/admin/urgency-rules"),
      apiFetch<Category[]>("/complaints/categories"),
      apiFetch<Department[]>("/admin/departments"),
      apiFetch<Ward[]>("/admin/wards"),
    ]);
    setRules(r);
    setUrgencyRules(u);
    setCats(c);
    setDepts(d);
    setWards(w);
    if (!catId && c[0]) setCatId(c[0].id);
    if (!deptId && d[0]) setDeptId(d[0].id);
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const catMap = Object.fromEntries(cats.map((c) => [c.id, c.name]));
  const deptMap = Object.fromEntries(depts.map((d) => [d.id, d.name]));
  const wardMap = Object.fromEntries(wards.map((w) => [w.id, w.name]));

  const saveRule = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await apiFetch("/admin/routing-rules", {
        method: "POST",
        body: JSON.stringify({
          category_id: catId,
          ward_id: wardId || null,
          department_id: deptId,
          rule_priority: Number(rulePrio) || 100,
        }),
      });
      setMsg("Routing rule saved.");
      load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to save rule");
    }
  };

  const deleteRule = async (id: string) => {
    await apiFetch(`/admin/routing-rules/${id}`, { method: "DELETE" });
    setMsg("Routing rule deleted.");
    load();
  };

  const saveUrgency = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg("");
    setErr("");
    try {
      await apiFetch("/admin/urgency-rules", {
        method: "POST",
        body: JSON.stringify({
          name: uName,
          keywords: uKeywords.split(",").map((k) => k.trim()).filter(Boolean),
          resulting_priority: uPrio,
        }),
      });
      setUName("");
      setUKeywords("");
      setMsg("Urgency rule created.");
      load();
    } catch (e) {
      setErr(e instanceof ApiError ? e.message : "Failed to create urgency rule");
    }
  };

  return (
    <AppShell
      title="Routing & Urgency Configuration"
      subtitle="Configure database-driven department routing rules and keyword urgency escalations"
    >
      {msg && <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-sm text-emerald-800">{msg}</div>}
      {err && <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-sm text-red-700">{err}</div>}

      <div className="grid lg:grid-cols-3 gap-6 mb-8">
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-5 overflow-x-auto">
          <h2 className="font-semibold text-slate-900 mb-3">Department Routing Rules</h2>
          <table className="w-full text-sm text-left">
            <thead className="text-xs uppercase text-slate-500 border-b border-slate-200">
              <tr>
                <th className="py-2 pr-3">Category</th>
                <th className="py-2 pr-3">Ward Scope</th>
                <th className="py-2 pr-3">Target Department</th>
                <th className="py-2 pr-3">Priority</th>
                <th className="py-2">Delete</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rules.map((r) => (
                <tr key={r.id}>
                  <td className="py-2.5 pr-3 font-medium">{catMap[r.category_id] || r.category_id}</td>
                  <td className="py-2.5 pr-3 text-xs text-slate-600">{r.ward_id ? wardMap[r.ward_id] : "All Wards (Default)"}</td>
                  <td className="py-2.5 pr-3 text-xs font-semibold text-teal-800">{deptMap[r.department_id] || r.department_id}</td>
                  <td className="py-2.5 pr-3 text-xs">{r.rule_priority}</td>
                  <td className="py-2.5">
                    <button onClick={() => deleteRule(r.id)} className="text-rose-600 hover:text-rose-800">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <form onSubmit={saveRule} className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 h-fit">
          <h3 className="font-semibold text-slate-900 text-sm">Upsert Routing Rule</h3>
          <select value={catId} onChange={(e) => setCatId(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white">
            {cats.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <select value={wardId} onChange={(e) => setWardId(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white">
            <option value="">All Wards (Global Rule)</option>
            {wards.map((w) => <option key={w.id} value={w.id}>{w.name}</option>)}
          </select>
          <select value={deptId} onChange={(e) => setDeptId(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white">
            {depts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}
          </select>
          <input type="number" value={rulePrio} onChange={(e) => setRulePrio(e.target.value)} placeholder="Rule priority (100)" className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
          <button type="submit" className="w-full inline-flex items-center justify-center gap-1.5 rounded-lg bg-teal-700 py-2 text-xs font-semibold text-white hover:bg-teal-800">
            <Plus className="h-3.5 w-3.5" /> Save Routing Rule
          </button>
        </form>
      </div>

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 bg-white border border-slate-200 rounded-xl p-5">
          <h2 className="font-semibold text-slate-900 mb-3">Urgency Escalation Rules</h2>
          <div className="space-y-2.5">
            {urgencyRules.map((u) => (
              <div key={u.id} className="border border-slate-200 rounded-lg p-3 flex items-center justify-between">
                <div>
                  <div className="font-medium text-sm text-slate-900">{u.name}</div>
                  <div className="text-xs text-slate-500 mt-0.5">Keywords: {u.keywords.join(", ")}</div>
                </div>
                <span className="text-xs font-semibold uppercase px-2 py-0.5 rounded bg-red-50 text-red-700 border border-red-200">
                  {u.resulting_priority}
                </span>
              </div>
            ))}
          </div>
        </div>

        <form onSubmit={saveUrgency} className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 h-fit">
          <h3 className="font-semibold text-slate-900 text-sm">Add Urgency Rule</h3>
          <input type="text" required placeholder="Rule Name" value={uName} onChange={(e) => setUName(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
          <input type="text" required placeholder="Comma-separated keywords" value={uKeywords} onChange={(e) => setUKeywords(e.target.value)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs" />
          <select value={uPrio} onChange={(e) => setUPrio(e.target.value as PriorityLevel)} className="w-full rounded-lg border border-slate-300 px-3 py-2 text-xs bg-white">
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
          </select>
          <button type="submit" className="w-full rounded-lg bg-sky-700 py-2 text-xs font-semibold text-white hover:bg-sky-800">
            Add Urgency Rule
          </button>
        </form>
      </div>
    </AppShell>
  );
}
