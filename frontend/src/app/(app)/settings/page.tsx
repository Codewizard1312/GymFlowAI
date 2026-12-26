"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, Plus, ShieldAlert } from "lucide-react";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { Plan } from "@/lib/types";

export default function SettingsPage() {
  const { gym, integrations, refreshSession } = useAuth();
  const [name, setName] = useState(gym?.name || "");
  const [city, setCity] = useState(gym?.city || "");
  const [plans, setPlans] = useState<Plan[]>([]);
  const [planName, setPlanName] = useState("");
  const [planPrice, setPlanPrice] = useState(1999);
  const [planDays, setPlanDays] = useState(30);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadPlans = async () => {
    const res = await apiRequest<Plan[]>("/api/v1/plans");
    setPlans(res);
  };

  useEffect(() => {
    if (gym) {
      setName(gym.name);
      setCity(gym.city);
    }
    loadPlans().catch(() => {});
  }, [gym]);

  const handleSaveGym = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    try {
      await apiRequest("/api/v1/auth/gym", { method: "PATCH", body: JSON.stringify({ name, city }) });
      await refreshSession();
      setFeedback("Gym profile updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Update failed.");
    }
  };

  const handleAddPlan = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    try {
      await apiRequest("/api/v1/plans", {
        method: "POST",
        body: JSON.stringify({ name: planName, price: planPrice, duration_days: planDays }),
      });
      setPlanName("");
      setFeedback("Membership plan created.");
      await loadPlans();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Plan creation failed.");
    }
  };

  const rows = [
    { label: "OpenAI Live LLM Coaching", ok: !!integrations?.openai_live, fallback: "Deterministic sports-science engine active" },
    { label: "Razorpay Live Gateway & Webhooks", ok: !!integrations?.razorpay_live, fallback: "Manual desk receipts active (credential-blocked)" },
    { label: "Resend Transactional Email", ok: !!integrations?.email_resend_live, fallback: "In-app notifications active (credential-blocked)" },
    { label: "Twilio WhatsApp Messaging", ok: !!integrations?.whatsapp_twilio_live, fallback: "In-app notifications active (credential-blocked)" },
  ];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">Settings & Integrations</h1>
        <p className="text-sm text-slate-400">Tenant profile, plans, and transparent external credential status.</p>
      </div>

      {feedback && <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-sm text-emerald-200">{feedback}</div>}
      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-200">{error}</div>}

      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={handleSaveGym} className="card p-5 space-y-4">
          <h2 className="text-base font-semibold">Gym Profile</h2>
          <div><label className="label">Gym Name</label><input className="input" value={name} onChange={(e) => setName(e.target.value)} /></div>
          <div><label className="label">City</label><input className="input" value={city} onChange={(e) => setCity(e.target.value)} /></div>
          <button type="submit" className="btn-primary">Save Changes</button>
        </form>

        <div className="card p-5 space-y-3">
          <h2 className="text-base font-semibold">External Integration Status</h2>
          {rows.map((r) => (
            <div key={r.label} className="flex items-start gap-3 rounded-xl border border-slate-800 bg-slate-950/60 p-3 text-xs">
              {r.ok ? <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" /> : <ShieldAlert className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />}
              <div>
                <p className="font-semibold text-white">{r.label}</p>
                <p className="text-slate-400">{r.ok ? "Configured & active" : r.fallback}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="card p-5 space-y-4">
        <h2 className="text-base font-semibold">Membership Plans</h2>
        <form onSubmit={handleAddPlan} className="grid gap-3 sm:grid-cols-4">
          <input className="input" required placeholder="Plan name" value={planName} onChange={(e) => setPlanName(e.target.value)} />
          <input className="input" type="number" min={0} placeholder="Price" value={planPrice} onChange={(e) => setPlanPrice(Number(e.target.value))} />
          <input className="input" type="number" min={1} placeholder="Duration (days)" value={planDays} onChange={(e) => setPlanDays(Number(e.target.value))} />
          <button type="submit" className="btn-primary"><Plus className="h-4 w-4" /> Add Plan</button>
        </form>
        <div className="grid gap-3 sm:grid-cols-3">
          {plans.map((p) => (
            <div key={p.id} className="rounded-xl border border-slate-800 bg-slate-950/60 p-4">
              <p className="font-semibold">{p.name}</p>
              <p className="text-lg font-bold text-emerald-400">{gym?.currency} {p.price.toLocaleString()}</p>
              <p className="text-xs text-slate-400">{p.duration_days} days</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}