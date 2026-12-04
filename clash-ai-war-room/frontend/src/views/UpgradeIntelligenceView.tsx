import React, { useState } from "react";
import { AlertTriangle, CalendarClock, FlaskConical, Hammer, Plus, Save, ShieldAlert, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { BuilderTask, VillageProfile, WarSchedule } from "../types";

interface Props {
  profile: VillageProfile | null;
  builders: BuilderTask[];
  wars: WarSchedule[];
  upgradePlan: any;
  allowHeroOverride: boolean;
  onToggleHeroOverride: (val: boolean) => void;
  onRefresh: () => Promise<void>;
}

export const UpgradeIntelligenceView: React.FC<Props> = ({
  profile,
  builders,
  wars,
  upgradePlan,
  allowHeroOverride,
  onToggleHeroOverride,
  onRefresh,
}) => {
  const [th, setTh] = useState(profile?.town_hall ?? 14);
  const [gold, setGold] = useState(profile?.gold ?? 14200000);
  const [elixir, setElixir] = useState(profile?.elixir ?? 12600000);
  const [darkElixir, setDarkElixir] = useState(profile?.dark_elixir ?? 268000);
  const [labStatus, setLabStatus] = useState(profile?.lab_current_research?.status ?? "idle");
  const [labTarget, setLabTarget] = useState(profile?.lab_current_research?.troop_or_spell ?? "");
  const [saving, setSaving] = useState(false);

  // Add war form
  const [warName, setWarName] = useState("Clan War League — Round 3");
  const [warType, setWarType] = useState("CWL");
  const [warHours, setWarHours] = useState(20);

  const saveVillageEdits = async () => {
    setSaving(true);
    try {
      await api.updateVillage({
        town_hall: th,
        gold,
        elixir,
        dark_elixir: darkElixir,
        lab_current_research: {
          status: labStatus,
          troop_or_spell: labStatus === "idle" ? null : labTarget || "Miner",
          hours_remaining: labStatus === "idle" ? 0 : 96,
        },
        confirmed_by_user: true,
      });
      await onRefresh();
    } finally {
      setSaving(false);
    }
  };

  const toggleHeroUpgrading = async (heroName: string) => {
    if (!profile) return;
    const current = profile.heroes[heroName];
    const updatedHeroes = {
      ...profile.heroes,
      [heroName]: {
        ...current,
        upgrading: !current.upgrading,
        hours_remaining: !current.upgrading ? 120 : 0,
      },
    };
    await api.updateVillage({ heroes: updatedHeroes, confirmed_by_user: true });
    await onRefresh();
  };

  const addWarSchedule = async () => {
    if (!warName.trim()) return;
    await api.createWar({
      war_name: warName,
      war_type: warType,
      hours_until_start: warHours,
      duration_hours: 24,
      required_heroes: ["Archer Queen", "Grand Warden", "Royal Champion", "Barbarian King"],
      status: "upcoming",
    });
    await onRefresh();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div>
          <h1 className="text-2xl font-bold text-white">Upgrade & Economy Intelligence (Agent 6)</h1>
          <p className="text-xs text-slate-400">
            Builder scheduling, Lab downtime detection, storage caps, magic items, and Clan War hero conflict protection.
          </p>
        </div>
        <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-amber-500/35 bg-amber-500/10 px-3.5 py-2 text-xs font-semibold text-amber-200">
          <input
            type="checkbox"
            checked={allowHeroOverride}
            onChange={(e) => onToggleHeroOverride(e.target.checked)}
            className="accent-amber-500"
          />
          Override War Hero Protection (Confirm Hero Downtime)
        </label>
      </div>

      {/* Alerts & CWL Protection Banner */}
      {upgradePlan?.alerts?.length > 0 && (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          {upgradePlan.alerts.map((a: any, i: number) => (
            <div
              key={i}
              className={`flex items-start gap-2.5 rounded-xl border p-3.5 text-xs ${
                a.severity === "critical" || a.severity === "high"
                  ? "border-rose-500/40 bg-rose-500/10 text-rose-200"
                  : "border-amber-500/40 bg-amber-500/10 text-amber-200"
              }`}
            >
              {a.type === "war_hero_conflict" ? (
                <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" />
              ) : (
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
              )}
              <span>{a.message}</span>
            </div>
          ))}
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Left: Editable Village & Heroes & War Schedule */}
        <div className="space-y-5 xl:col-span-5">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
            <h2 className="text-base font-bold text-white">Village State (User-Confirmed SQLite)</h2>
            <div className="mt-3 grid grid-cols-2 gap-3 text-xs">
              <div>
                <label className="text-slate-400">Town Hall</label>
                <input
                  type="number"
                  min={8}
                  max={17}
                  value={th}
                  onChange={(e) => setTh(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="text-slate-400">Lab Status</label>
                <select
                  value={labStatus}
                  onChange={(e) => setLabStatus(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-white"
                >
                  <option value="idle">IDLE</option>
                  <option value="active">Researching</option>
                </select>
              </div>
              {labStatus === "active" && (
                <div className="col-span-2">
                  <label className="text-slate-400">Active Lab Upgrade</label>
                  <input
                    value={labTarget}
                    onChange={(e) => setLabTarget(e.target.value)}
                    placeholder="e.g. Miner Lv 9"
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-white"
                  />
                </div>
              )}
              <div>
                <label className="text-slate-400">Gold</label>
                <input
                  type="number"
                  value={gold}
                  onChange={(e) => setGold(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="text-slate-400">Elixir</label>
                <input
                  type="number"
                  value={elixir}
                  onChange={(e) => setElixir(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="text-slate-400">Dark Elixir</label>
                <input
                  type="number"
                  value={darkElixir}
                  onChange={(e) => setDarkElixir(Number(e.target.value))}
                  className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-white"
                />
              </div>
              <div className="flex items-end">
                <button
                  disabled={saving}
                  onClick={saveVillageEdits}
                  className="flex w-full items-center justify-center gap-1.5 rounded-lg bg-emerald-500 px-3 py-2 font-semibold text-slate-950 hover:bg-emerald-400"
                >
                  <Save className="h-3.5 w-3.5" />
                  {saving ? "Saving..." : "Save Village"}
                </button>
              </div>
            </div>

            {/* Hero Toggles */}
            <div className="mt-4">
              <div className="text-xs font-semibold text-slate-300">Hero Availability (Click to toggle Upgrading)</div>
              <div className="mt-2 flex flex-wrap gap-2">
                {Object.entries(profile?.heroes ?? {}).map(([name, info]) => (
                  <button
                    key={name}
                    onClick={() => toggleHeroUpgrading(name)}
                    className={`rounded-lg border px-2.5 py-1.5 text-[11px] font-semibold transition ${
                      info.upgrading
                        ? "border-rose-500/40 bg-rose-500/15 text-rose-200"
                        : "border-emerald-500/40 bg-emerald-500/15 text-emerald-200"
                    }`}
                  >
                    {name} Lv{info.level} • {info.upgrading ? "UPGRADING" : "READY"}
                  </button>
                ))}
              </div>
            </div>

            {/* Magic Items */}
            <div className="mt-4 rounded-xl border border-slate-800 bg-slate-950/60 p-3 text-xs">
              <div className="font-semibold text-purple-300">Magic Items Inventory</div>
              <div className="mt-1.5 flex flex-wrap gap-1.5">
                {Object.entries(profile?.magic_items ?? {}).map(([item, count]) => (
                  <span key={item} className="rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-200">
                    {count}× {item}
                  </span>
                ))}
              </div>
            </div>
          </div>

          {/* Upcoming War / CWL Schedule */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
            <h2 className="flex items-center gap-2 text-base font-bold text-white">
              <CalendarClock className="h-4 w-4 text-amber-400" />
              Scheduled Wars & CWL Dates
            </h2>
            <div className="mt-3 space-y-2">
              {wars.map((w) => (
                <div
                  key={w.id}
                  className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-xs"
                >
                  <div>
                    <div className="font-bold text-slate-100">
                      [{w.war_type}] {w.war_name}
                    </div>
                    <div className="text-slate-400">
                      Starts in {w.hours_until_start}h • Requires: {w.required_heroes.join(", ")}
                    </div>
                  </div>
                  <button
                    onClick={async () => {
                      await api.deleteWar(w.id);
                      await onRefresh();
                    }}
                    className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-800 hover:text-rose-400"
                    title="Delete War"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))}
            </div>
            <div className="mt-3 flex flex-wrap gap-2 text-xs">
              <input
                value={warName}
                onChange={(e) => setWarName(e.target.value)}
                className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-white"
              />
              <select
                value={warType}
                onChange={(e) => setWarType(e.target.value)}
                className="rounded-lg border border-slate-700 bg-slate-950 px-2 py-1.5 text-white"
              >
                <option value="CWL">CWL</option>
                <option value="Classic War">Classic</option>
              </select>
              <input
                type="number"
                value={warHours}
                onChange={(e) => setWarHours(Number(e.target.value))}
                className="w-16 rounded-lg border border-slate-700 bg-slate-950 px-2 py-1.5 text-white"
                title="Hours until war start"
              />
              <button
                onClick={addWarSchedule}
                className="flex items-center gap-1 rounded-lg bg-amber-500 px-3 py-1.5 font-semibold text-slate-950"
              >
                <Plus className="h-3.5 w-3.5" /> Add
              </button>
            </div>
          </div>
        </div>

        {/* Right: Prioritized Upgrade Schedule + Timeline */}
        <div className="space-y-5 xl:col-span-7">
          {/* Timeline View */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
            <h2 className="flex items-center gap-2 text-base font-bold text-white">
              <Hammer className="h-4 w-4 text-cyan-400" />
              Builder & Clan War Timeline (Next 72 Hours)
            </h2>
            <div className="mt-3 space-y-2.5">
              {(upgradePlan?.timeline ?? []).map((item: any, idx: number) => {
                const startPct = Math.min(95, (item.start_hour / 72) * 100);
                const widthPct = Math.max(6, Math.min(100 - startPct, ((item.end_hour - item.start_hour) / 72) * 100));
                return (
                  <div key={idx} className="text-xs">
                    <div className="flex justify-between text-slate-300">
                      <span>{item.label}</span>
                      <span className="font-mono-tech text-[11px] text-slate-400">
                        {item.start_hour}h → {item.end_hour}h
                      </span>
                    </div>
                    <div className="mt-1 h-2.5 w-full overflow-hidden rounded-full bg-slate-950">
                      <div
                        style={{ marginLeft: `${startPct}%`, width: `${widthPct}%` }}
                        className={`h-full rounded-full ${
                          item.type === "war"
                            ? "bg-rose-500"
                            : item.status === "finishing_soon"
                            ? "bg-emerald-400"
                            : "bg-sky-500"
                        }`}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Prioritized Upgrade Recommendations */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
            <div className="flex items-center justify-between">
              <h2 className="flex items-center gap-2 text-base font-bold text-white">
                <FlaskConical className="h-4 w-4 text-purple-400" />
                Prioritized Upgrade Schedule
              </h2>
              <span className="text-xs text-slate-400">{upgradePlan?.blacksmith_guidance}</span>
            </div>

            <div className="mt-4 space-y-3">
              {(upgradePlan?.schedule ?? []).map((item: any, i: number) => (
                <div key={i} className="rounded-xl border border-slate-800 bg-slate-950/75 p-4 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="rounded bg-slate-800 px-2 py-0.5 font-mono-tech text-[11px] text-cyan-300">
                        {item.slot}
                      </span>
                      <span className="text-sm font-bold text-white">{item.target}</span>
                    </div>
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                        item.priority.includes("CRITICAL") || item.priority.includes("HIGH")
                          ? "bg-amber-500/20 text-amber-300"
                          : "bg-slate-800 text-slate-300"
                      }`}
                    >
                      {item.priority}
                    </span>
                  </div>
                  <p className="mt-1.5 text-slate-300">{item.rationale}</p>
                  <div className="mt-2 flex flex-wrap items-center justify-between gap-2 text-[11px] text-purple-300">
                    <span>Cost: {item.estimated_cost}</span>
                    <span>Magic Item / War Tip: {item.magic_item_tip}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
