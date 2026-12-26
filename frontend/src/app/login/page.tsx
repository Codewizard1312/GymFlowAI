"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { ArrowLeft, Loader2 } from "lucide-react";
import { useAuth } from "@/lib/auth";
import { ApiError } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const { login, register, registerMember } = useAuth();
  const [mode, setMode] = useState<"login" | "owner" | "member">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [gymName, setGymName] = useState("");
  const [gymSlug, setGymSlug] = useState("");
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");
  const [goal, setGoal] = useState("fat_loss");
  const [city, setCity] = useState("Bengaluru");
  const [currency, setCurrency] = useState<"INR" | "USD" | "EUR" | "GBP">("INR");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError(null);
    try {
      let signedUser;
      if (mode === "login") {
        signedUser = await login(email, password);
      } else if (mode === "owner") {
        signedUser = await register({ gym_name: gymName, city, currency, full_name: fullName, email, password });
      } else {
        signedUser = await registerMember({ gym_slug: gymSlug, full_name: fullName, email, phone, goal, password });
      }
      router.push(signedUser.role === "member" ? "/portal" : "/dashboard");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Authentication failed. Check API connectivity.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-950 px-4 py-10">
      <div className="w-full max-w-md">
        <Link href="/" className="mb-6 inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-slate-200">
          <ArrowLeft className="h-4 w-4" /> Back to home
        </Link>

        <div className="card p-6 sm:p-8">
          <div className="mb-6 flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-500 font-black text-slate-950">
              G
            </div>
            <div>
              <h1 className="text-lg font-bold">GymFlow AI</h1>
              <p className="text-xs text-slate-400">Owner Console &amp; Member Portal</p>
            </div>
          </div>

          <div className="mb-6 grid grid-cols-3 rounded-xl bg-slate-950 p-1 text-xs">
            <button type="button" onClick={() => { setMode("login"); setError(null); }}
              className={`rounded-lg py-2 font-medium transition ${mode === "login" ? "bg-slate-800 text-white" : "text-slate-400"}`}>
              Sign In
            </button>
            <button type="button" onClick={() => { setMode("owner"); setError(null); }}
              className={`rounded-lg py-2 font-medium transition ${mode === "owner" ? "bg-slate-800 text-white" : "text-slate-400"}`}>
              New Gym
            </button>
            <button type="button" onClick={() => { setMode("member"); setError(null); }}
              className={`rounded-lg py-2 font-medium transition ${mode === "member" ? "bg-slate-800 text-white" : "text-slate-400"}`}>
              Join Member
            </button>
          </div>

          {error && (
            <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-3.5 py-2.5 text-sm text-rose-200">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === "owner" && (
              <>
                <div><label className="label">Gym Name</label><input className="input" required value={gymName} onChange={(e) => setGymName(e.target.value)} placeholder="IronPeak Fitness" /></div>
                <div className="grid grid-cols-2 gap-3">
                  <div><label className="label">City</label><input className="input" value={city} onChange={(e) => setCity(e.target.value)} /></div>
                  <div>
                    <label className="label">Currency</label>
                    <select className="input" value={currency} onChange={(e) => setCurrency(e.target.value as "INR" | "USD" | "EUR" | "GBP")}>
                      <option value="INR">INR</option><option value="USD">USD</option><option value="EUR">EUR</option><option value="GBP">GBP</option>
                    </select>
                  </div>
                </div>
                <div><label className="label">Owner Full Name</label><input className="input" required value={fullName} onChange={(e) => setFullName(e.target.value)} /></div>
              </>
            )}

            {mode === "member" && (
              <>
                <div>
                  <label className="label">Gym Invite Code (Slug)</label>
                  <input className="input" required value={gymSlug} onChange={(e) => setGymSlug(e.target.value)} placeholder="e.g. my-fitness-club" />
                </div>
                <div><label className="label">Full Name</label><input className="input" required value={fullName} onChange={(e) => setFullName(e.target.value)} /></div>
                <div className="grid grid-cols-2 gap-3">
                  <div><label className="label">Phone</label><input className="input" value={phone} onChange={(e) => setPhone(e.target.value)} /></div>
                  <div>
                    <label className="label">Goal</label>
                    <select className="input" value={goal} onChange={(e) => setGoal(e.target.value)}>
                      <option value="fat_loss">Fat Loss</option><option value="muscle_gain">Muscle Gain</option><option value="strength">Strength</option><option value="endurance">Endurance</option><option value="general_fitness">General</option>
                    </select>
                  </div>
                </div>
              </>
            )}

            <div><label className="label">Email</label><input className="input" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@gym.com" /></div>
            <div><label className="label">Password</label><input className="input" type="password" required minLength={mode === "login" ? 1 : 8} value={password} onChange={(e) => setPassword(e.target.value)} placeholder="••••••••" /></div>

            <button type="submit" disabled={submitting} className="btn-primary w-full">
              {submitting && <Loader2 className="h-4 w-4 animate-spin" />}
              {mode === "login" ? "Sign in" : mode === "owner" ? "Create Gym Workspace" : "Join Member Portal"}
            </button>
          </form>

          {process.env.NEXT_PUBLIC_DEMO_MODE === "true" && (
            <div className="mt-5 space-y-2 border-t border-slate-800 pt-4">
              <button type="button" onClick={() => { setMode("login"); setEmail("owner@gymflow.demo"); setPassword("DemoPass123!"); setError(null); }} className="btn-secondary w-full text-xs">
                Fill Demo Owner (owner@gymflow.demo)
              </button>
              <button type="button" onClick={() => { setMode("login"); setEmail("riya@example.com"); setPassword("MemberPass123!"); setError(null); }} className="btn-secondary w-full text-xs">
                Fill Demo Member (riya@example.com)
              </button>
              <p className="text-center text-[11px] text-slate-500">
                Demo accounts work only when AUTO_SEED_DEMO=true (non-production).
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}