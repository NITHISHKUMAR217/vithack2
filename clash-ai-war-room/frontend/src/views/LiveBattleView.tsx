import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  Camera,
  Eye,
  EyeOff,
  Image as ImageIcon,
  Monitor,
  Pause,
  Play,
  RefreshCw,
  SlidersHorizontal,
  Sparkles,
  Square,
  Upload,
  Video,
  AlertCircle,
} from "lucide-react";
import { api } from "../api/client";
import { TacticalOverlayCanvas } from "../components/TacticalOverlayCanvas";
import {
  LiveFrameAnalysisResponse,
  OverlayCategory,
  OverlayMarker,
  WarRoomAnalysisResponse,
} from "../types";

interface Props {
  captureFps: number;
  warRoomResult: WarRoomAnalysisResponse | null;
  onWarRoomResult: (res: WarRoomAnalysisResponse) => void;
  onScreenStatusChange: (connected: boolean) => void;
}

type SourceMode = "idle" | "screen" | "obs" | "screenshot" | "video" | "demo";

const CATEGORY_LABELS: Array<{ key: OverlayCategory; label: string; dot: string }> = [
  { key: "deployment", label: "Deployment (Green)", dot: "bg-emerald-500" },
  { key: "route", label: "Attack Routes (Blue)", dot: "bg-sky-400" },
  { key: "danger", label: "Dangers (Red)", dot: "bg-rose-500" },
  { key: "spell", label: "Spells (Yellow)", dot: "bg-yellow-400" },
  { key: "hero_ability", label: "Hero Abilities (Purple)", dot: "bg-purple-400" },
  { key: "sequence", label: "Sequence #", dot: "bg-amber-400" },
];

