"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AlertTriangle, ArrowUpRight, Bell, CalendarDays, Loader2, RefreshCw, Users, Wallet } from "lucide-react";
import { apiRequest } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import type { DashboardSummary } from "@/lib/types";
import { BarChart } from "@/components/BarChart";

export default function DashboardPage() {
  const { gym } = useAuth();
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<DashboardSummary>("/api/v1/analytics/dashboard");
      setData(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-emerald-400" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <div className="card p-6 text-rose-300">
        <p>{error || "No dashboard data available."}</p>
        <button onClick={load} className="btn-secondary mt-4">Retry</button>
      </div>
    );
  }

  const cur = gym?.currency === "USD" ? "$" : gym?.currency === "EUR" ? "€" : gym?.currency === "GBP" ? "£" : "₹";
  const k = data.kpis;

  const cards = [
    { label: "Active Members", value: k.active_members, sub: `${k.total_members} total · ${k.expired_members} expired`, icon: Users },
    { label: "Monthly Recurring Rev.", value: `${cur}${k.mrr.toLocaleString()}`, sub: `30d collected: ${cur}${k.revenue_30d.toLocaleString()}`, icon: Wallet },
    { label: "7-Day Check-Ins", value: k.checkins_7d, sub: `Class occupancy: ${k.class_occupancy_pct}%`, icon: CalendarDays },
    { label: "High Churn Risk", value: k.high_risk_members, sub: `Historical churn: ${k.churn_rate_pct}%`, icon: AlertTriangle },
  ];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Dashboard</h1>
          <p className="text-sm text-slate-400">Live KPIs aggregated strictly from your gym database.</p>
        </div>
        <div className="flex gap-2">
          <Link href="/automations" className="btn-secondary">
            <Bell className="h-4 w-4" />
            {k.unread_notifications} Alerts
          </Link>
          <button onClick={load} className="btn-primary">
            <RefreshCw className="h-4 w-4" /> Refresh
          </button>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {cards.map((c) => {
          const Icon = c.icon;
          return (
            <div key={c.label} className="card p-5">
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium uppercase tracking-wide text-slate-400">{c.label}</span>
                <Icon className="h-4 w-4 text-emerald-400" />
              </div>
              <p className="mt-2 text-2xl font-bold">{c.value}</p>
              <p className="mt-1 text-xs text-slate-400">{c.sub}</p>
            </div>
          );
        })}
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="card p-5">
          <h2 className="mb-4 text-sm font-semibold">Attendance Trend (Last 7 Days)</h2>
          <BarChart data={data.attendance_trend_7d.map((d) => ({ label: d.date.slice(5), value: d.checkins }))} />
        </div>
        <div className="card p-5">
          <h2 className="mb-4 text-sm font-semibold">Revenue Trend (Last 6 Months)</h2>
          <BarChart data={data.revenue_trend_6m.map((d) => ({ label: d.month, value: d.revenue }))} color="#38bdf8" valuePrefix={cur} />
        </div>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="card p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold">High Churn Risk Members</h2>
            <Link href="/members" className="inline-flex items-center gap-1 text-xs text-emerald-400 hover:underline">
              View all <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          {data.high_risk_preview.length === 0 ? (
            <p className="text-sm text-slate-400">No high-risk active members flagged. Run a Churn Scan in Automations.</p>
          ) : (
            <div className="space-y-2.5">
              {data.high_risk_preview.map((m) => (
                <div key={m.id} className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/60 px-3.5 py-2.5">
                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium">{m.full_name}</p>
                    <p className="truncate text-xs text-slate-400">{m.email}</p>
                  </div>
                  <span className="shrink-0 rounded-full bg-rose-500/20 px-2.5 py-1 text-xs font-semibold text-rose-300">
                    {Math.round((m.churn_probability || 0) * 100)}% risk
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card p-5">
          <h2 className="mb-4 text-sm font-semibold">Revenue by Plan</h2>
          <BarChart data={data.revenue_by_plan.map((p) => ({ label: p.plan, value: p.revenue }))} color="#a78bfa" valuePrefix={cur} />
        </div>
      </div>
    </div>
  );
}