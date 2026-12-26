"use client";

import { useEffect, useState } from "react";
import { Bell, CheckCheck, Loader2, Play } from "lucide-react";
import { apiRequest } from "@/lib/api";
import type { AutomationRun, NotificationItem } from "@/lib/types";

export default function AutomationsPage() {
  const [runs, setRuns] = useState<AutomationRun[]>([]);
  const [notifs, setNotifs] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      const [rList, nList] = await Promise.all([
        apiRequest<AutomationRun[]>("/api/v1/automations/runs"),
        apiRequest<NotificationItem[]>("/api/v1/automations/notifications"),
      ]);
      setRuns(rList);
      setNotifs(nList);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load automations.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const triggerJob = async (job: "renewal-reminders" | "churn-risk-scan") => {
    setRunning(job);
    setFeedback(null);
    setError(null);
    try {
      const res = await apiRequest<AutomationRun>(`/api/v1/automations/jobs/${job}`, { method: "POST" });
      setFeedback(res.summary);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Job failed.");
    } finally {
      setRunning(null);
    }
  };

  const markRead = async (id: string) => {
    await apiRequest(`/api/v1/automations/notifications/${id}/read`, { method: "PATCH" });
    await load();
  };

  const markAllRead = async () => {
    await apiRequest("/api/v1/automations/notifications/read-all", { method: "POST" });
    await load();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Automations & Notifications</h1>
          <p className="text-sm text-slate-400">Unique deduplication keys prevent duplicate alerts when jobs re-run.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={() => triggerJob("renewal-reminders")} disabled={running !== null} className="btn-secondary">
            {running === "renewal-reminders" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            Run Renewal Reminders
          </button>
          <button onClick={() => triggerJob("churn-risk-scan")} disabled={running !== null} className="btn-primary">
            {running === "churn-risk-scan" ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
            Run Churn Scan
          </button>
        </div>
      </div>

      {feedback && <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-sm text-emerald-200">{feedback}</div>}
      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-200">{error}</div>}

      {loading ? (
        <div className="flex h-40 items-center justify-center"><Loader2 className="h-5 w-5 animate-spin text-emerald-400" /></div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold flex items-center gap-2"><Bell className="h-4 w-4 text-emerald-400" /> Notification Center</h2>
              <button onClick={markAllRead} className="text-xs text-emerald-400 hover:underline flex items-center gap-1">
                <CheckCheck className="h-3.5 w-3.5" /> Mark all read
              </button>
            </div>
            <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
              {notifs.map((n) => (
                <div key={n.id} className={`rounded-xl border p-3 text-xs ${n.is_read ? "border-slate-800 bg-slate-950/40 text-slate-400" : "border-emerald-500/30 bg-emerald-500/5 text-slate-200"}`}>
                  <div className="flex items-start justify-between gap-2">
                    <p className="font-semibold">{n.title}</p>
                    {!n.is_read && (
                      <button onClick={() => markRead(n.id)} className="shrink-0 text-emerald-400 hover:underline">Mark read</button>
                    )}
                  </div>
                  <p className="mt-1">{n.message}</p>
                  <p className="mt-1 text-[10px] text-slate-500">key: {n.dedupe_key} · status: {n.delivery_status}</p>
                </div>
              ))}
              {notifs.length === 0 && <p className="text-sm text-slate-500">No notifications yet.</p>}
            </div>
          </div>

          <div className="card p-5 space-y-3">
            <h2 className="text-base font-semibold">Job Execution History</h2>
            <div className="space-y-2 max-h-96 overflow-y-auto pr-1">
              {runs.map((r) => (
                <div key={r.id} className="rounded-xl border border-slate-800 bg-slate-950/60 p-3 text-xs">
                  <div className="flex justify-between font-semibold">
                    <span>{r.job_name}</span>
                    <span className={r.status === "completed" ? "text-emerald-400" : "text-rose-400"}>{r.status}</span>
                  </div>
                  <p className="mt-1 text-slate-300">{r.summary}</p>
                  <p className="mt-1 text-[10px] text-slate-500">{new Date(r.started_at).toLocaleString()}</p>
                </div>
              ))}
              {runs.length === 0 && <p className="text-sm text-slate-500">No job runs recorded yet.</p>}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}