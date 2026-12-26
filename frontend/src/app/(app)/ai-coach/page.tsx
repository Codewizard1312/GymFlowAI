"use client";

import { useState } from "react";
import { Loader2, Sparkles } from "lucide-react";
import { apiRequest } from "@/lib/api";
import type { NutritionResponse, WorkoutPlanResponse } from "@/lib/types";

export default function AiCoachPage() {
  const [goal, setGoal] = useState("fat_loss");
  const [exp, setExp] = useState("intermediate");
  const [days, setDays] = useState(4);
  const [equipment, setEquipment] = useState("full_gym");
  const [workout, setWorkout] = useState<WorkoutPlanResponse | null>(null);
  const [wLoading, setWLoading] = useState(false);

  const [weight, setWeight] = useState(75);
  const [height, setHeight] = useState(176);
  const [age, setAge] = useState(25);
  const [sex, setSex] = useState<"male" | "female">("male");
  const [activity, setActivity] = useState("moderate");
  const [nGoal, setNGoal] = useState("fat_loss");
  const [nutrition, setNutrition] = useState<NutritionResponse | null>(null);
  const [nLoading, setNLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleWorkout = async (e: React.FormEvent) => {
    e.preventDefault();
    setWLoading(true);
    setError(null);
    try {
      const res = await apiRequest<WorkoutPlanResponse>("/api/v1/ai/workout-plan", {
        method: "POST",
        body: JSON.stringify({ goal, experience_level: exp, days_per_week: days, equipment }),
      });
      setWorkout(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate workout plan.");
    } finally {
      setWLoading(false);
    }
  };

  const handleNutrition = async (e: React.FormEvent) => {
    e.preventDefault();
    setNLoading(true);
    setError(null);
    try {
      const res = await apiRequest<NutritionResponse>("/api/v1/ai/nutrition-plan", {
        method: "POST",
        body: JSON.stringify({
          weight_kg: weight,
          height_cm: height,
          age,
          sex,
          activity_level: activity,
          goal: nGoal,
        }),
      });
      setNutrition(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to compute nutrition plan.");
    } finally {
      setNLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">AI Coach</h1>
        <p className="text-sm text-slate-400">
          Personalized training splits (OpenAI live when configured, deterministic engine otherwise) and Mifflin-St Jeor macros.
        </p>
      </div>

      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-200">{error}</div>}

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card p-5 space-y-4">
          <h2 className="text-base font-semibold">Workout Plan Generator</h2>
          <form onSubmit={handleWorkout} className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="label">Goal</label>
              <select className="input" value={goal} onChange={(e) => setGoal(e.target.value)}>
                <option value="fat_loss">Fat Loss</option>
                <option value="muscle_gain">Muscle Gain</option>
                <option value="strength">Strength</option>
                <option value="endurance">Endurance</option>
                <option value="general_fitness">General Fitness</option>
              </select>
            </div>
            <div>
              <label className="label">Experience</label>
              <select className="input" value={exp} onChange={(e) => setExp(e.target.value)}>
                <option value="beginner">Beginner</option>
                <option value="intermediate">Intermediate</option>
                <option value="advanced">Advanced</option>
              </select>
            </div>
            <div>
              <label className="label">Days / Week</label>
              <select className="input" value={days} onChange={(e) => setDays(Number(e.target.value))}>
                {[2, 3, 4, 5, 6].map((d) => <option key={d} value={d}>{d} days</option>)}
              </select>
            </div>
            <div>
              <label className="label">Equipment</label>
              <select className="input" value={equipment} onChange={(e) => setEquipment(e.target.value)}>
                <option value="full_gym">Full Gym</option>
                <option value="dumbbells_only">Dumbbells Only</option>
                <option value="bodyweight">Bodyweight</option>
              </select>
            </div>
            <button type="submit" disabled={wLoading} className="btn-primary sm:col-span-2">
              {wLoading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
              Generate & Save Plan
            </button>
          </form>

          {workout && (
            <div className="space-y-3 border-t border-slate-800 pt-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="font-semibold text-emerald-300">{workout.title}</h3>
                <span className="rounded-full bg-slate-800 px-2.5 py-0.5 text-[11px] text-slate-300">{workout.generator_source}</span>
              </div>
              <p className="text-xs text-slate-400">{workout.note}</p>
              <div className="space-y-2">
                {workout.sessions.map((s) => (
                  <div key={s.day} className="rounded-xl bg-slate-950/70 p-3">
                    <p className="text-xs font-semibold text-white">{s.day}</p>
                    <ul className="mt-1.5 space-y-1 text-xs text-slate-300">
                      {s.exercises.map((ex) => (
                        <li key={ex.name} className="flex justify-between gap-2">
                          <span>{ex.name}</span>
                          <span className="text-slate-400">{ex.sets_reps}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="card p-5 space-y-4">
          <h2 className="text-base font-semibold">Nutrition & Macro Calculator</h2>
          <form onSubmit={handleNutrition} className="grid gap-3 sm:grid-cols-2">
            <div><label className="label">Weight (kg)</label><input className="input" type="number" value={weight} onChange={(e) => setWeight(Number(e.target.value))} /></div>
            <div><label className="label">Height (cm)</label><input className="input" type="number" value={height} onChange={(e) => setHeight(Number(e.target.value))} /></div>
            <div><label className="label">Age</label><input className="input" type="number" value={age} onChange={(e) => setAge(Number(e.target.value))} /></div>
            <div>
              <label className="label">Sex</label>
              <select className="input" value={sex} onChange={(e) => setSex(e.target.value as "male" | "female")}>
                <option value="male">Male</option>
                <option value="female">Female</option>
              </select>
            </div>
            <div>
              <label className="label">Activity</label>
              <select className="input" value={activity} onChange={(e) => setActivity(e.target.value)}>
                <option value="sedentary">Sedentary</option>
                <option value="light">Light</option>
                <option value="moderate">Moderate</option>
                <option value="high">High</option>
              </select>
            </div>
            <div>
              <label className="label">Goal</label>
              <select className="input" value={nGoal} onChange={(e) => setNGoal(e.target.value)}>
                <option value="fat_loss">Fat Loss</option>
                <option value="maintenance">Maintenance</option>
                <option value="muscle_gain">Muscle Gain</option>
              </select>
            </div>
            <button type="submit" disabled={nLoading} className="btn-primary sm:col-span-2">
              {nLoading && <Loader2 className="h-4 w-4 animate-spin" />} Calculate Daily Targets
            </button>
          </form>

          {nutrition && (
            <div className="space-y-3 border-t border-slate-800 pt-4">
              <div className="grid grid-cols-3 gap-3 text-center">
                <div className="rounded-xl bg-slate-950/70 p-3"><p className="text-xs text-slate-400">Calories</p><p className="text-lg font-bold text-emerald-400">{nutrition.target_calories_kcal}</p></div>
                <div className="rounded-xl bg-slate-950/70 p-3"><p className="text-xs text-slate-400">Protein</p><p className="text-lg font-bold">{nutrition.macros.protein_g}g</p></div>
                <div className="rounded-xl bg-slate-950/70 p-3"><p className="text-xs text-slate-400">Hydration</p><p className="text-lg font-bold text-sky-400">{nutrition.hydration_liters}L</p></div>
              </div>
              <p className="text-xs text-slate-300">
                Carbs: <strong>{nutrition.macros.carbs_g}g</strong> · Fat: <strong>{nutrition.macros.fat_g}g</strong> · BMR: {nutrition.bmr_kcal} kcal · TDEE: {nutrition.tdee_kcal} kcal
              </p>
              <p className="text-[11px] text-slate-500">{nutrition.disclaimer}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}