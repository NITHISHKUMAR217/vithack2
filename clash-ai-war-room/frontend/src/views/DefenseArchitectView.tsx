import React, { useState } from "react";
import { Shield, Sparkles, Upload } from "lucide-react";
import { api } from "../api/client";
import { TacticalOverlayCanvas } from "../components/TacticalOverlayCanvas";
import { OverlayCategory, VillageProfile } from "../types";

interface Props {
  profile: VillageProfile | null;
}

export const DefenseArchitectView: React.FC<Props> = ({ profile }) => {
  const [analysis, setAnalysis] = useState<any>(null);
  const [previewUrl, setPreviewUrl] = useState<string>("/assets/samples/sample_home_village_th14.png");
  const [aspectRatio, setAspectRatio] = useState(16 / 9);
  const [loading, setLoading] = useState(false);

  const visibleAll: Record<OverlayCategory, boolean> = {
    deployment: true,
    route: true,
    danger: true,
    spell: true,
    hero_ability: true,
    sequence: true,
  };

  const runDemoDefense = async () => {
    setLoading(true);
    setPreviewUrl(`/assets/samples/sample_home_village_th14.png?t=${Date.now()}`);
    const fd = new FormData();
    fd.append("is_demo", "true");
    fd.append("town_hall", String(profile?.town_hall ?? 14));
    try {
      const res = await api.analyzeDefense(fd);
      setAnalysis(res);
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setLoading(true);
    setPreviewUrl(URL.createObjectURL(file));
    const fd = new FormData();
    fd.append("file", file);
    fd.append("is_demo", "false");
    fd.append("town_hall", String(profile?.town_hall ?? 14));
    try {
      const res = await api.analyzeDefense(fd);
      setAnalysis(res);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-2xl border border-slate-800 bg-slate-900/80 p-5">
        <div>
          <h1 className="text-2xl font-bold text-white">Defense Architect (Agent 5)</h1>
          <p className="text-xs text-slate-400">
            Audit Town Hall exposure, Air/Ground coverage, trap geometry, and anti-3-star layout options.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <label className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-700 bg-slate-800 px-3.5 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-700">
            <Upload className="h-4 w-4 text-amber-400" />
            Upload Village Screenshot
            <input type="file" accept="image/*" className="hidden" onChange={handleUpload} />
          </label>
          <button
            disabled={loading}
            onClick={runDemoDefense}
            className="flex items-center gap-2 rounded-xl bg-amber-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-amber-400 disabled:opacity-50"
          >
            <Sparkles className="h-4 w-4" />
            {loading ? "Auditing Layout..." : "Audit Sample TH14 Village"}
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Visual Village Preview + Defense Overlay */}
        <div className="space-y-3 xl:col-span-7">
          <div className="relative aspect-video w-full overflow-hidden rounded-2xl border border-slate-800 bg-[#05080f]">
            <img
              src={previewUrl}
              alt="Player Village Layout"
              onLoad={(e) => {
                const im = e.currentTarget;
                if (im.naturalWidth > 0 && im.naturalHeight > 0) {
                  setAspectRatio(im.naturalWidth / im.naturalHeight);
                }
              }}
              className="h-full w-full object-contain"
            />
            {analysis?.overlay_markers && (
              <TacticalOverlayCanvas
                markers={analysis.overlay_markers}
                enabled={true}
                visibleCategories={visibleAll}
                selectedAgentFilter="ALL"
                mediaAspectRatio={aspectRatio}
                editable={false}
              />
            )}
          </div>
          {analysis?.disclaimer && (
            <div className="rounded-xl border border-slate-800 bg-slate-900/70 px-4 py-2.5 text-xs text-slate-400">
              <strong className="text-amber-300">Notice:</strong> {analysis.disclaimer}
            </div>
          )}
        </div>

        {/* Scores & Recommendations */}
        <div className="space-y-4 xl:col-span-5">
          {analysis ? (
            <>
              <div className="grid grid-cols-3 gap-3">
                <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3 text-center">
                  <div className="text-[10px] text-slate-400">AIR COVERAGE</div>
                  <div className="font-mono-tech text-2xl font-bold text-sky-400">
                    {analysis.scores.air_coverage}
                  </div>
                </div>
                <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3 text-center">
                  <div className="text-[10px] text-slate-400">GROUND COVERAGE</div>
                  <div className="font-mono-tech text-2xl font-bold text-emerald-400">
                    {analysis.scores.ground_coverage}
                  </div>
                </div>
                <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-3 text-center">
                  <div className="text-[10px] text-slate-400">TH PROTECTION</div>
                  <div className="font-mono-tech text-2xl font-bold text-amber-400">
                    {analysis.scores.th_protection}
                  </div>
                </div>
              </div>

              <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 text-xs">
                <h3 className="text-sm font-bold text-rose-300">Detected Vulnerabilities</h3>
                <ul className="mt-2 space-y-1.5 text-slate-300">
                  {analysis.weaknesses.map((w: string, i: number) => (
                    <li key={i}>• {w}</li>
                  ))}
                </ul>
              </div>

              <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 text-xs">
                <h3 className="text-sm font-bold text-yellow-300">Trap Placement & Anti-3-Star Adjustments</h3>
                <ul className="mt-2 space-y-1.5 text-slate-300">
                  {analysis.trap_suggestions.map((t: string, i: number) => (
                    <li key={i}>• {t}</li>
                  ))}
                  {analysis.layout_adjustments.map((l: string, i: number) => (
                    <li key={`adj-${i}`} className="text-cyan-200">
                      → {l}
                    </li>
                  ))}
                </ul>
              </div>

              <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-4 text-xs">
                <h3 className="text-sm font-bold text-white">Alternative Defensive Concepts</h3>
                <div className="mt-2 space-y-2">
                  {analysis.alternative_layouts.map((alt: any, i: number) => (
                    <div key={i} className="rounded-lg border border-slate-800 bg-slate-950/70 p-2.5">
                      <div className="font-bold text-amber-300">{alt.name}</div>
                      <div className="text-slate-400">Best vs: {alt.best_against}</div>
                      <div className="text-slate-300">{alt.tradeoff}</div>
                    </div>
                  ))}
                </div>
              </div>
            </>
          ) : (
            <div className="flex h-full min-h-[280px] flex-col items-center justify-center rounded-2xl border border-dashed border-slate-800 p-8 text-center">
              <Shield className="h-10 w-10 text-slate-600" />
              <p className="mt-2 text-sm text-slate-300">
                Upload a screenshot of your home or war village, or click{" "}
                <span className="text-amber-300 font-semibold">Audit Sample TH14 Village</span>.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
