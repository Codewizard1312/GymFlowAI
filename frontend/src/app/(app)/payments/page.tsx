"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, Loader2, ShieldAlert, ShieldCheck } from "lucide-react";
import { apiRequest } from "@/lib/api";
import type { Member, Payment, Plan } from "@/lib/types";

export default function PaymentsPage() {
  const [payments, setPayments] = useState<Payment[]>([]);
  const [members, setMembers] = useState<Member[]>([]);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [gwMode, setGwMode] = useState<{ razorpay_live_configured: boolean; mode: string } | null>(null);
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [memberId, setMemberId] = useState("");
  const [planId, setPlanId] = useState("");
  const [amount, setAmount] = useState(1999);

  const load = async () => {
    setLoading(true);
    try {
      const [pList, mList, plList, gw] = await Promise.all([
        apiRequest<Payment[]>("/api/v1/payments"),
        apiRequest<Member[]>("/api/v1/members"),
        apiRequest<Plan[]>("/api/v1/plans"),
        apiRequest<{ razorpay_live_configured: boolean; mode: string }>("/api/v1/payments/gateway-status"),
      ]);
      setPayments(pList);
      setMembers(mList);
      setPlans(plList);
      setGwMode(gw);
      if (!memberId && mList.length) setMemberId(mList[0].id);
      if (!planId && plList.length) {
        setPlanId(plList[0].id);
        setAmount(plList[0].price);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load payments.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleCreateOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    try {
      const order = await apiRequest<Payment>("/api/v1/payments/orders", {
        method: "POST",
        body: JSON.stringify({
          member_id: memberId,
          plan_id: planId || null,
          amount,
          provider: "manual",
          idempotency_key: `desk-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
        }),
      });
      setFeedback(`Order ${order.provider_order_id} created (status: pending). Click Verify Paid to record desk receipt.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create order.");
    }
  };

  const handleMarkPaid = async (p: Payment) => {
    setError(null);
    setFeedback(null);
    try {
      await apiRequest<Payment>("/api/v1/payments/verify", {
        method: "POST",
        body: JSON.stringify({
          payment_id: p.id,
          provider_payment_id: `desk_${Date.now().toString(36)}`,
        }),
      });
      setFeedback("Payment marked paid, membership extended, and receipt notification created.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification failed.");
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold">Payments & Invoices</h1>
        <p className="text-sm text-slate-400">Idempotent order creation and strict HMAC-SHA256 Razorpay verification.</p>
      </div>

      {gwMode && (
        <div className={`flex items-start gap-3 rounded-xl border px-4 py-3 text-sm ${
          gwMode.razorpay_live_configured
            ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-200"
            : "border-amber-500/40 bg-amber-500/10 text-amber-200"
        }`}>
          {gwMode.razorpay_live_configured ? <ShieldCheck className="h-5 w-5 shrink-0" /> : <ShieldAlert className="h-5 w-5 shrink-0" />}
          <div>
            <p className="font-semibold">
              {gwMode.razorpay_live_configured ? "Razorpay Gateway Configured" : "Live Razorpay Keys Not Configured (Credential-Blocked)"}
            </p>
            <p className="text-xs opacity-90">
              {gwMode.razorpay_live_configured
                ? "Server verifies checkout & webhook HMAC-SHA256 signatures."
                : "Manual front-desk receipts are active and labeled signature_verified=false. Set RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET, and RAZORPAY_WEBHOOK_SECRET to enable live gateway checkout."}
            </p>
          </div>
        </div>
      )}

      {feedback && <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-sm text-emerald-200">{feedback}</div>}
      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-200">{error}</div>}

      <form onSubmit={handleCreateOrder} className="card grid gap-4 p-5 sm:grid-cols-4">
        <div>
          <label className="label">Member</label>
          <select className="input" value={memberId} onChange={(e) => setMemberId(e.target.value)}>
            {members.map((m) => <option key={m.id} value={m.id}>{m.full_name}</option>)}
          </select>
        </div>
        <div>
          <label className="label">Plan</label>
          <select className="input" value={planId} onChange={(e) => {
            setPlanId(e.target.value);
            const found = plans.find((x) => x.id === e.target.value);
            if (found) setAmount(found.price);
          }}>
            {plans.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
          </select>
        </div>
        <div>
          <label className="label">Amount</label>
          <input className="input" type="number" min={1} value={amount} onChange={(e) => setAmount(Number(e.target.value))} />
        </div>
        <div className="flex items-end">
          <button type="submit" disabled={!memberId} className="btn-primary w-full">Create Desk Order</button>
        </div>
      </form>

      <div className="card overflow-x-auto">
        {loading ? (
          <div className="flex h-40 items-center justify-center"><Loader2 className="h-5 w-5 animate-spin text-emerald-400" /></div>
        ) : (
          <table className="w-full min-w-[680px] text-left text-sm">
            <thead className="border-b border-slate-800 text-xs uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Member</th>
                <th className="px-4 py-3">Amount</th>
                <th className="px-4 py-3">Provider</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">HMAC Verified</th>
                <th className="px-4 py-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {payments.map((p) => (
                <tr key={p.id}>
                  <td className="px-4 py-3 font-medium">{p.member_name || p.member_id}</td>
                  <td className="px-4 py-3">{p.currency} {p.amount.toLocaleString()}</td>
                  <td className="px-4 py-3 uppercase text-xs text-slate-400">{p.provider}</td>
                  <td className="px-4 py-3">
                    <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${p.status === "paid" ? "bg-emerald-500/15 text-emerald-300" : "bg-amber-500/15 text-amber-300"}`}>
                      {p.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-xs">{p.signature_verified ? "Yes" : "No (manual)"}</td>
                  <td className="px-4 py-3 text-right">
                    {p.status === "pending" && p.provider === "manual" ? (
                      <button onClick={() => handleMarkPaid(p)} className="btn-secondary px-2.5 py-1.5 text-xs">
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" /> Verify Paid
                      </button>
                    ) : <span className="text-xs text-slate-500">{p.provider_payment_id || "—"}</span>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}