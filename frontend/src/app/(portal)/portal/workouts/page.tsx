"use client";

import { useEffect, useState } from "react";
import { Loader2, Sparkles } from "lucide-react";
import { apiRequest } from "@/lib/api";
import type { WorkoutPlanResponse } from "@/lib/types";

interface SavedWorkout {
  id: string;
  title: string;
  goal: string;
  days_per_week: number;
  generator_source: string;
  plan: WorkoutPlanResponse;
  created_at: string;
}

export default function PortalWorkoutsPage() {
  const [saved, setSaved] = useState<SavedWorkout[]>([]);
  const [goal, setGoal] = useState("fat_loss");
  const [exp, setExp] = useState("beginner");
  const [days, setDays] = useState(3);
  const [equipment, setEquipment] = useState("full_gym");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = async () => {
    try {
      setSaved(await apiRequest<SavedWorkout[]>("/api/v1/portal/workouts"));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not load saved workouts.");
    }
  };

  useEffect(() => {
    load();
  }, []);

  const generate = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      await apiRequest<WorkoutPlanResponse>("/api/v1/portal/workouts", {
        method: "POST",
        body: JSON.stringify({ goal, experience_level: exp, days_per_week: days, equipment }),
      });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Workout generation failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">My AI Workouts</h1>
        <p className="text-sm text-slate-400">Generate and revisit personalized workout plans saved to your profile.</p>
      </div>
      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-200">{error}</div>}

      <form onSubmit={generate} className="card grid gap-3 p-5 sm:grid-cols-2 md:grid-cols-5">
        <select className="input" value={goal} onChange={(e) => setGoal(e.target.value)}>
          <option value="fat_loss">Fat Loss</option><option value="muscle_gain">Muscle Gain</option><option value="strength">Strength</option><option value="endurance">Endurance</option>
        </select>
        <select className="input" value={exp} onChange={(e) => setExp(e.target.value)}>
          <option value="beginner">Beginner</option><option value="intermediate">Intermediate</option><option value="advanced">Advanced</option>
        </select>
        <select className="input" value={days} onChange={(e) => setDays(Number(e.target.value))}>
          {[2, 3, 4, 5, 6].map((d) => <option key={d} value={d}>{d} days/wk</option>)}
        </select>
        <select className="input" value={equipment} onChange={(e) => setEquipment(e.target.value)}>
          <option value="full_gym">Full Gym</option><option value="dumbbells_only">Dumbbells</option><option value="bodyweight">Bodyweight</option>
        </select>
        <button type="submit" disabled={loading} className="btn-primary">
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />} Generate
        </button>
      </form>

      <div className="space-y-4">
        {saved.map((w) => (
          <div key={w.id} className="card p-5 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-semibold text-emerald-300">{w.title}</h2>
              <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-[11px] text-slate-300">{w.generator_source}</span>
            </div>
            <div className="grid gap-3 md:grid-cols-2">
              {w.plan.sessions.map((s) => (
                <div key={s.day} className="rounded-xl bg-slate-950/70 p-3 text-xs">
                  <p className="font-semibold text-white">{s.day}</p>
                  <ul className="mt-1.5 space-y-1 text-slate-300">
                    {s.exercises.map((ex) => (
                      <li key={ex.name} className="flex justify-between gap-2">
                        <span>{ex.name}</span><span className="text-slate-400">{ex.sets_reps}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>
        ))}
        {saved.length === 0 && <p className="text-sm text-slate-500">No saved plans yet — generate your first plan above!</p>}
      </div>
    </div>
  );
}