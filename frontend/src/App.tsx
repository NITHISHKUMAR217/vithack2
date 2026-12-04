import React, { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  BarChart3,
  ClipboardCheck,
  Cpu,
  Film,
  Hammer,
  LayoutDashboard,
  Menu,
  MonitorPlay,
  Settings,
  Shield,
  Swords,
  Users,
  X,
} from "lucide-react";
import { api } from "./api/client";
import {
  ArmyPreset,
  BuilderTask,
  NavTab,
  VillageProfile,
  WarRoomAnalysisResponse,
  WarSchedule,
} from "./types";
import { AnalyticsView } from "./views/AnalyticsView";
import { ArmyBuilderView } from "./views/ArmyBuilderView";
import { AttackStrategyView } from "./views/AttackStrategyView";
import { BattleReplayView } from "./views/BattleReplayView";
import { CommandCenterView } from "./views/CommandCenterView";
import { DefenseArchitectView } from "./views/DefenseArchitectView";
import { LiveBattleView } from "./views/LiveBattleView";
import { SettingsView } from "./views/SettingsView";
import { UpgradeIntelligenceView } from "./views/UpgradeIntelligenceView";
import { WarPrepView } from "./views/WarPrepView";
import { WarRoomView } from "./views/WarRoomView";

const NAV_ITEMS: Array<{ id: NavTab; label: string; icon: React.FC<{ className?: string }> }> = [
  { id: "command-center", label: "Command Center", icon: LayoutDashboard },
  { id: "live-battle", label: "Live Battle", icon: MonitorPlay },
  { id: "ai-war-room", label: "AI War Room", icon: Cpu },
  { id: "attack-strategy", label: "Attack Strategy", icon: Swords },
  { id: "defense-architect", label: "Defense Architect", icon: Shield },
  { id: "upgrade-intelligence", label: "Upgrade Intelligence", icon: Hammer },
  { id: "army-builder", label: "Army Builder", icon: Users },
  { id: "war-preparation", label: "War Preparation", icon: ClipboardCheck },
  { id: "battle-replay", label: "Battle Replay", icon: Film },
  { id: "analytics", label: "Analytics", icon: BarChart3 },
  { id: "settings", label: "Settings", icon: Settings },
];

