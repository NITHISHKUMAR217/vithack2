import React, { useEffect, useRef, useState } from "react";
import { OverlayCategory, OverlayMarker } from "../types";

interface Props {
  markers: OverlayMarker[];
  enabled: boolean;
  visibleCategories: Record<OverlayCategory, boolean>;
  selectedAgentFilter: string;
  mediaAspectRatio: number; // width / height of underlying video or image
  editable?: boolean;
  onUpdateMarker?: (id: string, x: number, y: number) => void;
}

const CATEGORY_COLORS: Record<OverlayCategory, { stroke: string; fill: string; badge: string }> = {
  deployment: { stroke: "#22c55e", fill: "rgba(34, 197, 94, 0.20)", badge: "#16a34a" },
  route: { stroke: "#38bdf8", fill: "rgba(56, 189, 248, 0.16)", badge: "#0284c7" },
  danger: { stroke: "#ef4444", fill: "rgba(239, 68, 68, 0.18)", badge: "#dc2626" },
  spell: { stroke: "#facc15", fill: "rgba(250, 204, 21, 0.18)", badge: "#ca8a04" },
  hero_ability: { stroke: "#c084fc", fill: "rgba(192, 132, 252, 0.22)", badge: "#9333ea" },
  sequence: { stroke: "#f8fafc", fill: "rgba(15, 23, 42, 0.90)", badge: "#f59e0b" },
};