export const LiveBattleView: React.FC<Props> = ({
  captureFps,
  warRoomResult,
  onWarRoomResult,
  onScreenStatusChange,
}) => {
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const samplerCanvasRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const [sourceMode, setSourceMode] = useState<SourceMode>("idle");
  const [statusText, setStatusText] = useState("Standby — choose Mobile Mirror Window, OBS Virtual Cam, or Demo");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isPaused, setIsPaused] = useState(false);
  const [enemyTh, setEnemyTh] = useState(14);
  const [mediaAspectRatio, setMediaAspectRatio] = useState(16 / 9);

  const [uploadedPreviewUrl, setUploadedPreviewUrl] = useState<string | null>(null);
  const [videoFileUrl, setVideoFileUrl] = useState<string | null>(null);
  const [videoCameras, setVideoCameras] = useState<MediaDeviceInfo[]>([]);
  const [selectedCameraId, setSelectedCameraId] = useState<string>("");

  const [overlayEnabled, setOverlayEnabled] = useState(true);
  const [selectedStrategyId, setSelectedStrategyId] = useState<string>("");
  const [agentFilter, setAgentFilter] = useState<string>("ALL");
  const [markers, setMarkers] = useState<OverlayMarker[]>([]);
  const [visibleCategories, setVisibleCategories] = useState<Record<OverlayCategory, boolean>>({
    deployment: true,
    route: true,
    danger: true,
    spell: true,
    hero_ability: true,
    sequence: true,
  });

  const [liveTelemetry, setLiveTelemetry] = useState<LiveFrameAnalysisResponse | null>(null);
  const [simStep, setSimStep] = useState(0);
  const [manualPct, setManualPct] = useState<string>("");

  // Sync markers whenever War Room result or selected strategy changes
  useEffect(() => {
    if (!warRoomResult) return;
    const stratId = selectedStrategyId || warRoomResult.selected_strategy_id;
    const chosen = warRoomResult.strategies.find((s) => s.strategy_id === stratId);
    if (chosen) {
      setMarkers(chosen.overlay_markers);
      if (!selectedStrategyId) setSelectedStrategyId(stratId);
    } else {
      setMarkers(warRoomResult.overlay_markers);
    }
  }, [warRoomResult, selectedStrategyId]);

  const refreshCameras = useCallback(async () => {
    try {
      const devices = await navigator.mediaDevices.enumerateDevices();
      const cams = devices.filter((d) => d.kind === "videoinput");
      setVideoCameras(cams);
      const obsCam = cams.find((c) => c.label.toLowerCase().includes("obs"));
      if (obsCam) setSelectedCameraId(obsCam.deviceId);
      else if (cams[0]) setSelectedCameraId(cams[0].deviceId);
    } catch {
      // ignore if permissions not yet granted
    }
  }, []);

  useEffect(() => {
    refreshCameras();
    return () => {
      stopAllStreams();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const stopAllStreams = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setIsAnalyzing(false);
    setIsPaused(false);
    setSourceMode("idle");
    onScreenStatusChange(false);
    setStatusText("Capture stopped.");
  };

  const attachMediaStream = async (stream: MediaStream, label: string, mode: SourceMode) => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((t) => t.stop());
    }
    streamRef.current = stream;
    setSourceMode(mode);
    setUploadedPreviewUrl(null);
    setVideoFileUrl(null);
    setErrorMsg(null);
    onScreenStatusChange(true);
    setStatusText(`Connected: ${label}`);

    const track = stream.getVideoTracks()[0];
    if (track) {
      track.onended = () => {
        stopAllStreams();
        setStatusText("Screen share ended by browser/window.");
      };
    }

    if (videoRef.current) {
      videoRef.current.srcObject = stream;
      await videoRef.current.play().catch(() => {});
    }
  };

  const connectLiveScreen = async () => {
    try {
      setErrorMsg(null);
      if (!navigator.mediaDevices?.getDisplayMedia) {
        throw new Error("Browser Screen Capture API (getDisplayMedia) is unavailable in this context.");
      }
      const stream = await navigator.mediaDevices.getDisplayMedia({
        video: { frameRate: { ideal: 30, max: 60 } },
        audio: false,
      });
      await attachMediaStream(stream, "Browser Screen / Mirrored Mobile Window", "screen");
    } catch (err: any) {
      setErrorMsg(err?.message || "Screen capture was cancelled or denied.");
    }
  };

  const connectObsCamera = async () => {
    try {
      setErrorMsg(null);
      const constraints: MediaStreamConstraints = {
        video: selectedCameraId ? { deviceId: { exact: selectedCameraId } } : true,
        audio: false,
      };
      const stream = await navigator.mediaDevices.getUserMedia(constraints);
      await refreshCameras();
      await attachMediaStream(stream, "OBS Virtual Camera / Video Device", "obs");
    } catch (err: any) {
      setErrorMsg(err?.message || "Could not open OBS Virtual Camera / video input.");
    }
  };

  const startDemoMode = async () => {
    stopAllStreams();
    setErrorMsg(null);
    setSourceMode("demo");
    setUploadedPreviewUrl(`/assets/demo/demo_war_base_th14.png?t=${Date.now()}`);
    setMediaAspectRatio(16 / 9);
    onScreenStatusChange(true);
    setStatusText("SIMULATED DEMO MODE — Synthetic TH14 War Base Active");
    setIsAnalyzing(true);
    setIsPaused(false);
    try {
      const res = await api.analyzeFrame({
        is_demo: true,
        enemy_th: enemyTh,
        mode: "demo",
        source_label: "Simulated Demo War Base",
      });
      onWarRoomResult(res);
    } catch (err: any) {
      setErrorMsg(err?.message || "Demo analysis failed.");
    }
  };

  const handleScreenshotUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    stopAllStreams();
    setErrorMsg(null);
    const objUrl = URL.createObjectURL(file);
    setUploadedPreviewUrl(objUrl);
    setSourceMode("screenshot");
    setStatusText(`Loaded Screenshot: ${file.name}`);

    const fd = new FormData();
    fd.append("file", file);
    fd.append("enemy_th", String(enemyTh));
    try {
      const res = await api.analyzeUpload(fd);
      onWarRoomResult(res);
    } catch (err: any) {
      setErrorMsg(err?.message || "Screenshot upload analysis failed.");
    }
  };

  const handleVideoUpload = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    stopAllStreams();
    setErrorMsg(null);
    const objUrl = URL.createObjectURL(file);
    setUploadedPreviewUrl(null);
    setVideoFileUrl(objUrl);
    setSourceMode("video");
    onScreenStatusChange(true);
    setStatusText(`Loaded Recorded Gameplay: ${file.name}`);
  };

  const captureCurrentVideoFrameBase64 = (): string | null => {
    const video = videoRef.current;
    const canvas = samplerCanvasRef.current;
    if (!video || !canvas || video.videoWidth === 0 || video.videoHeight === 0) return null;
    const targetW = 960;
    const targetH = Math.round((video.videoHeight / video.videoWidth) * targetW);
    canvas.width = targetW;
    canvas.height = targetH;
    const ctx = canvas.getContext("2d");
    if (!ctx) return null;
    ctx.drawImage(video, 0, 0, targetW, targetH);
    return canvas.toDataURL("image/jpeg", 0.78);
  };

  const runFullWarRoomOnCurrentView = async () => {
    setErrorMsg(null);
    try {
      if (sourceMode === "demo") {
        const res = await api.analyzeFrame({ is_demo: true, enemy_th: enemyTh, mode: "demo" });
        onWarRoomResult(res);
        return;
      }
      const b64 = captureCurrentVideoFrameBase64();
      if (!b64) {
        setErrorMsg("Connect live screen, OBS Virtual Cam, or upload a screenshot first.");
        return;
      }
      const res = await api.analyzeFrame({
        image_base64: b64,
        enemy_th: enemyTh,
        mode: "live",
        is_demo: false,
        source_label: statusText,
      });
      onWarRoomResult(res);
    } catch (err: any) {
      setErrorMsg(err?.message || "Failed to generate War Room attack plan.");
    }
  };

  // Decoupled 2-5 FPS background frame processor (never blocks smooth video preview)
  useEffect(() => {
    if (!isAnalyzing || isPaused) return;
    const intervalMs = Math.max(200, Math.round(1000 / Math.max(1, captureFps)));

    const timer = window.setInterval(async () => {
      try {
        if (sourceMode === "demo") {
          setSimStep((prev) => {
            const next = prev + 1;
            api
              .sendLiveFrame({ is_demo: true, timestamp_ms: Date.now(), sim_step: next })
              .then(setLiveTelemetry)
              .catch(() => {});
            return next;
          });
          return;
        }
        if (sourceMode === "screen" || sourceMode === "obs" || sourceMode === "video") {
          const b64 = captureCurrentVideoFrameBase64();
          if (!b64) return;
          const res = await api.sendLiveFrame({
            image_base64: b64,
            timestamp_ms: Date.now(),
            is_demo: false,
            manual_destruction_pct: manualPct ? Number(manualPct) : null,
          });
          setLiveTelemetry(res);
        }
      } catch {
        // keep stream alive on transient frame errors
      }
    }, intervalMs);

    return () => window.clearInterval(timer);
  }, [isAnalyzing, isPaused, captureFps, sourceMode, manualPct]);

  const handleUpdateMarker = (id: string, x: number, y: number) => {
    setMarkers((prev) => prev.map((m) => (m.id === id ? { ...m, x, y } : m)));
  };

  const toggleCategory = (cat: OverlayCategory) => {
    setVisibleCategories((prev) => ({ ...prev, [cat]: !prev[cat] }));
  };

  return (
    <div className="space-y-5">
      {/* Top Capture Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-slate-800 bg-slate-900/80 p-4">
        <div className="flex flex-wrap items-center gap-2.5">
          <button
            onClick={connectLiveScreen}
            className="flex items-center gap-2 rounded-xl bg-emerald-500 px-3.5 py-2 text-xs font-semibold text-slate-950 hover:bg-emerald-400"
          >
            <Monitor className="h-4 w-4" />
            Connect Live Screen (getDisplayMedia)
          </button>
          <button
            onClick={connectObsCamera}
            className="flex items-center gap-2 rounded-xl border border-sky-500/40 bg-sky-500/15 px-3.5 py-2 text-xs font-semibold text-sky-200 hover:bg-sky-500/25"
          >
            <Camera className="h-4 w-4" />
            OBS Virtual Cam
          </button>
          <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-700 bg-slate-800/80 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-700">
            <ImageIcon className="h-4 w-4 text-amber-400" />
            Upload Screenshot
            <input type="file" accept="image/*" className="hidden" onChange={handleScreenshotUpload} />
          </label>
          <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-700 bg-slate-800/80 px-3 py-2 text-xs font-medium text-slate-200 hover:bg-slate-700">
            <Video className="h-4 w-4 text-purple-400" />
            Recorded Video
            <input type="file" accept="video/*" className="hidden" onChange={handleVideoUpload} />
          </label>
          <button
            onClick={startDemoMode}
            className="flex items-center gap-2 rounded-xl border border-cyan-500/40 bg-cyan-500/15 px-3 py-2 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25"
          >
            <Sparkles className="h-4 w-4" />
            Demo Stream
          </button>
        </div>

        <div className="flex items-center gap-2">
          <label className="text-xs text-slate-400">Enemy TH:</label>
          <select
            value={enemyTh}
            onChange={(e) => setEnemyTh(Number(e.target.value))}
            className="rounded-lg border border-slate-700 bg-slate-950 px-2.5 py-1.5 text-xs text-white"
          >
            {[10, 11, 12, 13, 14, 15, 16, 17].map((th) => (
              <option key={th} value={th}>
                TH{th}
              </option>
            ))}
          </select>
          {videoCameras.length > 0 && (
            <select
              value={selectedCameraId}
              onChange={(e) => setSelectedCameraId(e.target.value)}
              className="max-w-[160px] rounded-lg border border-slate-700 bg-slate-950 px-2 py-1.5 text-xs text-slate-200"
              title="Select OBS Virtual Camera or Webcam"
            >
              {videoCameras.map((c) => (
                <option key={c.deviceId} value={c.deviceId}>
                  {c.label || `Camera ${c.deviceId.slice(0, 6)}`}
                </option>
              ))}
            </select>
          )}
        </div>
      </div>

      {errorMsg && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-200">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {/* Main Split: Video + Tactical Overlay Canvas (Left 8 cols) | Controls & Live Callouts (Right 4 cols) */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <div className="space-y-3 xl:col-span-8">
          {/* Status + Analysis Playback Controls */}
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-800 bg-slate-900/70 px-4 py-2.5 text-xs">
            <div className="flex items-center gap-2">
              <span
                className={`h-2.5 w-2.5 rounded-full ${
                  sourceMode === "idle"
                    ? "bg-slate-500"
                    : isAnalyzing && !isPaused
                    ? "animate-pulse bg-emerald-400"
                    : "bg-amber-400"
                }`}
              />
              <span className="font-medium text-slate-200">{statusText}</span>
              <span className="rounded bg-slate-800 px-2 py-0.5 font-mono-tech text-[11px] text-cyan-300">
                {captureFps} FPS CV
              </span>
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <button
                onClick={runFullWarRoomOnCurrentView}
                className="flex items-center gap-1.5 rounded-lg bg-amber-500 px-3 py-1.5 font-semibold text-slate-950 hover:bg-amber-400"
              >
                <Sparkles className="h-3.5 w-3.5" />
                Generate Attack Plan
              </button>
              {!isAnalyzing ? (
                <button
                  disabled={sourceMode === "idle"}
                  onClick={() => {
                    setIsAnalyzing(true);
                    setIsPaused(false);
                  }}
                  className="flex items-center gap-1 rounded-lg border border-emerald-500/40 bg-emerald-500/15 px-2.5 py-1.5 text-emerald-200 disabled:opacity-40"
                >
                  <Play className="h-3.5 w-3.5" /> Start Live AI
                </button>
              ) : (
                <button
                  onClick={() => setIsPaused((p) => !p)}
                  className="flex items-center gap-1 rounded-lg border border-amber-500/40 bg-amber-500/15 px-2.5 py-1.5 text-amber-200"
                >
                  <Pause className="h-3.5 w-3.5" /> {isPaused ? "Resume" : "Pause"}
                </button>
              )}
              <button
                onClick={connectLiveScreen}
                className="flex items-center gap-1 rounded-lg border border-slate-700 bg-slate-800 px-2.5 py-1.5 text-slate-200 hover:bg-slate-700"
                title="Reconnect Screen Share"
              >
                <RefreshCw className="h-3.5 w-3.5" /> Reconnect
              </button>
              <button
                onClick={stopAllStreams}
                className="flex items-center gap-1 rounded-lg border border-rose-500/40 bg-rose-500/15 px-2.5 py-1.5 text-rose-200"
              >
                <Square className="h-3.5 w-3.5" /> Stop
              </button>
            </div>
          </div>

          {/* Mirrored Gameplay Preview + Signature Tactical Overlay Layer */}
          <div className="relative aspect-video w-full overflow-hidden rounded-2xl border border-slate-800 bg-[#05080f] shadow-2xl">
            <video
              ref={videoRef}
              src={videoFileUrl ?? undefined}
              controls={sourceMode === "video"}
              autoPlay
              playsInline
              muted
              onLoadedMetadata={(e) => {
                const v = e.currentTarget;
                if (v.videoWidth > 0 && v.videoHeight > 0) {
                  setMediaAspectRatio(v.videoWidth / v.videoHeight);
                }
              }}
              className={`h-full w-full object-contain ${
                sourceMode === "screen" || sourceMode === "obs" || sourceMode === "video" ? "block" : "hidden"
              }`}
            />

            {uploadedPreviewUrl && (
              <img
                src={uploadedPreviewUrl}
                alt="War Base Preview"
                onLoad={(e) => {
                  const im = e.currentTarget;
                  if (im.naturalWidth > 0 && im.naturalHeight > 0) {
                    setMediaAspectRatio(im.naturalWidth / im.naturalHeight);
                  }
                }}
                className="h-full w-full object-contain"
              />
            )}

            {sourceMode === "idle" && !uploadedPreviewUrl && (
              <div className="tactical-grid flex h-full w-full flex-col items-center justify-center p-8 text-center">
                <Monitor className="h-12 w-12 text-slate-600" />
                <h3 className="mt-3 text-xl font-bold text-slate-200">
                  No Live Game Window Connected
                </h3>
                <p className="mt-1 max-w-lg text-xs text-slate-400">
                  Mirror your Android phone to Windows via Phone Link, Samsung Flow, or Smart View (no scrcpy), then
                  click <span className="text-emerald-400 font-semibold">Connect Live Screen</span> and pick the
                  mirrored window. Or click <span className="text-cyan-400 font-semibold">Demo Stream</span> to test
                  overlays immediately.
                </p>
              </div>
            )}

            {/* Independent Animated SVG/Canvas Tactical Overlay */}
            <TacticalOverlayCanvas
              markers={markers}
              enabled={overlayEnabled}
              visibleCategories={visibleCategories}
              selectedAgentFilter={agentFilter}
              mediaAspectRatio={mediaAspectRatio}
              editable={true}
              onUpdateMarker={handleUpdateMarker}
            />

            {/* Hidden offscreen canvas for decoupled CV frame extraction */}
            <canvas ref={samplerCanvasRef} className="hidden" />

            {/* Top-right badge indicating recommendation-only safety */}
            <div className="pointer-events-none absolute top-3 right-3 rounded-lg border border-slate-700/80 bg-slate-950/80 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-300 backdrop-blur">
              Overlay Only • Manual Mobile Play
            </div>
          </div>

          {/* Overlay Controls & Legend Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900/75 p-3 text-xs">
            <div className="flex flex-wrap items-center gap-2">
              <button
                onClick={() => setOverlayEnabled((v) => !v)}
                className={`flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 font-semibold ${
                  overlayEnabled ? "bg-cyan-500/20 text-cyan-200 border border-cyan-500/40" : "bg-slate-800 text-slate-400"
                }`}
              >
                {overlayEnabled ? <Eye className="h-3.5 w-3.5" /> : <EyeOff className="h-3.5 w-3.5" />}
                {overlayEnabled ? "Overlays ON" : "Overlays OFF"}
              </button>

              {CATEGORY_LABELS.map((c) => (
                <button
                  key={c.key}
                  onClick={() => toggleCategory(c.key)}
                  className={`flex items-center gap-1.5 rounded-lg border px-2 py-1 transition ${
                    visibleCategories[c.key]
                      ? "border-slate-700 bg-slate-800 text-slate-200"
                      : "border-slate-800/50 bg-slate-950 text-slate-500 opacity-60"
                  }`}
                >
                  <span className={`h-2 w-2 rounded-full ${c.dot}`} />
                  {c.label}
                </button>
              ))}
            </div>
            <div className="text-[11px] text-slate-400">
              Tip: Drag any marker directly on the preview to adjust placement manually.
            </div>
          </div>
        </div>

        {/* Right Panel: Strategy Switcher + Live Battle Assistant Callouts */}
        <div className="space-y-4 xl:col-span-4">
          {/* Strategy Switcher */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4">
            <div className="flex items-center justify-between">
              <h3 className="flex items-center gap-2 text-base font-bold text-white">
                <SlidersHorizontal className="h-4 w-4 text-amber-400" />
                Tactical Blueprint Controls
              </h3>
              {warRoomResult?.is_simulated && (
                <span className="rounded bg-cyan-500/20 px-2 py-0.5 text-[10px] font-bold text-cyan-300">
                  SIMULATED
                </span>
              )}
            </div>

            {warRoomResult ? (
              <div className="mt-3 space-y-3">
                <div>
                  <label className="text-[11px] uppercase text-slate-400">Switch Attack Strategy</label>
                  <select
                    value={selectedStrategyId || warRoomResult.selected_strategy_id}
                    onChange={(e) => setSelectedStrategyId(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                  >
                    {warRoomResult.strategies.map((s) => (
                      <option key={s.strategy_id} value={s.strategy_id}>
                        {s.name} ({s.style} — Est. {s.estimated_destruction_pct}%)
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="text-[11px] uppercase text-slate-400">Filter by Agent Markers</label>
                  <select
                    value={agentFilter}
                    onChange={(e) => setAgentFilter(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
                  >
                    <option value="ALL">All Agents</option>
                    <option value="Scout Agent">Scout Agent (Dangers)</option>
                    <option value="Battle Tactician">Battle Tactician (Routes & Spells)</option>
                  </select>
                </div>

                {(() => {
                  const activePlan =
                    warRoomResult.strategies.find(
                      (s) => s.strategy_id === (selectedStrategyId || warRoomResult.selected_strategy_id)
                    ) ?? warRoomResult.strategies[0];
                  return activePlan ? (
                    <div className="space-y-2 rounded-xl border border-slate-800 bg-slate-950/70 p-3 text-xs">
                      <div className="font-semibold text-amber-300">{activePlan.entry_point}</div>
                      <ul className="space-y-1 text-slate-300">
                        {activePlan.deployment_order.slice(0, 4).map((step, i) => (
                          <li key={i}>{step}</li>
                        ))}
                      </ul>
                    </div>
                  ) : null;
                })()}
              </div>
            ) : (
              <p className="mt-3 text-xs text-slate-400">
                Click <span className="text-amber-300">Generate Attack Plan</span> or{" "}
                <span className="text-cyan-300">Demo Stream</span> to populate animated overlays.
              </p>
            )}
          </div>

          {/* Live Battle Assistant Telemetry */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4">
            <h3 className="text-base font-bold text-white">Live Battle Assistant (Agent 4)</h3>
            {liveTelemetry ? (
              <div className="mt-3 space-y-3 text-xs">
                <div className="grid grid-cols-2 gap-2">
                  <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5">
                    <div className="text-[10px] text-slate-400">DESTRUCTION</div>
                    <div className="font-mono-tech text-lg font-bold text-emerald-400">
                      {liveTelemetry.destruction_pct != null ? `${liveTelemetry.destruction_pct}%` : "Manual Check"}
                    </div>
                  </div>
                  <div className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5">
                    <div className="text-[10px] text-slate-400">HUD CONFIDENCE</div>
                    <div className="font-mono-tech text-lg font-bold text-cyan-300">
                      {Math.round(liveTelemetry.hud_confidence * 100)}%
                    </div>
                  </div>
                </div>

                {liveTelemetry.requires_manual_confirmation && (
                  <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 p-2.5 text-amber-200">
                    Low HUD confidence — enter observed destruction % manually:
                    <input
                      type="number"
                      min={0}
                      max={100}
                      placeholder="e.g. 52"
                      value={manualPct}
                      onChange={(e) => setManualPct(e.target.value)}
                      className="mt-1.5 w-full rounded border border-amber-500/30 bg-slate-950 px-2 py-1 text-xs text-white"
                    />
                  </div>
                )}

                <div className="space-y-1.5">
                  <div className="text-[11px] font-semibold uppercase text-slate-400">Live Callouts</div>
                  {liveTelemetry.tactical_alerts.map((al, i) => (
                    <div key={i} className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-2 text-emerald-200">
                      {al}
                    </div>
                  ))}
                </div>
              </div>
            ) : (
              <p className="mt-2 text-xs text-slate-400">
                Start Live AI stream analysis to receive real-time 2–5 FPS deployment & spell callouts.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
