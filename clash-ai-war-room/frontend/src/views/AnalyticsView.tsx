import React, { useEffect, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { BarChart3 } from "lucide-react";
import { api } from "../api/client";

export const AnalyticsView: React.FC = () => {
  const [summary, setSummary] = useState<any>(null);

  useEffect(() => {
    api.analyticsSummary().then(setSummary).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <h1 className="flex items-center gap-2 text-2xl font-bold text-white">
          <BarChart3 className="h-6 w-6 text-amber-400" />
          War Room Performance Analytics
        </h1>
        <p className="text-xs text-slate-400">
          Compares AI estimated outcomes vs actual battle destruction %, hero progression, and builder utilization.
        </p>
      </div>

      {summary && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
              <div className="text-xs text-slate-400">WAR ROOM SESSIONS</div>
              <div className="mt-1 font-mono-tech text-3xl font-bold text-white">
                {summary.total_war_room_sessions}
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
              <div className="text-xs text-slate-400">BUILDER UTILIZATION</div>
              <div className="mt-1 font-mono-tech text-3xl font-bold text-emerald-400">
                {summary.builder_utilization_pct}%
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
              <div className="text-xs text-slate-400">AVG ESTIMATED %</div>
              <div className="mt-1 font-mono-tech text-3xl font-bold text-sky-400">
                {summary.avg_estimated_destruction_pct}%
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
              <div className="text-xs text-slate-400">AVG ACTUAL %</div>
              <div className="mt-1 font-mono-tech text-3xl font-bold text-amber-400">
                {summary.avg_actual_destruction_pct}%
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
              <h2 className="mb-3 text-base font-bold text-white">Estimated vs Actual Destruction %</h2>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={summary.battle_series}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="name" stroke="#94a3b8" fontSize={11} />
                    <YAxis stroke="#94a3b8" fontSize={11} domain={[0, 100]} />
                    <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: 12 }} />
                    <Legend />
                    <Bar dataKey="estimated" name="Estimated %" fill="#38bdf8" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="actual" name="Actual %" fill="#22c55e" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
              <h2 className="mb-3 text-base font-bold text-white">Hero Level vs Town Hall Cap</h2>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={summary.hero_progress}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="hero" stroke="#94a3b8" fontSize={11} />
                    <YAxis stroke="#94a3b8" fontSize={11} />
                    <Tooltip contentStyle={{ backgroundColor: "#0f172a", borderColor: "#334155", fontSize: 12 }} />
                    <Legend />
                    <Bar dataKey="level" name="Current Level" fill="#f59e0b" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="max" name="TH Cap" fill="#334155" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
