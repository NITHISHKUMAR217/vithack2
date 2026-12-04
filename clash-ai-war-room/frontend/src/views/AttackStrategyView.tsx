import React, { useState } from "react";
import { GitCompare, ShieldCheck, Sparkles, Swords } from "lucide-react";
import { api } from "../api/client";
import { VillageProfile, WarRoomAnalysisResponse } from "../types";

interface Props {
  profile: VillageProfile | null;
  result: WarRoomAnalysisResponse | null;
  onResult: (res: WarRoomAnalysisResponse) => void;
}

export const AttackStrategyView: React.FC<Props> = ({ profile, result, onResult }) => {
  const [style, setStyle] = useState<"Hybrid" | "Air" | "Ground">("Hybrid");
  const [enemyTh, setEnemyTh] = useState(profile?.town_hall ?? 14);
  const [loading, setLoading] = useState(false);

  const runComparison = async () => {
    setLoading(true);
    try {
      const res = await api.compareStrategies({
        enemy_th: enemyTh,
        preferred_style: style,
        is_demo: true,
      });
      onResult(res);
    } finally {
      setLoading(false);
    }
  };

  const strategies = result?.strategies ?? [];
  const reviewMap = Object.fromEntries((result?.critic_reviews ?? []).map((r) => [r.strategy_id, r]));

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div>
          <h1 className="text-2xl font-bold text-white">Attack Strategy & What-If Comparison</h1>
          <p className="text-xs text-slate-400">
            Compare Ground, Air, and Hybrid blueprints verified against your TH{profile?.town_hall ?? 14} troops &
            Critic Agent risk checks. All star/percentage projections are clearly labeled estimates.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {(["Hybrid", "Air", "Ground"] as const).map((st) => (
            <button
              key={st}
              onClick={() => setStyle(st)}
              className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                style === st
                  ? "bg-amber-500 text-slate-950"
                  : "border border-slate-700 bg-slate-800 text-slate-300 hover:bg-slate-700"
              }`}
            >
              {st}
            </button>
          ))}
          <select
            value={enemyTh}
            onChange={(e) => setEnemyTh(Number(e.target.value))}
            className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
          >
            {[10, 11, 12, 13, 14, 15, 16, 17].map((th) => (
              <option key={th} value={th}>
                Target TH{th}
              </option>
            ))}
          </select>
          <button
            disabled={loading}
            onClick={runComparison}
            className="flex items-center gap-2 rounded-xl bg-cyan-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
          >
            <GitCompare className="h-4 w-4" />
            {loading ? "Comparing..." : "Run What-If Comparison"}
          </button>
        </div>
      </div>

      {/* Player Unlocked Context Strip */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-xs text-slate-300">
        <span className="font-bold text-amber-300">Active Village Context:</span> TH{profile?.town_hall ?? 14} •{" "}
        {profile?.army_camp_capacity ?? 300} Army Housing • {profile?.spell_capacity ?? 11} Spell Space •{" "}
        {Object.entries(profile?.heroes ?? {})
          .map(([h, v]) => `${h.split(" ")[1] || h} Lv${v.level}${v.upgrading ? " (UPGRADING)" : ""}`)
          .join(" • ")}
      </div>

      {strategies.length > 0 ? (
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
          {strategies.map((plan) => {
            const rev = reviewMap[plan.strategy_id];
            const isSelected = result?.selected_strategy_id === plan.strategy_id;
            return (
              <div
                key={plan.strategy_id}
                className={`flex flex-col justify-between rounded-2xl border p-5 ${
                  isSelected
                    ? "border-emerald-500/50 bg-emerald-950/15 shadow-lg shadow-emerald-500/10"
                    : "border-slate-800 bg-slate-900/75"
                }`}
              >
                <div className="space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <span className="rounded bg-slate-800 px-2 py-0.5 text-[10px] font-bold uppercase text-cyan-300">
                        {plan.style}
                      </span>
                      <h2 className="mt-1 text-lg font-bold text-white">{plan.name}</h2>
                    </div>
                    {isSelected && (
                      <span className="flex items-center gap-1 rounded-full bg-emerald-500/20 px-2.5 py-0.5 text-[10px] font-bold text-emerald-300">
                        <ShieldCheck className="h-3.5 w-3.5" /> CHIEF PICK
                      </span>
                    )}
                  </div>

                  {/* Estimated vs Actual Disclaimer */}
                  <div className="grid grid-cols-2 gap-2 rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-xs">
                    <div>
                      <div className="text-[10px] text-slate-400">ESTIMATED OUTCOME</div>
                      <div className="font-mono-tech text-base font-bold text-amber-300">
                        {plan.estimated_stars}★ / {plan.estimated_destruction_pct}%
                      </div>
                    </div>
                    <div>
                      <div className="text-[10px] text-slate-400">CRITIC VERDICT</div>
                      <div
                        className={`font-mono-tech text-xs font-bold ${
                          rev?.verdict === "REJECTED"
                            ? "text-rose-400"
                            : rev?.verdict === "APPROVED_WITH_WARNINGS"
                            ? "text-amber-300"
                            : "text-emerald-400"
                        }`}
                      >
                        {rev ? `${rev.verdict} (${rev.risk_score})` : "PENDING"}
                      </div>
                    </div>
                  </div>

                  <div className="text-xs">
                    <div className="font-semibold text-slate-200">Entry & Funnel</div>
                    <p className="mt-0.5 text-slate-400">{plan.entry_point}</p>
                    <p className="mt-1 text-slate-400">{plan.funnel_plan}</p>
                  </div>

                  <div className="text-xs">
                    <div className="font-semibold text-slate-200">Army & Spells</div>
                    <div className="mt-1 flex flex-wrap gap-1.5">
                      {Object.entries(plan.army_composition).map(([k, v]) => (
                        <span key={k} className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-200">
                          {v}× {k}
                        </span>
                      ))}
                      {Object.entries(plan.spells).map(([k, v]) => (
                        <span key={k} className="rounded bg-yellow-500/15 px-2 py-0.5 text-[11px] text-yellow-200">
                          {v}× {k}
                        </span>
                      ))}
                    </div>
                  </div>

                  <div className="text-xs">
                    <div className="font-semibold text-slate-200">Hero Abilities & Spells</div>
                    <ul className="mt-1 space-y-1 text-[11px] text-slate-400">
                      {plan.spell_timings.slice(0, 2).map((s, i) => (
                        <li key={i}>• {s}</li>
                      ))}
                      {plan.hero_abilities.slice(0, 2).map((h, i) => (
                        <li key={i} className="text-purple-300">
                          • {h}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>

                {rev && (
                  <div className="mt-4 rounded-xl border border-slate-800 bg-slate-950/80 p-3 text-[11px] text-slate-300">
                    <div className="font-semibold text-rose-300">Critic Pathing / Trap Notes</div>
                    <p className="mt-0.5">{rev.trap_zone_risks[0] || rev.pathing_risks[0] || "Low structural risk."}</p>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      ) : (
        <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-slate-800 p-12 text-center">
          <Swords className="h-9 w-9 text-slate-500" />
          <p className="mt-2 text-sm text-slate-300">Run What-If Strategy Comparison to compare Ground, Air, and Hybrid plans.</p>
          <button
            onClick={runComparison}
            className="mt-3 flex items-center gap-2 rounded-xl bg-amber-500 px-4 py-2 text-xs font-bold text-slate-950"
          >
            <Sparkles className="h-4 w-4" /> Compare All 3 Styles
          </button>
        </div>
      )}
    </div>
  );
};
