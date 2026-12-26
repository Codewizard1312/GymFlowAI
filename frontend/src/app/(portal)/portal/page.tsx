"use client";

import { useEffect, useState } from "react";
import { Bell, CheckCircle2, Flame, Loader2, QrCode } from "lucide-react";
import { apiRequest } from "@/lib/api";
import type { PortalMeResponse, PortalNotificationItem } from "@/lib/types";

export default function PortalHomePage() {
  const [data, setData] = useState<PortalMeResponse | null>(null);
  const [notifs, setNotifs] = useState<PortalNotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [checkingIn, setCheckingIn] = useState(false);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const [me, n] = await Promise.all([
        apiRequest<PortalMeResponse>("/api/v1/portal/me"),
        apiRequest<PortalNotificationItem[]>("/api/v1/portal/notifications"),
      ]);
      setData(me);
      setNotifs(n);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load member portal.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCheckIn = async () => {
    setCheckingIn(true);
    setFeedback(null);
    setError(null);
    try {
      const res = await apiRequest<{ total_visits: number }>("/api/v1/portal/check-in", { method: "POST" });
      setFeedback(`Checked in! Total visits: ${res.total_visits}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Check-in failed.");
    } finally {
      setCheckingIn(false);
    }
  };

  if (loading) {
    return <div className="flex h-64 items-center justify-center"><Loader2 className="h-6 w-6 animate-spin text-emerald-400" /></div>;
  }
  if (!data) {
    return <div className="card p-6 text-rose-300">{error || "Unavailable"}</div>;
  }

  const m = data.member;

  return (
    <div className="space-y-6">
      <div className="card flex flex-col gap-4 bg-gradient-to-br from-emerald-950/60 via-slate-900 to-slate-900 p-6 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-emerald-400">{data.gym?.name}</p>
          <h1 className="mt-1 text-2xl font-bold">Welcome back, {m.full_name}</h1>
          <p className="mt-1 text-sm text-slate-300">
            Plan: <strong>{m.plan_name}</strong> · Status: <span className="capitalize text-emerald-300">{m.status}</span>
          </p>
        </div>
        <button onClick={handleCheckIn} disabled={checkingIn || m.status !== "active"} className="btn-primary px-5 py-3">
          {checkingIn ? <Loader2 className="h-4 w-4 animate-spin" /> : <QrCode className="h-4 w-4" />}
          Self Check-In
        </button>
      </div>

      {feedback && <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-sm text-emerald-200">{feedback}</div>}
      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-200">{error}</div>}

      <div className="grid gap-4 sm:grid-cols-3">
        <div className="card p-5">
          <div className="flex items-center justify-between text-xs text-slate-400"><span>Total Visits</span><Flame className="h-4 w-4 text-emerald-400" /></div>
          <p className="mt-2 text-2xl font-bold">{m.total_visits}</p>
        </div>
        <div className="card p-5">
          <div className="flex items-center justify-between text-xs text-slate-400"><span>Days Remaining</span><CheckCircle2 className="h-4 w-4 text-sky-400" /></div>
          <p className="mt-2 text-2xl font-bold">{m.days_remaining ?? "—"}</p>
          <p className="mt-1 text-xs text-slate-400">{m.membership_expires_at ? `Expires ${m.membership_expires_at.slice(0, 10)}` : "Contact front desk"}</p>
        </div>
        <div className="card p-5">
          <div className="flex items-center justify-between text-xs text-slate-400"><span>Goal</span></div>
          <p className="mt-2 text-xl font-bold capitalize">{m.goal.replace("_", " ")}</p>
        </div>
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        <div className="card p-5 space-y-3">
          <h2 className="text-sm font-semibold">Recent Check-Ins</h2>
          {data.recent_checkins.length === 0 ? (
            <p className="text-xs text-slate-500">No check-ins recorded yet. Tap Self Check-In when you arrive!</p>
          ) : (
            <ul className="space-y-2 text-xs">
              {data.recent_checkins.map((c) => (
                <li key={c.id} className="flex justify-between rounded-lg bg-slate-950/60 px-3 py-2">
                  <span>{new Date(c.checked_in_at).toLocaleString()}</span>
                  <span className="uppercase text-emerald-400">{c.source}</span>
                </li>
              ))}
            </ul>
          )}
        </div>

        <div className="card p-5 space-y-3">
          <h2 className="text-sm font-semibold flex items-center gap-2"><Bell className="h-4 w-4 text-emerald-400" /> My Alerts</h2>
          {notifs.length === 0 ? (
            <p className="text-xs text-slate-500">You are all caught up.</p>
          ) : (
            <ul className="space-y-2 text-xs">
              {notifs.map((n) => (
                <li key={n.id} className="rounded-lg border border-slate-800 bg-slate-950/60 p-3">
                  <p className="font-semibold text-white">{n.title}</p>
                  <p className="mt-1 text-slate-400">{n.message}</p>
                </li>
              ))}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}