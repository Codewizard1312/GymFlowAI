"use client";

import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Loader2, Plus, Search, Trash2 } from "lucide-react";
import { apiRequest } from "@/lib/api";
import type { Member, Plan } from "@/lib/types";

export default function MembersPage() {
  const [members, setMembers] = useState<Member[]>([]);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [showAdd, setShowAdd] = useState(false);
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [goal, setGoal] = useState("fat_loss");
  const [planId, setPlanId] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const qs = search.trim() ? `?search=${encodeURIComponent(search.trim())}` : "";
      const [mList, pList] = await Promise.all([
        apiRequest<Member[]>(`/api/v1/members${qs}`),
        apiRequest<Plan[]>("/api/v1/plans"),
      ]);
      setMembers(mList);
      setPlans(pList);
      if (!planId && pList.length > 0) setPlanId(pList[0].id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to fetch members.");
    } finally {
      setLoading(false);
    }
  }, [search, planId]);

  useEffect(() => {
    load();
  }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    try {
      await apiRequest<Member>("/api/v1/members", {
        method: "POST",
        body: JSON.stringify({ full_name: fullName, email, phone, goal, plan_id: planId || null }),
      });
      setShowAdd(false);
      setFullName("");
      setEmail("");
      setPhone("");
      setFeedback("Member created and baseline ML churn score assigned.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add member.");
    }
  };

  const handleCheckIn = async (m: Member) => {
    setError(null);
    setFeedback(null);
    try {
      const res = await apiRequest<{ total_visits: number }>(`/api/v1/members/${m.id}/check-in`, {
        method: "POST",
        body: JSON.stringify({ source: "front_desk" }),
      });
      setFeedback(`Checked in ${m.full_name} (total visits: ${res.total_visits}).`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Check-in failed.");
    }
  };

  const handleDelete = async (m: Member) => {
    if (!confirm(`Delete ${m.full_name}?`)) return;
    setError(null);
    try {
      await apiRequest(`/api/v1/members/${m.id}`, { method: "DELETE" });
      setFeedback(`Removed ${m.full_name}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Delete failed.");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Members</h1>
          <p className="text-sm text-slate-400">Tenant-scoped roster, check-ins, and ML churn risk tiers.</p>
        </div>
        <button onClick={() => setShowAdd(!showAdd)} className="btn-primary">
          <Plus className="h-4 w-4" /> Add Member
        </button>
      </div>

      {feedback && <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-sm text-emerald-200">{feedback}</div>}
      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-200">{error}</div>}

      {showAdd && (
        <form onSubmit={handleCreate} className="card grid gap-4 p-5 sm:grid-cols-2 lg:grid-cols-3">
          <div>
            <label className="label">Full Name</label>
            <input className="input" required value={fullName} onChange={(e) => setFullName(e.target.value)} />
          </div>
          <div>
            <label className="label">Email</label>
            <input className="input" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <div>
            <label className="label">Phone</label>
            <input className="input" value={phone} onChange={(e) => setPhone(e.target.value)} />
          </div>
          <div>
            <label className="label">Goal</label>
            <select className="input" value={goal} onChange={(e) => setGoal(e.target.value)}>
              <option value="fat_loss">Fat Loss</option>
              <option value="muscle_gain">Muscle Gain</option>
              <option value="strength">Strength</option>
              <option value="endurance">Endurance</option>
              <option value="general_fitness">General Fitness</option>
            </select>
          </div>
          <div>
            <label className="label">Plan</label>
            <select className="input" value={planId} onChange={(e) => setPlanId(e.target.value)}>
              {plans.map((p) => (
                <option key={p.id} value={p.id}>{p.name} ({p.price})</option>
              ))}
            </select>
          </div>
          <div className="flex items-end gap-2">
            <button type="submit" className="btn-primary flex-1">Save</button>
            <button type="button" onClick={() => setShowAdd(false)} className="btn-secondary">Cancel</button>
          </div>
        </form>
      )}

      <div className="relative max-w-sm">
        <Search className="pointer-events-none absolute left-3.5 top-3 h-4 w-4 text-slate-500" />
        <input className="input pl-10" placeholder="Search by name, email, or phone..." value={search} onChange={(e) => setSearch(e.target.value)} />
      </div>

      <div className="card overflow-x-auto">
        {loading ? (
          <div className="flex h-40 items-center justify-center"><Loader2 className="h-5 w-5 animate-spin text-emerald-400" /></div>
        ) : (
          <table className="w-full min-w-[680px] text-left text-sm">
            <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Member</th>
                <th className="px-4 py-3">Plan</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Visits</th>
                <th className="px-4 py-3">Churn Risk</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {members.map((m) => (
                <tr key={m.id} className="hover:bg-slate-800/30">
                  <td className="px-4 py-3">
                    <p className="font-medium text-white">{m.full_name}</p>
                    <p className="text-xs text-slate-400">{m.email}</p>
                  </td>
                  <td className="px-4 py-3 text-slate-300">{m.plan_name || "Custom"}</td>
                  <td className="px-4 py-3">
                    <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${m.status === "active" ? "bg-emerald-500/15 text-emerald-300" : "bg-slate-700 text-slate-300"}`}>
                      {m.status}
                    </span>
                  </td>
                  <td className="px-4 py-3">{m.total_visits}</td>
                  <td className="px-4 py-3">
                    {m.churn_risk_tier ? (
                      <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        m.churn_risk_tier === "high" ? "bg-rose-500/20 text-rose-300" :
                        m.churn_risk_tier === "medium" ? "bg-amber-500/20 text-amber-300" : "bg-emerald-500/15 text-emerald-300"
                      }`}>
                        {m.churn_risk_tier} ({Math.round((m.churn_probability || 0) * 100)}%)
                      </span>
                    ) : "—"}
                  </td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex gap-2">
                      <button onClick={() => handleCheckIn(m)} disabled={m.status !== "active"} className="btn-secondary px-2.5 py-1.5 text-xs">
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" /> Check In
                      </button>
                      <button onClick={() => handleDelete(m)} className="rounded-lg border border-slate-700 p-1.5 text-slate-400 hover:border-rose-500/50 hover:text-rose-300" aria-label={`Delete ${m.full_name}`}>
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {members.length === 0 && (
                <tr><td colSpan={6} className="px-4 py-8 text-center text-slate-500">No members found.</td></tr>
              )}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}