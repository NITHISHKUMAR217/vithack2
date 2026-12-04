import React, { useState } from "react";
import { Film, Sparkles, Upload } from "lucide-react";
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api/client";

interface Props {
  battles: any[];
  onRefresh: () => Promise<void>;
}

export const BattleReplayView: React.FC<Props> = ({ battles, onRefresh }) => {
  const [replayResult, setReplayResult] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runDemoReplay = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.analyzeDemoReplay();
      setReplayResult(res.replay_analysis);
    } catch (e: any) {
      setError(e?.message || "Demo replay analysis failed.");
    } finally {
      setLoading(false);
    }
  };

  const handleUploadReplay = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    setError(null);
    const fd = new FormData();
    fd.append("file", file);
    fd.append("attack_type", "Hybrid");
    fd.append("enemy_th", "14");
    try {
      const res = await api.analyzeReplay(fd);
      setReplayResult(res.replay_analysis);
      await onRefresh();
    } catch (err: any) {
      setError(err?.message || "Replay upload failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div>
          <h1 className="text-2xl font-bold text-white">Battle Replay Analyzer</h1>
          <p className="text-xs text-slate-400">
            Upload recorded MP4/WebM raids for OpenCV frame-sampled deployment wave & combat surge detection.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-700 bg-slate-800 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700">
            <Upload className="h-4 w-4 text-amber-400" />
            Upload Replay Video
            <input type="file" accept="video/*" className="hidden" onChange={handleUploadReplay} />
          </label>
          <button
            disabled={loading}
            onClick={runDemoReplay}
            className="flex items-center gap-2 rounded-xl bg-cyan-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
          >
            <Sparkles className="h-4 w-4" />
            {loading ? "Processing Frames..." : "Analyze Demo Raid Video"}
          </button>
        </div>
      </div>

      {error && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">{error}</div>}

      {replayResult && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 lg:col-span-7">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-base font-bold text-white">
                Combat Motion & Deployment Intensity ({replayResult.filename})
              </h2>
              <span className="font-mono-tech text-xs text-cyan-300">
                {replayResult.sampled_frames} frames • {replayResult.duration_sec}s
              </span>
            </div>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={replayResult.timeline}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="time_sec" stroke="#94a3b8" fontSize={11} unit="s" />
                  <YAxis stroke="#94a3b8" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: 12 }} />
                  <Area type="monotone" dataKey="motion_intensity" stroke="#38bdf8" fill="#0ea5e9" fillOpacity={0.25} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
            <p className="mt-2 text-[11px] text-slate-400">{replayResult.note}</p>
          </div>

          <div className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-5 text-xs lg:col-span-5">
            <h3 className="text-base font-bold text-white">Detected Events & Recommendations</h3>
            <div className="space-y-2">
              {(replayResult.events ?? []).length > 0 ? (
                replayResult.events.map((ev: any, i: number) => (
                  <div key={i} className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5">
                    <span className="font-mono-tech font-bold text-amber-300">[{ev.time_sec}s]</span> {ev.event}
                  </div>
                ))
              ) : (
                <div className="text-slate-400">No sharp deployment spikes separated in sampled frames.</div>
              )}
            </div>
            <div className="space-y-1.5 pt-2">
              <div className="font-bold text-emerald-300">Tactical Takeaways</div>
              {replayResult.recommendations.map((r: string, i: number) => (
                <div key={i} className="rounded-lg border border-emerald-500/25 bg-emerald-500/10 p-2.5 text-emerald-100">
                  • {r}
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Historical Battle Records */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <h2 className="mb-3 flex items-center gap-2 text-lg font-bold text-white">
          <Film className="h-5 w-5 text-purple-400" />
          Battle History Log (Actual vs Estimated)
        </h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {battles.map((b) => (
            <div key={b.id} className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-bold text-white">{b.title}</span>
                {b.is_simulated && (
                  <span className="rounded bg-cyan-500/20 px-2 py-0.5 text-[10px] font-bold text-cyan-300">
                    SIMULATED DEMO
                  </span>
                )}
              </div>
              <div className="mt-2 flex flex-wrap gap-3 font-mono-tech text-[11px]">
                <span className="text-amber-300">
                  Actual: {b.actual_stars}★ ({b.actual_destruction_pct}%)
                </span>
                <span className="text-slate-400">
                  Estimated: {b.estimated_stars}★ ({b.estimated_destruction_pct}%)
                </span>
              </div>
              <p className="mt-2 text-slate-300">{b.performance_analysis?.summary}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
