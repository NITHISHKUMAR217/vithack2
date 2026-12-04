import React, { useState } from "react";
import { motion } from "framer-motion";
import { CheckCircle2, Cpu, Play, ShieldAlert, Upload, XCircle } from "lucide-react";
import { api, getWarRoomWsUrl } from "../api/client";
import { WarRoomAnalysisResponse } from "../types";

interface Props {
  result: WarRoomAnalysisResponse | null;
  onResult: (res: WarRoomAnalysisResponse) => void;
}

interface WsStep {
  step: number;
  agent: string;
  status: string;
  detail: string;
}

export const WarRoomView: React.FC<Props> = ({ result, onResult }) => {
  const [enemyTh, setEnemyTh] = useState(14);
  const [running, setRunning] = useState(false);
  const [liveSteps, setLiveSteps] = useState<WsStep[]>([]);
  const [error, setError] = useState<string | null>(null);

  const runLiveDebateWs = (isDemo: boolean) => {
    setRunning(true);
    setLiveSteps([]);
    setError(null);

    try {
      const ws = new WebSocket(getWarRoomWsUrl());
      ws.onopen = () => {
        ws.send(
          JSON.stringify({
            action: "run_war_room",
            is_demo: isDemo,
            enemy_th: enemyTh,
            source_label: isDemo ? "War Room Demo Base" : "War Room Manual Run",
          })
        );
      };
      ws.onmessage = (evt) => {
        const msg = JSON.parse(evt.data);
        if (msg.type === "agent_step") {
          setLiveSteps((prev) => {
            const others = prev.filter((s) => !(s.step === msg.step && s.agent === msg.agent));
            return [...others, msg].sort((a, b) => a.step - b.step);
          });
        } else if (msg.type === "war_room_result") {
          onResult(msg.data);
          setRunning(false);
          ws.close();
        } else if (msg.type === "error") {
          setError(msg.detail || "WebSocket error");
          setRunning(false);
          ws.close();
        }
      };
      ws.onerror = async () => {
        ws.close();
        // REST fallback if WS proxy is unavailable
        try {
          const res = await api.analyzeFrame({ is_demo: isDemo, enemy_th: enemyTh, mode: isDemo ? "demo" : "screenshot" });
          onResult(res);
        } catch (e: any) {
          setError(e?.message || "War Room execution failed");
        } finally {
          setRunning(false);
        }
      };
    } catch (e: any) {
      setError(e?.message || "Failed to start War Room debate");
      setRunning(false);
    }
  };

  const handleUploadBase = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setRunning(true);
    setError(null);
    const fd = new FormData();
    fd.append("file", file);
    fd.append("enemy_th", String(enemyTh));
    try {
      const res = await api.analyzeUpload(fd);
      onResult(res);
    } catch (err: any) {
      setError(err?.message || "Base upload failed");
    } finally {
      setRunning(false);
    }
  };

  const badgeStyle = (status: string) => {
    if (status === "rejected") return "border-rose-500/40 bg-rose-500/15 text-rose-300";
    if (status === "warning" || status === "needs_confirmation")
      return "border-amber-500/40 bg-amber-500/15 text-amber-300";
    if (status === "simulated") return "border-cyan-500/40 bg-cyan-500/15 text-cyan-300";
    return "border-emerald-500/40 bg-emerald-500/15 text-emerald-300";
  };

  return (
    <div className="space-y-6">
      {/* Header Controls */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div>
          <h1 className="text-2xl font-bold text-white">AI War Room — Multi-Agent Debate & Verification</h1>
          <p className="text-xs text-slate-400">
            Scout → Battle Tactician → Critic Audit → Strategy Revision → Upgrade & War Prep → Chief Reviewer
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <select
            value={enemyTh}
            onChange={(e) => setEnemyTh(Number(e.target.value))}
            className="rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
          >
            {[10, 11, 12, 13, 14, 15, 16, 17].map((th) => (
              <option key={th} value={th}>
                Enemy TH{th}
              </option>
            ))}
          </select>

          <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-700 bg-slate-800 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700">
            <Upload className="h-4 w-4 text-amber-400" />
            Upload Enemy Base
            <input type="file" accept="image/*" className="hidden" onChange={handleUploadBase} />
          </label>

          <button
            disabled={running}
            onClick={() => runLiveDebateWs(true)}
            className="flex items-center gap-2 rounded-xl bg-amber-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-amber-400 disabled:opacity-50"
          >
            <Play className="h-4 w-4" />
            {running ? "Agents Debating..." : "Run Multi-Agent Demo"}
          </button>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3 text-xs text-rose-200">{error}</div>
      )}

      {/* Live WebSocket Debate Stepper */}
      {liveSteps.length > 0 && (
        <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/80 p-4">
          <div className="mb-2 text-xs font-bold uppercase tracking-wider text-cyan-300">
            Live WebSocket Orchestrator Feed
          </div>
          <div className="grid grid-cols-1 gap-2 md:grid-cols-2 lg:grid-cols-4">
            {liveSteps.map((s) => (
              <div key={`${s.step}-${s.agent}`} className="rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-slate-100">{s.agent}</span>
                  <span className="font-mono-tech text-[10px] text-cyan-400 uppercase">{s.status}</span>
                </div>
                <p className="mt-1 line-clamp-2 text-slate-400">{s.detail}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Agent Cards & Chief Reviewer Decision */}
      {result ? (
        <div className="space-y-5">
          {/* Chief Reviewer Verdict Banner */}
          <div className="rounded-2xl border border-emerald-500/35 bg-gradient-to-r from-emerald-950/50 via-slate-900 to-slate-900 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2 text-sm font-bold text-emerald-300">
                <CheckCircle2 className="h-5 w-5" />
                Chief Reviewer Final Decision
              </div>
              {result.is_simulated && (
                <span className="rounded-full border border-cyan-500/40 bg-cyan-500/15 px-3 py-0.5 text-[11px] font-bold text-cyan-300">
                  SIMULATED DEMO DATA
                </span>
              )}
            </div>
            <p className="mt-2 text-sm text-slate-100">{result.chief_reviewer.summary}</p>
          </div>

          {/* Agent Timeline Grid */}
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {result.agent_messages.map((agent, idx) => (
              <motion.div
                key={`${agent.agent_name}-${idx}`}
                initial={{ opacity: 0, y: 8 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: idx * 0.04 }}
                className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4"
              >
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Cpu className="h-4 w-4 text-amber-400" />
                    <h3 className="text-base font-bold text-white">{agent.agent_name}</h3>
                  </div>
                  <div className="flex items-center gap-2">
                    <span className="font-mono-tech text-xs text-slate-400">
                      {Math.round(agent.confidence * 100)}% conf
                    </span>
                    <span className={`rounded-full border px-2.5 py-0.5 text-[10px] font-bold uppercase ${badgeStyle(agent.status)}`}>
                      {agent.verification_status}
                    </span>
                  </div>
                </div>

                <p className="mt-2 text-xs leading-relaxed text-slate-200">{agent.summary}</p>

                {agent.evidence.length > 0 && (
                  <div className="mt-3 rounded-xl border border-slate-800/90 bg-slate-950/60 p-2.5">
                    <div className="text-[10px] font-bold uppercase tracking-wider text-slate-400">Evidence</div>
                    <ul className="mt-1 space-y-1 text-[11px] text-slate-300">
                      {agent.evidence.map((ev, i) => (
                        <li key={i}>• {ev}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {agent.recommendations.length > 0 && (
                  <div className="mt-2.5 space-y-1 text-[11px] text-cyan-200">
                    {agent.recommendations.map((rec, i) => (
                      <div key={i} className="flex items-start gap-1.5">
                        <span className="text-amber-400">→</span>
                        <span>{rec}</span>
                      </div>
                    ))}
                  </div>
                )}
              </motion.div>
            ))}
          </div>

          {/* Critic Reviews Table */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
            <h3 className="mb-3 text-lg font-bold text-white">Critic Agent Adversarial Audit</h3>
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
              {result.critic_reviews.map((rev) => (
                <div key={rev.strategy_id} className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-white">{rev.strategy_name}</span>
                    <span
                      className={`flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-bold ${
                        rev.verdict === "REJECTED"
                          ? "bg-rose-500/20 text-rose-300"
                          : rev.verdict === "APPROVED_WITH_WARNINGS"
                          ? "bg-amber-500/20 text-amber-300"
                          : "bg-emerald-500/20 text-emerald-300"
                      }`}
                    >
                      {rev.verdict === "REJECTED" ? <XCircle className="h-3 w-3" /> : <ShieldAlert className="h-3 w-3" />}
                      {rev.verdict}
                    </span>
                  </div>
                  <div className="mt-1 font-mono-tech text-[11px] text-slate-400">
                    Risk Score: {rev.risk_score}/100
                  </div>
                  <ul className="mt-2.5 space-y-1 text-slate-300">
                    {[...rev.trap_zone_risks, ...rev.pathing_risks, ...rev.unsupported_assumptions]
                      .slice(0, 3)
                      .map((r, i) => (
                        <li key={i}>• {r}</li>
                      ))}
                  </ul>
                </div>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <div className="rounded-2xl border border-dashed border-slate-800 bg-slate-900/40 p-12 text-center text-sm text-slate-400">
          Click <span className="font-semibold text-amber-300">Run Multi-Agent Demo</span> or upload an enemy war base
          screenshot to watch the 8 agents scout, debate, critique, and decide.
        </div>
      )}
    </div>
  );
};
