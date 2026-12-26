"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { CalendarDays, Dumbbell, Home, Loader2, LogOut, Receipt } from "lucide-react";
import { useAuth } from "@/lib/auth";

const memberNav = [
  { href: "/portal", label: "My Gym", icon: Home },
  { href: "/portal/classes", label: "Classes", icon: CalendarDays },
  { href: "/portal/workouts", label: "Workouts", icon: Dumbbell },
  { href: "/portal/payments", label: "Receipts", icon: Receipt },
];

export default function PortalLayout({ children }: { children: React.ReactNode }) {
  const { user, gym, loading, logout } = useAuth();
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    } else if (!loading && user && user.role !== "member") {
      router.replace("/dashboard");
    }
  }, [loading, user, router]);

  if (loading || !user || user.role !== "member") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-950">
        <Loader2 className="h-6 w-6 animate-spin text-emerald-400" />
      </div>
    );
  }

  const handleLogout = () => {
    logout();
    router.replace("/login");
  };

  return (
    <div className="flex min-h-screen bg-slate-950">
      <aside className="hidden w-60 shrink-0 flex-col border-r border-slate-800/80 bg-slate-950/90 p-4 md:flex">
        <Link href="/portal" className="mb-6 flex items-center gap-2.5 px-2">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-500 font-black text-slate-950">G</div>
          <div className="min-w-0">
            <p className="truncate text-sm font-bold text-white">{gym?.name || "GymFlow AI"}</p>
            <p className="truncate text-xs text-emerald-400">Member Portal</p>
          </div>
        </Link>

        <nav className="flex-1 space-y-1">
          {memberNav.map((item) => {
            const Icon = item.icon;
            const active = pathname === item.href;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={`flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                  active ? "bg-emerald-500/15 text-emerald-300" : "text-slate-400 hover:bg-slate-900 hover:text-slate-100"
                }`}
              >
                <Icon className="h-4 w-4" />
                {item.label}
              </Link>
            );
          })}
        </nav>

        <button onClick={handleLogout} className="btn-secondary mt-4 w-full justify-start">
          <LogOut className="h-4 w-4" /> Sign out
        </button>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col pb-20 md:pb-0">
        <header className="flex items-center justify-between border-b border-slate-800/80 px-4 py-3 md:hidden">
          <div>
            <p className="text-sm font-bold">{gym?.name || "GymFlow AI"}</p>
            <p className="text-[11px] text-emerald-400">Member Portal</p>
          </div>
          <button onClick={handleLogout} className="rounded-lg p-2 text-slate-400 hover:bg-slate-800" aria-label="Sign out">
            <LogOut className="h-4 w-4" />
          </button>
        </header>
        <main className="mx-auto w-full max-w-4xl flex-1 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>

      <nav className="fixed bottom-0 left-0 right-0 z-40 flex items-center justify-around border-t border-slate-800 bg-slate-950/95 py-2 backdrop-blur md:hidden">
        {memberNav.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href;
          return (
            <Link key={item.href} href={item.href} className={`flex flex-col items-center gap-1 px-3 py-1 text-[11px] font-medium ${active ? "text-emerald-400" : "text-slate-400"}`}>
              <Icon className="h-4 w-4" />
              {item.label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}