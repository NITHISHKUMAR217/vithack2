import React from "react";
import { AlertTriangle, CheckCircle2, ClipboardCheck, RefreshCw } from "lucide-react";

interface Props {
  warReadiness: any;
  onRefresh: () => Promise<void>;
}

export const WarPrepView: React.FC<Props> = ({ warReadiness, onRefresh }) => {
  const score = warReadiness?.war_readiness_score ?? 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div>
          <h1 className="text-2xl font-bold text-white">War Preparation & Readiness Score (Agent 7)</h1>
          <p className="text-xs text-slate-400">
            Transparent 100-point evaluation of Army, Heroes, Spells, Clan Castle, Lab, Defenses, and Upgrade Conflicts.
          </p>
        </div>
        <button
          onClick={onRefresh}
          className="flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-800 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700"
        >
          <RefreshCw className="h-4 w-4" />
          Recalculate Score
        </button>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Score Gauge + Breakdown */}
        <div className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-6 lg:col-span-5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-slate-400">Overall Readiness</span>
            <span
              className={`rounded-full px-3 py-0.5 text-xs font-bold ${
                score >= 85
                  ? "bg-emerald-500/20 text-emerald-300"
                  : score >= 65
                  ? "bg-amber-500/20 text-amber-300"
                  : "bg-rose-500/20 text-rose-300"
              }`}
            >
              {score >= 85 ? "WAR READY" : score >= 65 ? "PREP NEEDED" : "HIGH RISK"}
            </span>
          </div>
          <div className="flex items-baseline gap-2">
            <span className="font-mono-tech text-6xl font-bold text-white">{score}</span>
            <span className="text-xl text-slate-400">/ 100</span>
          </div>

          <div className="space-y-3 pt-2">
            {(warReadiness?.breakdown ?? []).map((b: any, idx: number) => {
              const pct = Math.round((b.score / Math.max(1, b.max)) * 100);
              return (
                <div key={idx} className="text-xs">
                  <div className="flex justify-between">
                    <span className="font-semibold text-slate-200">{b.factor}</span>
                    <span className="font-mono-tech text-cyan-300">
                      {b.score} / {b.max} ({b.detail})
                    </span>
                  </div>
                  <div className="mt-1 h-2 w-full overflow-hidden rounded-full bg-slate-950">
                    <div className="h-full rounded-full bg-amber-400" style={{ width: `${pct}%` }} />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Checklist & Training Priorities */}
        <div className="space-y-5 lg:col-span-7">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
            <h2 className="mb-3 flex items-center gap-2 text-lg font-bold text-white">
              <ClipboardCheck className="h-5 w-5 text-emerald-400" />
              Pre-War Action Checklist
            </h2>
            <div className="space-y-2.5">
              {(warReadiness?.checklist ?? []).map((c: any) => (
                <div
                  key={c.id}
                  className={`flex items-start gap-3 rounded-xl border p-3.5 text-xs ${
                    c.done
                      ? "border-emerald-500/30 bg-emerald-500/10"
                      : "border-amber-500/30 bg-amber-500/10"
                  }`}
                >
                  {c.done ? (
                    <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                  ) : (
                    <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                  )}
                  <div>
                    <div className="font-bold text-white">{c.title}</div>
                    <div className="mt-0.5 text-slate-300">{c.detail}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 text-xs">
            <h3 className="text-base font-bold text-white">Troop Training Priorities</h3>
            <ul className="mt-2.5 space-y-2 text-slate-300">
              {(warReadiness?.training_priorities ?? []).map((p: string, i: number) => (
                <li key={i} className="rounded-lg border border-slate-800 bg-slate-950/60 p-2.5">
                  {p}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
};
