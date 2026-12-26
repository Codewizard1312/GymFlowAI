"use client";

import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { apiRequest } from "@/lib/api";
import type { PortalPaymentItem } from "@/lib/types";

export default function PortalPaymentsPage() {
  const [rows, setRows] = useState<PortalPaymentItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<PortalPaymentItem[]>("/api/v1/portal/payments")
      .then(setRows)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load receipts."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold">My Receipts</h1>
        <p className="text-sm text-slate-400">Your membership payment history (private to your account).</p>
      </div>
      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-200">{error}</div>}
      <div className="card overflow-x-auto">
        {loading ? (
          <div className="flex h-36 items-center justify-center"><Loader2 className="h-5 w-5 animate-spin text-emerald-400" /></div>
        ) : (
          <table className="w-full min-w-[520px] text-left text-sm">
            <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3">Amount</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Reference</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {rows.map((p) => (
                <tr key={p.id}>
                  <td className="px-4 py-3 text-xs text-slate-300">{new Date(p.paid_at || p.created_at).toLocaleDateString()}</td>
                  <td className="px-4 py-3 font-medium">{p.currency} {p.amount.toLocaleString()}</td>
                  <td className="px-4 py-3"><span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs text-emerald-300">{p.status}</span></td>
                  <td className="px-4 py-3 text-xs text-slate-400">{p.provider_payment_id || "—"}</td>
                </tr>
              ))}
              {rows.length === 0 && (
                <tr><td colSpan={4} className="px-4 py-8 text-center text-slate-500">No payment receipts found yet.</td></tr>
              )}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}