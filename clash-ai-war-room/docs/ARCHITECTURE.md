# System Architecture

## 1. Screen-Sharing & Decoupled Frame Pipeline (Zero `scrcpy`)
- **Video Display Path:** `navigator.mediaDevices.getDisplayMedia()` (or `getUserMedia()` for OBS Virtual Camera) renders directly into an HTML5 `<video>` element at full 30–60 FPS with zero AI blocking.
- **CV Frame Extraction Path:** A separate offscreen `<canvas>` samples frames at a configurable 1–10 FPS (default 3 FPS) and dispatches JPEG frames to `/api/live/frame` or `/api/war-room/analyze-frame`.
- **Normalized Tactical Overlay:** `TacticalOverlayCanvas.tsx` uses a `ResizeObserver` to compute the exact rendered letterbox rectangle inside the `<video>`/`<img>` viewport and maps normalized `[0..1]` coordinates into SVG vector arrows, pulsing danger rings, spell zones, hero markers, and numbered sequence badges.

## 2. Multi-Agent Debate & Decision Pipeline
1. **Scout Agent (`scout_agent.py`)** — Runs OpenCV HSV/contour/quadrant analysis (plus optional YOLO / Vision LLM) to identify structure clusters and entry angles.
2. **Battle Tactician (`battle_tactician.py`)** — Generates 2–3 TH-legal Ground/Air/Hybrid attack blueprints with normalized overlay coordinates.
3. **Critic Agent (`critic_agent.py`)** — Audits trap risks, pathing traps, splash overlap, and unverified assumptions; can reject weak plans.
4. **Tactician Revision** — Mitigates Critic objections before final ranking.
5. **Upgrade & Economy (`upgrade_economy_agent.py`) + War Prep (`war_prep_agent.py`)** — Supplies builder/lab/hero downtime and CWL schedule constraints.
6. **Chief Reviewer (`chief_reviewer.py`) + Decision Engine (`decision_engine.py`)** — Resolves contradictions, ranks surviving plans, and outputs the final overlay blueprint.
