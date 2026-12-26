import Link from "next/link";
import { Activity, BarChart3, Brain, CalendarCheck, CreditCard, ShieldCheck, Zap } from "lucide-react";

const features = [
  {
    icon: ShieldCheck,
    title: "Multi-Tenant Security & RLS",
    desc: "Strict gym_id tenant isolation on every API query plus PostgreSQL Row Level Security policies and scrypt password hashing.",
  },
  {
    icon: BarChart3,
    title: "Real DB-Driven Analytics",
    desc: "MRR, revenue trends, 7-day attendance, churn rate, and class occupancy computed straight from persisted records.",
  },
  {
    icon: Brain,
    title: "ML Churn Prediction",
    desc: "Trained scikit-learn churn classifier with 5-fold CV metrics, risk tiering, and actionable retention playbooks.",
  },
  {
    icon: Activity,
    title: "AI Coach & CV Form Analyzer",
    desc: "Workout & Mifflin-St Jeor macro plans alongside exact joint-angle biomechanical analysis and frame telemetry.",
  },
  {
    icon: CreditCard,
    title: "Verified Payments & Idempotency",
    desc: "Duplicate-proof order creation, manual desk receipts, and Razorpay HMAC-SHA256 signature & webhook verification.",
  },
  {
    icon: Zap,
    title: "Idempotent Automations",
    desc: "Renewal reminders, churn risk scans, and waitlist auto-promotion backed by unique deduplication keys.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-gradient-to-b from-slate-950 via-slate-950 to-slate-900">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-4 py-5 sm:px-6">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-500 text-slate-950 font-black">
            G
          </div>
          <span className="text-lg font-bold tracking-tight">GymFlow AI</span>
        </div>
        <div className="flex items-center gap-3">
          <Link href="/login" className="btn-secondary">
            Sign in
          </Link>
          <Link href="/login?mode=register" className="btn-primary">
            Start free
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 pb-20 pt-10 sm:px-6 sm:pt-16">
        <div className="mx-auto max-w-3xl text-center">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs font-medium text-emerald-300">
            <CalendarCheck className="h-3.5 w-3.5" /> Full-Stack Multi-Tenant SaaS Platform
          </span>
          <h1 className="mt-5 text-4xl font-extrabold tracking-tight sm:text-5xl">
            Run a smarter gym with <span className="text-emerald-400">real AI & ML</span>
          </h1>
          <p className="mt-4 text-base text-slate-400 sm:text-lg">
            Manage members, check-ins, waitlisted classes, verified payments, churn predictions,
            workout plans, and form checks — built with FastAPI, Next.js, scikit-learn, and
            Supabase PostgreSQL RLS.
          </p>
          <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <Link href="/dashboard" className="btn-primary w-full sm:w-auto px-6 py-3">
              Owner Console
            </Link>
            <Link href="/login" className="btn-secondary w-full sm:w-auto px-6 py-3">
              Member Portal & Sign In
            </Link>
          </div>
        </div>

        <section className="mt-16 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {features.map((f) => {
            const Icon = f.icon;
            return (
              <div key={f.title} className="card p-6">
                <div className="mb-4 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-500/15 text-emerald-400">
                  <Icon className="h-5 w-5" />
                </div>
                <h2 className="text-base font-semibold">{f.title}</h2>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">{f.desc}</p>
              </div>
            );
          })}
        </section>
      </main>
    </div>
  );
}