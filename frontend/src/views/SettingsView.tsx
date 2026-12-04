import React, { useState } from "react";
import { RotateCcw, Settings, ShieldCheck, Smartphone } from "lucide-react";
import { api } from "../api/client";

interface Props {
  captureFps: number;
  onChangeCaptureFps: (fps: number) => void;
  health: any;
  onResetDemo: () => Promise<void>;
}

export const SettingsView: React.FC<Props> = ({
  captureFps,
  onChangeCaptureFps,
  health,
  onResetDemo,
}) => {
  const [resetMsg, setResetMsg] = useState<string | null>(null);

  const handleReset = async () => {
    await api.resetDemo();
    await onResetDemo();
    setResetMsg("SQLite demo village, builders, and CWL schedule restored.");
  };

  return (
    <div className="space-y-6">
      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <h1 className="flex items-center gap-2 text-2xl font-bold text-white">
          <Settings className="h-6 w-6 text-amber-400" />
          War Room Settings & Screen-Sharing Guide
        </h1>
        <p className="text-xs text-slate-400">
          Configure frame sampling rate, inspect AI/CV engine status, and review supported mobile mirroring setups.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        {/* Capture & Engine Config */}
        <div className="space-y-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-5 text-xs">
          <h2 className="text-base font-bold text-white">Computer Vision & Capture Pipeline</h2>
          <div>
            <div className="flex justify-between">
              <span className="text-slate-300">AI Frame Processing Rate (Decoupled from Video Preview)</span>
              <span className="font-mono-tech font-bold text-cyan-300">{captureFps} FPS</span>
            </div>
            <input
              type="range"
              min={1}
              max={10}
              value={captureFps}
              onChange={(e) => onChangeCaptureFps(Number(e.target.value))}
              className="mt-2 w-full accent-amber-500"
            />
            <p className="mt-1 text-[11px] text-slate-400">
              Recommended: 2–5 FPS. Live mirrored video continues rendering at 30–60 FPS smoothly while CV samples at{" "}
              {captureFps} FPS.
            </p>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-2">
            <div className="flex items-center gap-2 font-bold text-emerald-300">
              <ShieldCheck className="h-4 w-4" /> Backend Runtime Status
            </div>
            <div className="grid grid-cols-2 gap-2 text-[11px]">
              <div className="text-slate-400">AI Orchestration Mode:</div>
              <div className="font-mono-tech text-slate-200">{health?.llm_mode ?? "rule_based_fallback"}</div>
              <div className="text-slate-400">Vision Engine:</div>
              <div className="font-mono-tech text-slate-200">{health?.vision_backend ?? "opencv_structural_cv"}</div>
              <div className="text-slate-400">scrcpy / ADB Dependency:</div>
              <div className="font-mono-tech text-emerald-400">DISABLED (False)</div>
              <div className="text-slate-400">Automation Policy:</div>
              <div className="font-mono-tech text-amber-300">Recommendation-Only</div>
            </div>
            <p className="text-[11px] text-slate-400">
              API credentials (e.g. <code>OPENAI_API_KEY</code>) are read exclusively on the backend from{" "}
              <code>.env</code> and never exposed to the browser.
            </p>
          </div>

          <button
            onClick={handleReset}
            className="flex items-center gap-2 rounded-xl border border-amber-500/40 bg-amber-500/15 px-4 py-2 font-semibold text-amber-200 hover:bg-amber-500/25"
          >
            <RotateCcw className="h-4 w-4" />
            Reset Hackathon Demo Dataset
          </button>
          {resetMsg && <div className="text-emerald-400">{resetMsg}</div>}
        </div>

        {/* Mobile to Laptop Guide without scrcpy */}
        <div className="space-y-3 rounded-2xl border border-slate-800 bg-slate-900/80 p-5 text-xs">
          <h2 className="flex items-center gap-2 text-base font-bold text-white">
            <Smartphone className="h-4 w-4 text-cyan-400" />
            Mobile → Laptop Screen Sharing (Without scrcpy)
          </h2>
          <div className="space-y-2.5 text-slate-300">
            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
              <div className="font-bold text-emerald-300">Method A: Windows Phone Link / Android Cast (Primary)</div>
              <p className="mt-1">
                1. Mirror your Android screen to Windows using Phone Link, Samsung Flow, or Wireless Display.
                <br />
                2. Open Clash of Clans on your phone.
                <br />
                3. Go to <strong>Live Battle</strong> → click <strong>Connect Live Screen (getDisplayMedia)</strong> and
                select the mirrored window.
              </p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
              <div className="font-bold text-sky-300">Method B: Laptop Window / Tab / Display</div>
              <p className="mt-1">
                Share an individual game window, browser tab, or full monitor directly via{" "}
                <code>navigator.mediaDevices.getDisplayMedia()</code>.
              </p>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-3">
              <div className="font-bold text-purple-300">Method C: OBS Virtual Camera (Backup)</div>
              <p className="mt-1">
                Capture your mobile mirror or capture card in OBS, start <strong>Virtual Camera</strong>, then click{" "}
                <strong>OBS Virtual Cam</strong> in Live Battle.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
