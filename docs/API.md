# Clash of Clans AI War Room — API Documentation

Base URL: `http://localhost:8000` (proxied via Vite in development)

## Health & Reference
- `GET /api/health` — Returns backend status, LLM mode (`openai_compatible` vs `rule_based_fallback`), vision backend, `scrcpy_used: false`, and safety policy.
- `GET /api/catalog` — Returns official Town Hall capacities (`TH8`–`TH17`), troop housing catalog, and spell space catalog.

## Village State, Builders & Clan Wars (SQLite)
- `GET /api/village` — Returns player profile, builder tasks, and scheduled Clan Wars/CWL dates.
- `PUT /api/village` — Updates user-confirmed village state (Town Hall, resources, heroes, troops, spells, lab status, magic items).
- `POST /api/village/reset-demo` — Restores seeded TH14 demo dataset.
- `POST /api/builders` / `DELETE /api/builders/{id}` — Upsert or delete builder task slots.
- `POST /api/wars` / `DELETE /api/wars/{id}` — Add or remove scheduled Clan War / CWL events.

## Multi-Agent War Room & Live Stream
- `POST /api/war-room/analyze-frame` — Runs the 8-agent War Room Orchestrator on a base64 frame or `is_demo: true`.
- `POST /api/war-room/analyze-upload` — Multipart image upload analyzed via OpenCV + Orchestrator.
- `GET /api/war-room/sessions` — Lists recent persisted War Room sessions.
- `POST /api/live/frame` — Processes live 2–5 FPS frames via **Live Battle Assistant (Agent 4)**.
- `WS /ws/war-room` — Real-time WebSocket streaming `agent_step` progress events and `live_frame_result` updates.

## Strategy, Defense, Upgrades, Army & Replay
- `POST /api/strategy/compare` — Compares Ground, Air, and Hybrid blueprints with Critic reviews.
- `POST /api/defense/analyze` — Runs **Defense Architect (Agent 5)** on uploaded village image or sample layout.
- `GET /api/upgrades/plan?allow_hero_override=false` — Runs **Upgrade & Economy Agent (Agent 6)** with CWL hero protection.
- `GET /api/armies` / `POST /api/armies/validate` / `POST /api/armies` — Validates & saves TH-legal army compositions.
- `GET /api/war-prep/readiness` — Computes 100-point **War Readiness Score** & checklist via **Agent 7**.
- `GET /api/battles` / `POST /api/battles/analyze-replay` / `POST /api/battles/analyze-demo-replay` — OpenCV video replay motion & surge analysis.
- `GET /api/analytics/summary` — Aggregated battle, hero, and builder utilization metrics.