export function App() {
  const [activeTab, setActiveTab] = useState<NavTab>("command-center");
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  const [health, setHealth] = useState<any>(null);
  const [profile, setProfile] = useState<VillageProfile | null>(null);
  const [builders, setBuilders] = useState<BuilderTask[]>([]);
  const [wars, setWars] = useState<WarSchedule[]>([]);
  const [armies, setArmies] = useState<ArmyPreset[]>([]);
  const [battles, setBattles] = useState<any[]>([]);
  const [upgradePlan, setUpgradePlan] = useState<any>(null);
  const [warReadiness, setWarReadiness] = useState<any>(null);

  const [allowHeroOverride, setAllowHeroOverride] = useState(false);
  const [warRoomResult, setWarRoomResult] = useState<WarRoomAnalysisResponse | null>(null);
  const [screenConnected, setScreenConnected] = useState(false);
  const [captureFps, setCaptureFps] = useState(3);

  const refreshAll = useCallback(async () => {
    try {
      const [h, v, up, wp, ar, bt] = await Promise.all([
        api.health(),
        api.getVillage(),
        api.getUpgradePlan(allowHeroOverride),
        api.getWarReadiness(),
        api.listArmies(),
        api.listBattles(),
      ]);
      setHealth(h);
      setProfile(v.profile);
      setBuilders(v.builders);
      setWars(v.wars);
      setUpgradePlan(up);
      setWarReadiness(wp);
      setArmies(ar);
      setBattles(bt);
    } catch {
      // backend might still be booting
    }
  }, [allowHeroOverride]);

  useEffect(() => {
    refreshAll();
  }, [refreshAll]);

  const handleRunDemoWarRoom = async () => {
    const res = await api.analyzeFrame({
      is_demo: true,
      enemy_th: profile?.town_hall ?? 14,
      mode: "demo",
      source_label: "Hackathon Demo War Base",
    });
    setWarRoomResult(res);
    setActiveTab("ai-war-room");
  };

  return (
    <div className="flex min-h-screen bg-[#070b12] text-slate-100">
      {/* Left Tactical Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-800/90 bg-[#090f19] transition-transform lg:static lg:translate-x-0 ${
          mobileNavOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex items-center justify-between border-b border-slate-800/80 px-5 py-4">
          <div>
            <div className="text-[10px] font-bold uppercase tracking-[0.2em] text-amber-400">
              CLASH OF CLANS
            </div>
            <div className="font-tactical text-xl font-bold text-white">AI WAR ROOM</div>
          </div>
          <button onClick={() => setMobileNavOpen(false)} className="text-slate-400 lg:hidden">
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => {
                  setActiveTab(item.id);
                  setMobileNavOpen(false);
                }}
                className={`flex w-full items-center gap-3 rounded-xl px-3.5 py-2.5 text-left text-xs font-semibold transition ${
                  active
                    ? "border border-amber-500/35 bg-amber-500/15 text-amber-300 shadow-sm"
                    : "text-slate-400 hover:bg-slate-800/60 hover:text-slate-100"
                }`}
              >
                <Icon className={`h-4 w-4 shrink-0 ${active ? "text-amber-400" : "text-slate-500"}`} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="border-t border-slate-800/80 p-4 text-[11px] text-slate-400">
          <div className="flex items-center justify-between">
            <span>Engine</span>
            <span className="font-mono-tech text-emerald-400">
              {health ? "ONLINE" : "CONNECTING"}
            </span>
          </div>
          <div className="mt-1 flex items-center justify-between">
            <span>Policy</span>
            <span className="text-amber-300">No Input Injection</span>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Status Header */}
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-800/80 bg-[#070b12]/90 px-4 py-3 backdrop-blur lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileNavOpen(true)}
              className="rounded-lg border border-slate-800 p-1.5 text-slate-300 lg:hidden"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="text-xs font-semibold text-slate-300">
              {NAV_ITEMS.find((i) => i.id === activeTab)?.label}
            </div>
          </div>

          <div className="flex items-center gap-3 text-xs">
            <span
              className={`hidden items-center gap-1.5 rounded-full border px-3 py-1 sm:inline-flex ${
                screenConnected
                  ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-300"
                  : "border-slate-700 bg-slate-900 text-slate-400"
              }`}
            >
              <span className={`h-2 w-2 rounded-full ${screenConnected ? "animate-pulse bg-emerald-400" : "bg-slate-500"}`} />
              {screenConnected ? "Screen Active" : "Screen Standby"}
            </span>
            <span className="rounded-full border border-amber-500/30 bg-amber-500/10 px-3 py-1 font-mono-tech text-amber-300">
              TH{profile?.town_hall ?? 14} • Ready {warReadiness?.war_readiness_score ?? "--"}/100
            </span>
          </div>
        </header>

        {/* Active Page View */}
        <main className="tactical-grid flex-1 p-4 lg:p-7">
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 6 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              transition={{ duration: 0.16 }}
              className="mx-auto max-w-7xl"
            >
              {activeTab === "command-center" && (
                <CommandCenterView
                  profile={profile}
                  builders={builders}
                  wars={wars}
                  warReadiness={warReadiness}
                  upgradePlan={upgradePlan}
                  lastWarRoom={warRoomResult}
                  screenConnected={screenConnected}
                  onNavigate={setActiveTab}
                  onRunDemoWarRoom={handleRunDemoWarRoom}
                />
              )}
              {activeTab === "live-battle" && (
                <LiveBattleView
                  captureFps={captureFps}
                  warRoomResult={warRoomResult}
                  onWarRoomResult={setWarRoomResult}
                  onScreenStatusChange={setScreenConnected}
                />
              )}
              {activeTab === "ai-war-room" && (
                <WarRoomView result={warRoomResult} onResult={setWarRoomResult} />
              )}
              {activeTab === "attack-strategy" && (
                <AttackStrategyView
                  profile={profile}
                  result={warRoomResult}
                  onResult={setWarRoomResult}
                />
              )}
              {activeTab === "defense-architect" && <DefenseArchitectView profile={profile} />}
              {activeTab === "upgrade-intelligence" && (
                <UpgradeIntelligenceView
                  profile={profile}
                  builders={builders}
                  wars={wars}
                  upgradePlan={upgradePlan}
                  allowHeroOverride={allowHeroOverride}
                  onToggleHeroOverride={setAllowHeroOverride}
                  onRefresh={refreshAll}
                />
              )}
              {activeTab === "army-builder" && (
                <ArmyBuilderView profile={profile} armies={armies} onSaved={refreshAll} />
              )}
              {activeTab === "war-preparation" && (
                <WarPrepView warReadiness={warReadiness} onRefresh={refreshAll} />
              )}
              {activeTab === "battle-replay" && (
                <BattleReplayView battles={battles} onRefresh={refreshAll} />
              )}
              {activeTab === "analytics" && <AnalyticsView />}
              {activeTab === "settings" && (
                <SettingsView
                  captureFps={captureFps}
                  onChangeCaptureFps={setCaptureFps}
                  health={health}
                  onResetDemo={refreshAll}
                />
              )}
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  );
}

export default App;