export const TacticalOverlayCanvas: React.FC<Props> = ({
  markers,
  enabled,
  visibleCategories,
  selectedAgentFilter,
  mediaAspectRatio,
  editable = true,
  onUpdateMarker,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [box, setBox] = useState({ left: 0, top: 0, width: 800, height: 450 });
  const [draggingId, setDraggingId] = useState<string | null>(null);
  const [hoveredId, setHoveredId] = useState<string | null>(null);

  // Recompute exact letterboxed video/image rect on resize or aspect ratio / orientation change
  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const recompute = () => {
      const cw = el.clientWidth || 1;
      const ch = el.clientHeight || 1;
      const ar = mediaAspectRatio > 0 ? mediaAspectRatio : 16 / 9;
      let width = cw;
      let height = cw / ar;
      if (height > ch) {
        height = ch;
        width = ch * ar;
      }
      const left = (cw - width) / 2;
      const top = (ch - height) / 2;
      setBox({ left, top, width, height });
    };

    recompute();
    const obs = new ResizeObserver(recompute);
    obs.observe(el);
    return () => obs.disconnect();
  }, [mediaAspectRatio]);

  const handlePointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    if (!draggingId || !onUpdateMarker) return;
    const svgRect = e.currentTarget.getBoundingClientRect();
    const nx = Math.min(0.98, Math.max(0.02, (e.clientX - svgRect.left) / Math.max(svgRect.width, 1)));
    const ny = Math.min(0.98, Math.max(0.02, (e.clientY - svgRect.top) / Math.max(svgRect.height, 1)));
    onUpdateMarker(draggingId, Number(nx.toFixed(4)), Number(ny.toFixed(4)));
  };

  const handlePointerUp = () => setDraggingId(null);

  const filtered = markers.filter((m) => {
    if (!visibleCategories[m.category]) return false;
    if (selectedAgentFilter !== "ALL" && m.agent_source !== selectedAgentFilter) return false;
    return true;
  });

  return (
    <div
      ref={containerRef}
      className="pointer-events-none absolute inset-0 overflow-hidden select-none"
    >
      {enabled && (
        <svg
          style={{
            position: "absolute",
            left: `${box.left}px`,
            top: `${box.top}px`,
            width: `${box.width}px`,
            height: `${box.height}px`,
          }}
          viewBox="0 0 1000 1000"
          preserveAspectRatio="none"
          className={editable ? "pointer-events-auto" : "pointer-events-none"}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onPointerLeave={handlePointerUp}
        >
          <defs>
            <marker
              id="arrow-blue"
              viewBox="0 0 10 10"
              refX="8"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="#38bdf8" />
            </marker>
            <marker
              id="arrow-green"
              viewBox="0 0 10 10"
              refX="8"
              refY="5"
              markerWidth="6"
              markerHeight="6"
              orient="auto-start-reverse"
            >
              <path d="M 0 1 L 10 5 L 0 9 z" fill="#22c55e" />
            </marker>
          </defs>

          {/* Animated attack routes (Blue arrows) */}
          {filtered
            .filter((m) => m.category === "route" && m.x2 != null && m.y2 != null)
            .map((m) => {
              const x1 = m.x * 1000;
              const y1 = m.y * 1000;
              const x2 = (m.x2 ?? m.x) * 1000;
              const y2 = (m.y2 ?? m.y) * 1000;
              return (
                <g key={m.id} className="cursor-grab" onPointerDown={() => editable && setDraggingId(m.id)}>
                  <line
                    x1={x1}
                    y1={y1}
                    x2={x2}
                    y2={y2}
                    stroke="#38bdf8"
                    strokeWidth="6"
                    strokeDasharray="16 10"
                    markerEnd="url(#arrow-blue)"
                    opacity={0.92}
                  >
                    <animate
                      attributeName="stroke-dashoffset"
                      from="52"
                      to="0"
                      dur="1.4s"
                      repeatCount="indefinite"
                    />
                  </line>
                  <text
                    x={(x1 + x2) / 2}
                    y={(y1 + y2) / 2 - 12}
                    fill="#bae6fd"
                    fontSize="20"
                    fontWeight="700"
                    textAnchor="middle"
                    stroke="#020617"
                    strokeWidth="4"
                    paintOrder="stroke"
                  >
                    {m.label}
                  </text>
                </g>
              );
            })}

          {/* Zone & point markers: danger, spell, hero_ability, deployment */}
          {filtered
            .filter((m) => m.category !== "route" && m.category !== "sequence")
            .map((m) => {
              const cx = m.x * 1000;
              const cy = m.y * 1000;
              const r = Math.max(24, m.radius * 900);
              const palette = CATEGORY_COLORS[m.category];
              const isHovered = hoveredId === m.id;
              return (
                <g
                  key={m.id}
                  className={editable ? "cursor-grab active:cursor-grabbing" : ""}
                  onPointerDown={() => editable && setDraggingId(m.id)}
                  onPointerEnter={() => setHoveredId(m.id)}
                  onPointerLeave={() => setHoveredId(null)}
                >
                  {/* Animated pulsing ring */}
                  <circle
                    cx={cx}
                    cy={cy}
                    r={r}
                    fill={palette.fill}
                    stroke={palette.stroke}
                    strokeWidth={isHovered ? "5" : "3.5"}
                    strokeDasharray={m.category === "danger" ? "10 6" : undefined}
                  >
                    <animate
                      attributeName="r"
                      values={`${r * 0.92};${r * 1.08};${r * 0.92}`}
                      dur={m.category === "danger" ? "2.1s" : "1.7s"}
                      repeatCount="indefinite"
                    />
                  </circle>

                  {/* Green inward deployment vector arrow for troop deployment */}
                  {m.category === "deployment" && (
                    <line
                      x1={cx}
                      y1={cy + r * 0.95}
                      x2={cx}
                      y2={cy - r * 0.35}
                      stroke="#22c55e"
                      strokeWidth="5"
                      markerEnd="url(#arrow-green)"
                    />
                  )}

                  {/* Label Pill */}
                  <text
                    x={cx}
                    y={cy + r + 22}
                    fill="#f8fafc"
                    fontSize="18"
                    fontWeight="600"
                    textAnchor="middle"
                    stroke="#020617"
                    strokeWidth="5"
                    paintOrder="stroke"
                  >
                    {m.label}
                  </text>
                </g>
              );
            })}

          {/* Numbered deployment sequence badges */}
          {filtered
            .filter((m) => m.category === "sequence")
            .map((m) => {
              const cx = m.x * 1000;
              const cy = m.y * 1000;
              return (
                <g
                  key={m.id}
                  className={editable ? "cursor-grab active:cursor-grabbing" : ""}
                  onPointerDown={() => editable && setDraggingId(m.id)}
                >
                  <circle cx={cx} cy={cy - 34} r="20" fill="#f59e0b" stroke="#020617" strokeWidth="3" />
                  <text
                    x={cx}
                    y={cy - 27}
                    fill="#020617"
                    fontSize="20"
                    fontWeight="800"
                    textAnchor="middle"
                  >
                    {m.step_number ?? "•"}
                  </text>
                </g>
              );
            })}
        </svg>
      )}
    </div>
  );
};
