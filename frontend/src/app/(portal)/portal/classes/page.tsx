"use client";

import { useEffect, useState } from "react";
import { Loader2 } from "lucide-react";
import { apiRequest } from "@/lib/api";
import type { PortalClassItem } from "@/lib/types";

export default function PortalClassesPage() {
  const [classes, setClasses] = useState<PortalClassItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    setLoading(true);
    try {
      setClasses(await apiRequest<PortalClassItem[]>("/api/v1/portal/classes"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load classes.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const book = async (classId: string) => {
    setFeedback(null);
    setError(null);
    try {
      const res = await apiRequest<{ status: string }>(`/api/v1/portal/classes/${classId}/book`, { method: "POST" });
      setFeedback(res.status === "confirmed" ? "Seat confirmed! See you in class." : "Class is full — you are on the waitlist.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Booking failed.");
    }
  };

  const cancel = async (classId: string, bookingId: string) => {
    setFeedback(null);
    setError(null);
    try {
      await apiRequest(`/api/v1/portal/classes/${classId}/bookings/${bookingId}`, { method: "DELETE" });
      setFeedback("Booking cancelled.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cancel failed.");
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h1 className="text-2xl font-bold">Group Classes</h1>
        <p className="text-sm text-slate-400">Reserve your spot or join the automatic waitlist.</p>
      </div>
      {feedback && <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-sm text-emerald-200">{feedback}</div>}
      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-200">{error}</div>}

      {loading ? (
        <div className="flex h-40 items-center justify-center"><Loader2 className="h-5 w-5 animate-spin text-emerald-400" /></div>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {classes.map((c) => (
            <div key={c.id} className="card p-5 space-y-3">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="font-semibold">{c.title}</h2>
                  <p className="text-xs text-slate-400">{c.instructor_name} · {c.room}</p>
                  <p className="text-xs text-slate-400">{new Date(c.starts_at).toLocaleString()} ({c.duration_minutes} min)</p>
                </div>
                <span className="rounded-full bg-slate-800 px-2.5 py-1 text-xs">{c.confirmed_count}/{c.capacity}</span>
              </div>
              {c.my_booking_id ? (
                <div className="flex items-center justify-between pt-2">
                  <span className={`text-xs font-semibold ${c.my_status === "confirmed" ? "text-emerald-400" : "text-amber-300"}`}>
                    Your status: {c.my_status}
                  </span>
                  <button onClick={() => cancel(c.id, c.my_booking_id!)} className="btn-secondary px-3 py-1.5 text-xs">Cancel</button>
                </div>
              ) : (
                <button onClick={() => book(c.id)} className="btn-primary w-full">
                  {c.confirmed_count < c.capacity ? "Book Seat" : "Join Waitlist"}
                </button>
              )}
            </div>
          ))}
          {classes.length === 0 && <p className="text-sm text-slate-500">No upcoming classes posted yet.</p>}
        </div>
      )}
    </div>
  );
}