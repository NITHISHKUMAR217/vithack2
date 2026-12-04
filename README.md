# Clash of Clans AI War Room
**Autonomous Team of AI Problem-Solvers**

A recommendation-only strategic companion for Clash of Clans built with an **8-Agent AI Orchestrator**, **OpenCV Computer Vision**, **Browser Screen Capture (`getDisplayMedia` + OBS Virtual Camera — zero `scrcpy`)**, **Animated Normalized Tactical Overlays**, and **SQLite Village Progression Intelligence**.

> **Safety & Fair-Play Policy:** This application is strictly a recommendation-only companion. It **never** injects inputs, automates troop deployment, modifies the game client, or uses `scrcpy`/ADB. The player retains 100% manual control on their device.

---

## Project Structure

```text
clash-ai-war-room/
├── assets/
│   ├── demo/                  # Synthetic TH14 demo war base, raid video & metadata
│   ├── samples/               # Sample war & village layouts for offline testing
│   └── generate_demo_assets.py
├── backend/
│   ├── agents/                # 8 specialized AI agents + CoC TH game catalog + LLM fallback
│   ├── api/                   # FastAPI REST & WebSocket endpoints (/ws/war-room)
│   ├── database/              # SQLite + SQLAlchemy ORM models & demo seeding
│   ├── decision_engine/       # Final blueprint selector & normalized overlay coordinates
│   ├── orchestrator/          # Multi-agent debate & Critic revision pipeline
│   ├── video/                 # OpenCV replay video frame sampler & motion analyzer
│   ├── vision/                # OpenCV structural CV + optional YOLO/Vision LLM adapter
│   ├── config.py
│   └── main.py
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API.md
│   └── HACKATHON_DEMO.md
├── frontend/                  # React + Vite + TypeScript + Tailwind + Framer Motion + Recharts
├── tests/                     # Pytest backend integration & agent test suite
├── .env.example
├── package.json
└── requirements.txt
```

---

## Installation Guide

### Prerequisites
- **Python 3.11+** (tested on Python 3.13)
- **Node.js 20+** and `npm`

### 1. Backend Setup
```powershell
cd C:\Users\khnit\.gemini\antigravity\scratch\clash-ai-war-room
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

### 2. Frontend Setup
```powershell
cd frontend
npm.cmd install
```

---

## Startup Commands

Open **two terminals** inside `clash-ai-war-room`:

**Terminal 1 — FastAPI Backend (Port 8000):**
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000
```

**Terminal 2 — React Vite Frontend (Port 5173):**
```powershell
npm.cmd --prefix frontend run dev
```

Then open **http://localhost:5173** in Chrome or Edge.

---

## Screen-Sharing Guide (No `scrcpy`)

### Method A: Android Mobile → Windows Laptop
1. Mirror your Android screen to Windows using **Windows Phone Link**, **Samsung Flow**, **Smart View**, or **Wireless Display** (no `scrcpy` or ADB required).
2. Open Clash of Clans on your mobile phone.
3. In the War Room web app, go to **Live Battle** and click **Connect Live Screen (`getDisplayMedia`)**.
4. Choose the mirrored mobile window in the browser picker.
5. Smooth video preview renders independently while the offscreen CV sampler analyzes 2–5 FPS (configurable in **Settings**).

### Method B: Laptop Window / Tab / Display
Click **Connect Live Screen (`getDisplayMedia`)** and select any window, browser tab, or full monitor.

### Method C: OBS Virtual Camera
Start **OBS Virtual Camera** with your capture card or mirror source, then click **OBS Virtual Cam** in **Live Battle**.

---

## Running Tests

```powershell
.\.venv\Scripts\python.exe -m pytest -v
npm.cmd --prefix frontend run build
```
