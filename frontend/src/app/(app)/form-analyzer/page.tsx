"use client";

import { useState } from "react";
import { Activity, Loader2, Upload } from "lucide-react";
import { apiRequest } from "@/lib/api";
import type { CvAngleResponse, CvImageResponse } from "@/lib/types";

export default function FormAnalyzerPage() {
  const [exercise, setExercise] = useState<"squat" | "pushup" | "bicep_curl" | "shoulder_press">("squat");
  const [ax, setAx] = useState(0);
  const [ay, setAy] = useState(1);
  const [bx, setBx] = useState(0);
  const [by, setBy] = useState(0);
  const [cx, setCx] = useState(1);
  const [cy, setCy] = useState(0);
  const [angleRes, setAngleRes] = useState<CvAngleResponse | null>(null);
  const [imgRes, setImgRes] = useState<CvImageResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [imgLoading, setImgLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleAnalyzeAngles = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    try {
      const res = await apiRequest<CvAngleResponse>("/api/v1/cv/analyze-angles", {
        method: "POST",
        body: JSON.stringify({
          exercise,
          point_a: { x: ax, y: ay },
          point_b: { x: bx, y: by },
          point_c: { x: cx, y: cy },
          previous_stage: angleRes?.stage || "up",
        }),
      });
      setAngleRes(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Angle calculation failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setImgLoading(true);
    setError(null);
    try {
      const form = new FormData();
      form.append("exercise", exercise);
      form.append("file", file);
      const res = await apiRequest<CvImageResponse>("/api/v1/cv/analyze-image", {
        method: "POST",
        body: form,
      });
      setImgRes(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Image telemetry failed.");
    } finally {
      setImgLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold">CV Form Analyzer</h1>
        <p className="text-sm text-slate-400">
          Exact vector-geometry joint angle analysis + real server-side Pillow/NumPy frame quality telemetry.
        </p>
      </div>

      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-sm text-rose-200">{error}</div>}

      <div className="grid gap-6 lg:grid-cols-2">
        <form onSubmit={handleAnalyzeAngles} className="card p-5 space-y-4">
          <h2 className="text-base font-semibold flex items-center gap-2"><Activity className="h-4 w-4 text-emerald-400" /> Joint Angle Calculator</h2>
          <div>
            <label className="label">Exercise</label>
            <select className="input" value={exercise} onChange={(e) => setExercise(e.target.value as typeof exercise)}>
              <option value="squat">Squat (hip-knee-ankle)</option>
              <option value="pushup">Push-Up (shoulder-elbow-wrist)</option>
              <option value="bicep_curl">Bicep Curl (shoulder-elbow-wrist)</option>
              <option value="shoulder_press">Shoulder Press (hip-shoulder-elbow)</option>
            </select>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <div><label className="label">Point A (x)</label><input className="input" type="number" step="0.1" value={ax} onChange={(e) => setAx(Number(e.target.value))} /></div>
            <div><label className="label">Point B (x)</label><input className="input" type="number" step="0.1" value={bx} onChange={(e) => setBx(Number(e.target.value))} /></div>
            <div><label className="label">Point C (x)</label><input className="input" type="number" step="0.1" value={cx} onChange={(e) => setCx(Number(e.target.value))} /></div>
            <div><label className="label">Point A (y)</label><input className="input" type="number" step="0.1" value={ay} onChange={(e) => setAy(Number(e.target.value))} /></div>
            <div><label className="label">Point B (y)</label><input className="input" type="number" step="0.1" value={by} onChange={(e) => setBy(Number(e.target.value))} /></div>
            <div><label className="label">Point C (y)</label><input className="input" type="number" step="0.1" value={cy} onChange={(e) => setCy(Number(e.target.value))} /></div>
          </div>
          <button type="submit" disabled={loading} className="btn-primary w-full">
            {loading && <Loader2 className="h-4 w-4 animate-spin" />} Compute Angle & Form Score
          </button>

          {angleRes && (
            <div className="rounded-xl bg-slate-950/70 p-4 space-y-2 border border-slate-800">
              <div className="flex items-center justify-between">
                <span className="text-lg font-bold text-emerald-400">{angleRes.joint_angle_deg}°</span>
                <span className="rounded-full bg-emerald-500/15 px-2.5 py-0.5 text-xs text-emerald-300">
                  Stage: {angleRes.stage} · Score {angleRes.form_score}/100
                </span>
              </div>
              <p className="text-xs text-slate-300">{angleRes.cues.join(" ")}</p>
              <p className="text-[11px] text-slate-500">Engine: {angleRes.engine} · Joint: {angleRes.joint_label}</p>
            </div>
          )}
        </form>

        <div className="card p-5 space-y-4">
          <h2 className="text-base font-semibold flex items-center gap-2"><Upload className="h-4 w-4 text-sky-400" /> Frame Quality Telemetry</h2>
          <p className="text-xs text-slate-400">
            Upload a gym workout snapshot (PNG/JPEG/WebP, max 6 MB). The backend runs real Pillow & NumPy exposure, contrast, sharpness, and resolution checks.
          </p>
          <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 bg-slate-950/50 p-8 text-center transition hover:border-emerald-500/60">
            {imgLoading ? <Loader2 className="h-6 w-6 animate-spin text-emerald-400" /> : <Upload className="h-6 w-6 text-slate-400" />}
            <span className="mt-2 text-sm text-slate-300">Click to select an exercise frame</span>
            <input type="file" accept="image/*" className="hidden" onChange={handleUpload} />
          </label>

          {imgRes && (
            <div className="rounded-xl bg-slate-950/70 p-4 space-y-2 border border-slate-800 text-xs">
              <div className="flex justify-between font-semibold">
                <span>Quality Score: {imgRes.form_score}/100</span>
                <span>{imgRes.width}×{imgRes.height}px</span>
              </div>
              <p className="text-slate-400">
                Brightness: {imgRes.mean_brightness} · Contrast σ: {imgRes.contrast_std} · Sharpness: {imgRes.sharpness_index}
              </p>
              <ul className="list-disc pl-4 text-slate-300 space-y-1">
                {imgRes.cues.map((c) => <li key={c}>{c}</li>)}
              </ul>
              <p className="text-[11px] text-amber-300/90">{imgRes.note}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}