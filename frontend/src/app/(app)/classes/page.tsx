"use client";

import { useEffect, useState } from "react";
import { Loader2, Plus, UserPlus, X } from "lucide-react";
import { apiRequest } from "@/lib/api";
import type { ClassSession, Member } from "@/lib/types";

export default function ClassesPage() {
  const [classes, setClasses] = useState<ClassSession[]>([]);
  const [members, setMembers] = useState<Member[]>([]);
  const [loading, setLoading] = useState(true);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [showCreate, setShowCreate] = useState(false);
  const [title, setTitle] = useState("");
  const [instructor, setInstructor] = useState("");
  const [capacity, setCapacity] = useState(10);
  const [selectedMember, setSelectedMember] = useState<Record<string, string>>({});

  const load = async () => {
    setLoading(true);
    try {
      const [cList, mList] = await Promise.all([
        apiRequest<ClassSession[]>("/api/v1/classes"),
        apiRequest<Member[]>("/api/v1/members?status=active"),
      ]);
      setClasses(cList);
      setMembers(mList);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load classes.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    try {
      await apiRequest("/api/v1/classes", {
        method: "POST",
        body: JSON.stringify({
          title,
          category: "HIIT",
          instructor_name: instructor,
          room: "Studio A",
          starts_at: new Date(Date.now() + 86400_000).toISOString(),
          duration_minutes: 60,
          capacity,
        }),
      });
      setTitle("");
      setInstructor("");
      setShowCreate(false);
      setFeedback("Class session created.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create class.");
    }
  };

  const handleBook = async (classId: string) => {
    const memberId = selectedMember[classId] || members[0]?.id;
    if (!memberId) return;
    setError(null);
    setFeedback(null);
    try {
      const res = await apiRequest<{ status: string }>(`/api/v1/classes/${classId}/book`, {
        method: "POST",
        body: JSON.stringify({ member_id: memberId }),
      });
      setFeedback(`Booking recorded with status: ${res.status}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Booking failed.");
    }
  };

  const handleCancel = async (classId: string, bookingId: string) => {
    setError(null);
    setFeedback(null);
    try {
      const res = await apiRequest<{ promoted_member_id: string | null }>(
        `/api/v1/classes/${classId}/bookings/${bookingId}`,
        { method: "DELETE" }
      );
      setFeedback(
        res.promoted_member_id
          ? "Booking cancelled and next waitlisted member was automatically promoted!"
          : "Booking cancelled."
      );
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cancellation failed.");
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold">Classes & Waitlists</h1>
          <p className="text-sm text-slate-400">Cancelling a confirmed seat automatically promotes the oldest waitlisted member.</p>
        </div>
        <button onClick={() => setShowCreate(!showCreate)} className="btn-primary">
          <Plus className="h-4 w-4" /> New Class
        </button>
      </div>

      {feedback && <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 px-4 py-2.5 text-sm text-emerald-200">{feedback}</div>}
      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-200">{error}</div>}

      {showCreate && (
        <form onSubmit={handleCreate} className="card grid gap-4 p-5 sm:grid-cols-4">
          <input className="input" required placeholder="Class title" value={title} onChange={(e) => setTitle(e.target.value)} />
          <input className="input" required placeholder="Instructor" value={instructor} onChange={(e) => setInstructor(e.target.value)} />
          <input className="input" type="number" min={1} max={200} value={capacity} onChange={(e) => setCapacity(Number(e.target.value))} />
          <button type="submit" className="btn-primary">Create Session</button>
        </form>
      )}

      {loading ? (
        <div className="flex h-40 items-center justify-center"><Loader2 className="h-5 w-5 animate-spin text-emerald-400" /></div>
      ) : (
        <div className="grid gap-5 lg:grid-cols-2">
          {classes.map((c) => (
            <div key={c.id} className="card p-5 space-y-4">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <h2 className="text-base font-semibold">{c.title}</h2>
                  <p className="text-xs text-slate-400">{c.instructor_name} · {c.room} · {new Date(c.starts_at).toLocaleString()}</p>
                </div>
                <span className="rounded-full bg-emerald-500/15 px-2.5 py-1 text-xs font-semibold text-emerald-300">
                  {c.confirmed_count}/{c.capacity} · {c.waitlisted_count} waitlist
                </span>
              </div>

              <div className="flex gap-2">
                <select
                  className="input flex-1"
                  value={selectedMember[c.id] || members[0]?.id || ""}
                  onChange={(e) => setSelectedMember((prev) => ({ ...prev, [c.id]: e.target.value }))}
                >
                  {members.map((m) => (
                    <option key={m.id} value={m.id}>{m.full_name}</option>
                  ))}
                </select>
                <button onClick={() => handleBook(c.id)} disabled={members.length === 0} className="btn-secondary shrink-0">
                  <UserPlus className="h-4 w-4" /> Book
                </button>
              </div>

              <div className="space-y-1.5">
                {c.bookings.map((b) => (
                  <div key={b.id} className="flex items-center justify-between rounded-lg bg-slate-950/60 px-3 py-2 text-xs">
                    <span>{b.member_name}</span>
                    <div className="flex items-center gap-2">
                      <span className={b.status === "confirmed" ? "text-emerald-400 font-medium" : "text-amber-300 font-medium"}>{b.status}</span>
                      <button onClick={() => handleCancel(c.id, b.id)} className="text-slate-400 hover:text-rose-300" aria-label="Cancel booking">
                        <X className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}