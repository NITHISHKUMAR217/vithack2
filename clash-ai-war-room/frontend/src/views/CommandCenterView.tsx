import React from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Cpu,
  FlaskConical,
  Hammer,
  MonitorPlay,
  ShieldAlert,
  Sparkles,
  Swords,
} from "lucide-react";
import { BuilderTask, NavTab, VillageProfile, WarRoomAnalysisResponse, WarSchedule } from "../types";

interface Props {
  profile: VillageProfile | null;
  builders: BuilderTask[];
  wars: WarSchedule[];
  warReadiness: any;
  upgradePlan: any;
  lastWarRoom: WarRoomAnalysisResponse | null;
  screenConnected: boolean;
  onNavigate: (tab: NavTab) => void;
  onRunDemoWarRoom: () => void;
}

export const CommandCenterView: React.FC<Props> = ({
  profile,
  builders,
  wars,
  warReadiness,
  upgradePlan,
  lastWarRoom,
  screenConnected,
  onNavigate,
  onRunDemoWarRoom,
}) => {
  const idleBuilders = builders.filter((b) => b.status === "idle");
  const activeBuilders = builders.filter((b) => b.status === "in_progress");
  const labIdle = (profile?.lab_current_research?.status ?? "idle") === "idle";
  const heroes = Object.entries(profile?.heroes ?? {});
  const nextWar = wars[0];

  return (
    <div className="space-y-6">
      {/* Top Hero Banner */}
      <div className="relative overflow-hidden rounded-2xl border border-amber-500/25 bg-gradient-to-r from-slate-900 via-[#0d1525] to-slate-900 p-6 shadow-xl">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-amber-400">
              <Sparkles className="h-3.5 w-3.5" />
              8-Agent Autonomous Tactical Command
            </div>
            <h1 className="mt-1 text-3xl font-bold text-white">
              Welcome back, {profile?.player_name ?? "Chief Commander"} — Town Hall {profile?.town_hall ?? 14}
            </h1>
            <p className="mt-1 max-w-2xl text-sm text-slate-300">
              Recommendation-only Clash of Clans War Room. Stream mobile/laptop gameplay for live tactical overlays or
              optimize builders, Lab, and CWL hero safety.
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <button
              onClick={() => onNavigate("live-battle")}
              className="flex items-center gap-2 rounded-xl bg-emerald-500 px-4 py-2.5 text-sm font-semibold text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:bg-emerald-400"
            >
              <MonitorPlay className="h-4 w-4" />
              {screenConnected ? "Live Screen Connected" : "Connect Live Screen"}
            </button>
            <button
              onClick={onRunDemoWarRoom}
              className="flex items-center gap-2 rounded-xl border border-cyan-400/40 bg-cyan-500/15 px-4 py-2.5 text-sm font-semibold text-cyan-200 transition hover:bg-cyan-500/25"
            >
              <Cpu className="h-4 w-4" />
              Run Hackathon Demo
            </button>
          </div>
        </div>
      </div>

      {/* Key KPI Strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>WAR READINESS SCORE</span>
            <Swords className="h-4 w-4 text-amber-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="font-mono-tech text-3xl font-bold text-white">
              {warReadiness?.war_readiness_score ?? "--"}
            </span>
            <span className="text-sm text-slate-400">/ 100</span>
          </div>
          <p className="mt-1 text-xs text-slate-400">
            {nextWar ? `${nextWar.war_name} in ${nextWar.hours_until_start}h` : "No war scheduled"}
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>BUILDER STATUS</span>
            <Hammer className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="font-mono-tech text-3xl font-bold text-white">{activeBuilders.length}</span>
            <span className="text-sm text-slate-400">/ {builders.length} Active</span>
          </div>
          <p className={`mt-1 text-xs ${idleBuilders.length > 0 ? "text-amber-400" : "text-emerald-400"}`}>
            {idleBuilders.length > 0
              ? `${idleBuilders.length} Idle Builder — assign now!`
              : "All builders working"}
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>LABORATORY</span>
            <FlaskConical className="h-4 w-4 text-purple-400" />
          </div>
          <div className="mt-2 font-mono-tech text-2xl font-bold text-white">
            {labIdle ? "IDLE" : "RESEARCHING"}
          </div>
          <p className={`mt-1 text-xs ${labIdle ? "text-rose-400" : "text-emerald-400"}`}>
            {labIdle
              ? "Queue a troop/spell upgrade immediately"
              : `${profile?.lab_current_research?.troop_or_spell}`}
          </p>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>LIVE SCREEN LINK</span>
            <Activity className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-2 font-mono-tech text-2xl font-bold text-white">
            {screenConnected ? "STREAMING" : "STANDBY"}
          </div>
          <p className="mt-1 text-xs text-slate-400">
            Browser getDisplayMedia / OBS Virtual Cam (No scrcpy)
          </p>
        </div>
      </div>

      {/* Middle Grid: Hero Readiness + Alerts + Strategy */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
        {/* Hero Readiness */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-bold text-white">Hero Readiness & War Lock</h2>
            <button
              onClick={() => onNavigate("upgrade-intelligence")}
              className="text-xs font-medium text-cyan-400 hover:underline"
            >
              Manage →
            </button>
          </div>
          <div className="space-y-3">
            {heroes.map(([name, info]) => {
              const pct = Math.min(100, Math.round((info.level / Math.max(1, info.max_level)) * 100));
              return (
                <div key={name} className="rounded-xl border border-slate-800/80 bg-slate-950/60 p-3">
                  <div className="flex items-center justify-between text-sm">
                    <span className="font-medium text-slate-200">{name}</span>
                    <span className="font-mono-tech text-xs text-amber-300">
                      Lv {info.level}/{info.max_level}
                    </span>
                  </div>
                  <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                    <div className="h-full rounded-full bg-amber-400" style={{ width: `${pct}%` }} />
                  </div>
                  <div className="mt-1.5 flex items-center justify-between text-[11px]">
                    <span className={info.upgrading ? "text-rose-400" : "text-emerald-400"}>
                      {info.upgrading ? `Upgrading (${info.hours_remaining}h left)` : "Awake & War Ready"}
                    </span>
                    <span className="text-slate-500">{pct}% TH cap</span>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Upgrade & CWL Alerts */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-bold text-white">War Room Alerts & Schedule</h2>
            <button
              onClick={() => onNavigate("war-preparation")}
              className="text-xs font-medium text-cyan-400 hover:underline"
            >
              Checklist →
            </button>
          </div>
          <div className="space-y-2.5">
            {(upgradePlan?.alerts ?? []).slice(0, 4).map((a: any, idx: number) => (
              <div
                key={idx}
                className={`flex gap-2.5 rounded-xl border p-3 text-xs ${
                  a.severity === "critical" || a.severity === "high"
                    ? "border-rose-500/30 bg-rose-500/10 text-rose-200"
                    : "border-amber-500/30 bg-amber-500/10 text-amber-200"
                }`}
              >
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{a.message}</span>
              </div>
            ))}
            {(warReadiness?.checklist ?? []).slice(0, 3).map((chk: any) => (
              <div
                key={chk.id}
                className="flex items-start gap-2.5 rounded-xl border border-slate-800 bg-slate-950/60 p-3 text-xs"
              >
                {chk.done ? (
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                ) : (
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
                )}
                <div>
                  <div className="font-semibold text-slate-200">{chk.title}</div>
                  <div className="text-slate-400">{chk.detail}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Latest Multi-Agent Recommendation */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-bold text-white">Latest War Room Decision</h2>
            <button
              onClick={() => onNavigate("ai-war-room")}
              className="text-xs font-medium text-cyan-400 hover:underline"
            >
              Open War Room →
            </button>
          </div>
          {lastWarRoom ? (
            <div className="space-y-3">
              {lastWarRoom.is_simulated && (
                <div className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 px-3 py-1.5 text-xs font-semibold text-cyan-300">
                  SIMULATED DEMO DATASET
                </div>
              )}
              <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 p-3.5">
                <div className="text-xs font-semibold uppercase text-emerald-300">
                  Chief Reviewer Final Decision
                </div>
                <p className="mt-1 text-sm text-slate-100">{lastWarRoom.chief_reviewer.summary}</p>
              </div>
              <div className="space-y-2">
                {lastWarRoom.agent_messages.slice(0, 4).map((m, i) => (
                  <div
                    key={i}
                    className="flex items-center justify-between rounded-lg border border-slate-800 bg-slate-950/60 px-3 py-2 text-xs"
                  >
                    <span className="font-semibold text-slate-200">{m.agent_name}</span>
                    <span className="font-mono-tech text-cyan-300">{Math.round(m.confidence * 100)}% conf</span>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="flex h-52 flex-col items-center justify-center rounded-xl border border-dashed border-slate-700 p-4 text-center">
              <Cpu className="h-8 w-8 text-slate-500" />
              <p className="mt-2 text-sm text-slate-300">No enemy base analyzed in this session yet.</p>
              <button
                onClick={onRunDemoWarRoom}
                className="mt-3 rounded-lg bg-amber-500 px-3.5 py-2 text-xs font-semibold text-slate-950 hover:bg-amber-400"
              >
                Launch 8-Agent Demo Analysis
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
