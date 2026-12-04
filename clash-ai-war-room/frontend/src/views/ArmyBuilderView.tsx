import React, { useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, Minus, Plus, Save, Users } from "lucide-react";
import { api } from "../api/client";
import { ArmyPreset, VillageProfile } from "../types";

interface Props {
  profile: VillageProfile | null;
  armies: ArmyPreset[];
  onSaved: () => Promise<void>;
}

export const ArmyBuilderView: React.FC<Props> = ({ profile, armies, onSaved }) => {
  const [catalog, setCatalog] = useState<any>(null);
  const [name, setName] = useState("Custom War Army");
  const [attackType, setAttackType] = useState<"Hybrid" | "Air" | "Ground">("Hybrid");
  const [troops, setTroops] = useState<Record<string, number>>({
    Healer: 5,
    Miner: 14,
    "Hog Rider": 13,
    "Baby Dragon": 1,
    Wizard: 4,
    "Super Wall Breaker": 3,
    Balloon: 3,
    Headhunter: 2,
  });
  const [spells, setSpells] = useState<Record<string, number>>({
    "Healing Spell": 2,
    "Rage Spell": 2,
    "Freeze Spell": 2,
    "Poison Spell": 1,
  });
  const [validation, setValidation] = useState<any>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const th = profile?.town_hall ?? 14;

  useEffect(() => {
    api.catalog().then(setCatalog).catch(() => {});
  }, []);

  useEffect(() => {
    api
      .validateArmy({
        name,
        town_hall: th,
        attack_type: attackType,
        troops,
        spells,
      })
      .then(setValidation)
      .catch(() => {});
  }, [troops, spells, th, attackType, name]);

  const adjustTroop = (tName: string, delta: number) => {
    setTroops((prev) => {
      const next = Math.max(0, (prev[tName] ?? 0) + delta);
      const copy = { ...prev, [tName]: next };
      if (next === 0) delete copy[tName];
      return copy;
    });
  };

  const adjustSpell = (sName: string, delta: number) => {
    setSpells((prev) => {
      const next = Math.max(0, (prev[sName] ?? 0) + delta);
      const copy = { ...prev, [sName]: next };
      if (next === 0) delete copy[sName];
      return copy;
    });
  };

  const handleSave = async () => {
    setErrorMsg(null);
    setStatusMsg(null);
    try {
      await api.saveArmy({
        name,
        town_hall: th,
        attack_type: attackType,
        troops,
        spells,
        cc_troops: { "Hog Rider": 9 },
        cc_spells: { "Freeze Spell": 2 },
      });
      setStatusMsg("Army preset saved to SQLite & synced with War Readiness.");
      await onSaved();
    } catch (err: any) {
      setErrorMsg(err?.message || "Failed to save army preset.");
    }
  };

  const loadPreset = (a: ArmyPreset) => {
    setName(a.name);
    setAttackType((a.attack_type as any) || "Hybrid");
    setTroops({ ...a.troops });
    setSpells({ ...a.spells });
  };

  const unlockedTroops = Object.entries(catalog?.troops ?? {}).filter(([tName, info]: [string, any]) => {
    if (th < info.min_th) return false;
    if (profile?.troops && tName in profile.troops) return profile.troops[tName] > 0;
    return true;
  });

  const unlockedSpells = Object.entries(catalog?.spells ?? {}).filter(([sName, info]: [string, any]) => {
    if (th < info.min_th) return false;
    if (profile?.spells && sName in profile.spells) return profile.spells[sName] > 0;
    return true;
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div>
          <h1 className="text-2xl font-bold text-white">Army Builder & Capacity Validator</h1>
          <p className="text-xs text-slate-400">
            Strictly enforces TH{th} troop/spell unlocks and housing capacities. Never assumes locked units.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
            placeholder="Army Name"
          />
          <select
            value={attackType}
            onChange={(e) => setAttackType(e.target.value as any)}
            className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
          >
            <option value="Hybrid">Hybrid</option>
            <option value="Air">Air</option>
            <option value="Ground">Ground</option>
          </select>
          <button
            onClick={handleSave}
            className="flex items-center gap-2 rounded-xl bg-emerald-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-emerald-400"
          >
            <Save className="h-4 w-4" />
            Save Preset
          </button>
        </div>
      </div>

      {/* Capacity Telemetry */}
      {validation && (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
            <div className="text-xs text-slate-400">ARMY HOUSING CAPACITY</div>
            <div className="mt-1 font-mono-tech text-2xl font-bold text-white">
              {validation.housing_used} / {validation.housing_cap}
            </div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
            <div className="text-xs text-slate-400">SPELL CAPACITY</div>
            <div className="mt-1 font-mono-tech text-2xl font-bold text-yellow-300">
              {validation.spell_used} / {validation.spell_cap}
            </div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4">
            <div className="text-xs text-slate-400">VALIDATION STATUS</div>
            <div className="mt-1 flex items-center gap-2 text-sm font-bold">
              {validation.valid ? (
                <span className="flex items-center gap-1.5 text-emerald-400">
                  <CheckCircle2 className="h-4 w-4" /> Legal TH{th} Composition
                </span>
              ) : (
                <span className="flex items-center gap-1.5 text-rose-400">
                  <AlertCircle className="h-4 w-4" /> {validation.issues[0]}
                </span>
              )}
            </div>
          </div>
        </div>
      )}

      {statusMsg && <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3 text-xs text-emerald-200">{statusMsg}</div>}
      {errorMsg && <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">{errorMsg}</div>}

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Troop Selector */}
        <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 xl:col-span-6">
          <h2 className="mb-3 flex items-center gap-2 text-base font-bold text-white">
            <Users className="h-4 w-4 text-amber-400" />
            Unlocked Troops (TH{th})
          </h2>
          <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
            {unlockedTroops.map(([tName, info]: [string, any]) => {
              const qty = troops[tName] ?? 0;
              return (
                <div
                  key={tName}
                  className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2 text-xs"
                >
                  <div>
                    <div className="font-semibold text-slate-100">{tName}</div>
                    <div className="text-[10px] text-slate-400">
                      {info.housing} space • Lv {profile?.troops?.[tName] ?? "Unlocked"}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => adjustTroop(tName, -1)}
                      className="rounded bg-slate-800 p-1 text-slate-300 hover:bg-slate-700"
                    >
                      <Minus className="h-3 w-3" />
                    </button>
                    <span className="w-6 text-center font-mono-tech font-bold text-white">{qty}</span>
                    <button
                      onClick={() => adjustTroop(tName, 1)}
                      className="rounded bg-slate-800 p-1 text-slate-300 hover:bg-slate-700"
                    >
                      <Plus className="h-3 w-3" />
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Spells + Saved Presets */}
        <div className="space-y-5 xl:col-span-6">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
            <h2 className="mb-3 text-base font-bold text-white">Unlocked Spells</h2>
            <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
              {unlockedSpells.map(([sName, info]: [string, any]) => {
                const qty = spells[sName] ?? 0;
                return (
                  <div
                    key={sName}
                    className="flex items-center justify-between rounded-xl border border-slate-800 bg-slate-950/70 px-3 py-2 text-xs"
                  >
                    <div>
                      <div className="font-semibold text-slate-100">{sName}</div>
                      <div className="text-[10px] text-slate-400">{info.space} spell space</div>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => adjustSpell(sName, -1)}
                        className="rounded bg-slate-800 p-1 text-slate-300 hover:bg-slate-700"
                      >
                        <Minus className="h-3 w-3" />
                      </button>
                      <span className="w-6 text-center font-mono-tech font-bold text-yellow-300">{qty}</span>
                      <button
                        onClick={() => adjustSpell(sName, 1)}
                        className="rounded bg-slate-800 p-1 text-slate-300 hover:bg-slate-700"
                      >
                        <Plus className="h-3 w-3" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
            <h2 className="mb-3 text-base font-bold text-white">Saved Army Presets</h2>
            <div className="space-y-2">
              {armies.map((a) => (
                <div
                  key={a.id}
                  onClick={() => loadPreset(a)}
                  className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-xs transition hover:border-amber-500/40"
                >
                  <div>
                    <div className="font-bold text-white">{a.name}</div>
                    <div className="text-slate-400">
                      {a.attack_type} • {a.total_housing} housing • {a.total_spell_space} spells
                    </div>
                  </div>
                  <span className="font-mono-tech font-bold text-emerald-400">{a.readiness_score}% Ready</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
