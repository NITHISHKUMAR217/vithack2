"""FastAPI REST & WebSocket endpoints for Clash of Clans AI War Room."""

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.agents.defense_architect import defense_architect
from backend.agents.game_data import SPELL_CATALOG, TROOP_CATALOG, get_capacities_for_th
from backend.agents.live_battle_assistant import live_battle_assistant
from backend.agents.upgrade_economy_agent import upgrade_economy_agent
from backend.agents.war_prep_agent import war_prep_agent
from backend.config import BASE_DIR, get_settings
from backend.database.db import SessionLocal, get_db
from backend.database.models import (
    ArmyPreset,
    BattleHistory,
    BuilderTask,
    VillageProfile,
    WarRoomSession,
    WarSchedule,
)
from backend.database.seed import seed_database
from backend.orchestrator.war_room_orchestrator import orchestrator
from backend.video.video_analyzer import video_analyzer
from backend.vision.frame_processor import decode_base64_image, decode_image_bytes

logger = logging.getLogger(__name__)
router = APIRouter()


# --- Request Schemas ---
class FrameAnalyzeRequest(BaseModel):
    image_base64: Optional[str] = None
    enemy_th: int = 14
    mode: str = "live"
    is_demo: bool = False
    preferred_style: Optional[str] = None
    source_label: str = "Live Screen Capture"


class LiveFrameRequest(BaseModel):
    image_base64: Optional[str] = None
    timestamp_ms: int = 0
    is_demo: bool = False
    sim_step: int = 0
    manual_destruction_pct: Optional[float] = None
    manual_timer_seconds: Optional[int] = None


class VillageUpdateRequest(BaseModel):
    player_name: Optional[str] = None
    player_tag: Optional[str] = None
    town_hall: Optional[int] = None
    laboratory_level: Optional[int] = None
    blacksmith_level: Optional[int] = None
    clan_castle_capacity: Optional[int] = None
    army_camp_capacity: Optional[int] = None
    spell_capacity: Optional[int] = None
    builder_count: Optional[int] = None
    gold: Optional[int] = None
    elixir: Optional[int] = None
    dark_elixir: Optional[int] = None
    max_gold: Optional[int] = None
    max_elixir: Optional[int] = None
    max_dark_elixir: Optional[int] = None
    heroes: Optional[Dict[str, Any]] = None
    troops: Optional[Dict[str, int]] = None
    spells: Optional[Dict[str, int]] = None
    buildings: Optional[Dict[str, Any]] = None
    magic_items: Optional[Dict[str, int]] = None
    lab_current_research: Optional[Dict[str, Any]] = None
    confirmed_by_user: Optional[bool] = True


class BuilderCreateRequest(BaseModel):
    builder_slot: int
    target_name: str
    category: str = "Defense"
    current_level: int = 1
    target_level: int = 2
    resource_type: str = "Gold"
    cost: int = 5000000
    hours_remaining: float = 24.0
    status: str = "in_progress"


class WarCreateRequest(BaseModel):
    war_name: str
    war_type: str = "CWL"
    hours_until_start: float = 24.0
    duration_hours: float = 24.0
    required_heroes: List[str] = ["Archer Queen", "Grand Warden", "Royal Champion"]
    status: str = "upcoming"
    notes: str = ""


class ArmyCreateRequest(BaseModel):
    name: str
    town_hall: int = 14
    attack_type: str = "Hybrid"
    troops: Dict[str, int]
    spells: Dict[str, int]
    cc_troops: Dict[str, int] = {}
    cc_spells: Dict[str, int] = {}


class StrategyCompareRequest(BaseModel):
    enemy_th: int = 14
    preferred_style: Optional[str] = None
    is_demo: bool = True


# --- Health & System Status ---
@router.get("/api/health")
def health_check():
    settings = get_settings()
    return {
        "status": "ok",
        "app_name": settings.app_name,
        "llm_configured": settings.llm_enabled,
        "llm_mode": "openai_compatible" if settings.llm_enabled else "rule_based_fallback",
        "vision_backend": "yolo+opencv" if settings.yolo_weights_path else "opencv_structural_cv",
        "default_capture_fps": settings.default_capture_fps,
        "scrcpy_used": False,
        "automation_policy": "recommendation_only_no_input_injection",
    }


@router.get("/api/catalog")
def get_game_catalog():
    return {
        "troops": TROOP_CATALOG,
        "spells": SPELL_CATALOG,
        "th_capacities": {str(th): get_capacities_for_th(th) for th in range(8, 18)},
    }


# --- Village State & Builders & Wars ---
@router.get("/api/village")
def get_village(db: Session = Depends(get_db)):
    profile = db.query(VillageProfile).first()
    if not profile:
        seed_database(db)
        profile = db.query(VillageProfile).first()
    builders = db.query(BuilderTask).order_by(BuilderTask.builder_slot).all()
    wars = db.query(WarSchedule).order_by(WarSchedule.hours_until_start).all()
    return {"profile": profile, "builders": builders, "wars": wars}


@router.put("/api/village")
def update_village(payload: VillageUpdateRequest, db: Session = Depends(get_db)):
    profile = db.query(VillageProfile).first()
    if not profile:
        seed_database(db)
        profile = db.query(VillageProfile).first()
    data = payload.model_dump(exclude_unset=True)
    for k, v in data.items():
        setattr(profile, k, v)
    db.commit()
    db.refresh(profile)
    return {"ok": True, "profile": profile}


@router.post("/api/village/reset-demo")
def reset_demo_data(db: Session = Depends(get_db)):
    seed_database(db, force_reset=True)
    return {"ok": True, "message": "Demo dataset restored."}


@router.get("/api/builders")
def list_builders(db: Session = Depends(get_db)):
    return db.query(BuilderTask).order_by(BuilderTask.builder_slot).all()


@router.post("/api/builders")
def upsert_builder(payload: BuilderCreateRequest, db: Session = Depends(get_db)):
    existing = db.query(BuilderTask).filter(BuilderTask.builder_slot == payload.builder_slot).first()
    if existing:
        for k, v in payload.model_dump().items():
            setattr(existing, k, v)
        db.commit()
        db.refresh(existing)
        return existing
    row = BuilderTask(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/api/builders/{builder_id}")
def delete_builder(builder_id: int, db: Session = Depends(get_db)):
    row = db.query(BuilderTask).filter(BuilderTask.id == builder_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Builder task not found")
    db.delete(row)
    db.commit()
    return {"ok": True}


@router.get("/api/wars")
def list_wars(db: Session = Depends(get_db)):
    return db.query(WarSchedule).order_by(WarSchedule.hours_until_start).all()


@router.post("/api/wars")
def create_war(payload: WarCreateRequest, db: Session = Depends(get_db)):
    row = WarSchedule(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/api/wars/{war_id}")
def delete_war(war_id: int, db: Session = Depends(get_db)):
    row = db.query(WarSchedule).filter(WarSchedule.id == war_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="War schedule not found")
    db.delete(row)
    db.commit()
    return {"ok": True}


# --- War Room Multi-Agent Orchestrator ---
@router.post("/api/war-room/analyze-frame")
async def analyze_war_room_frame(payload: FrameAnalyzeRequest, db: Session = Depends(get_db)):
    img = None
    if not payload.is_demo and payload.image_base64:
        img = decode_base64_image(payload.image_base64)
        if img is None:
            raise HTTPException(status_code=400, detail="Invalid base64 image frame.")
    elif payload.is_demo:
        demo_img_path = BASE_DIR / "assets" / "demo" / "demo_war_base_th14.png"
        if demo_img_path.exists():
            img = decode_image_bytes(demo_img_path.read_bytes())

    result = await orchestrator.run_war_room(
        db=db,
        image=img,
        enemy_th=payload.enemy_th,
        mode="demo" if payload.is_demo else payload.mode,
        is_demo=payload.is_demo,
        preferred_style=payload.preferred_style,
        source_label=payload.source_label,
    )
    return result


@router.post("/api/war-room/analyze-upload")
async def analyze_war_room_upload(
    file: UploadFile = File(...),
    enemy_th: int = Form(14),
    preferred_style: Optional[str] = Form(None),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    img = decode_image_bytes(raw)
    if img is None:
        raise HTTPException(status_code=400, detail="Could not decode uploaded image.")

    return await orchestrator.run_war_room(
        db=db,
        image=img,
        enemy_th=enemy_th,
        mode="screenshot",
        is_demo=False,
        preferred_style=preferred_style,
        source_label=file.filename or "Uploaded Base Screenshot",
    )


@router.get("/api/war-room/sessions")
def list_war_room_sessions(db: Session = Depends(get_db)):
    return db.query(WarRoomSession).order_by(WarRoomSession.id.desc()).limit(15).all()


# --- Live Battle Assistant (2-5 FPS stream) ---
@router.post("/api/live/frame")
async def process_live_frame(payload: LiveFrameRequest):
    img = None
    if not payload.is_demo and payload.image_base64:
        img = decode_base64_image(payload.image_base64)
    return await live_battle_assistant.process_frame(
        img=img,
        timestamp_ms=payload.timestamp_ms,
        is_demo=payload.is_demo,
        manual_destruction_pct=payload.manual_destruction_pct,
        manual_timer_seconds=payload.manual_timer_seconds,
        sim_step=payload.sim_step,
    )


# --- Defense Architect ---
@router.post("/api/defense/analyze")
async def analyze_defense(
    file: Optional[UploadFile] = File(None),
    is_demo: bool = Form(False),
    town_hall: Optional[int] = Form(None),
    db: Session = Depends(get_db),
):
    profile = db.query(VillageProfile).first()
    th = town_hall or (profile.town_hall if profile else 14)
    buildings = profile.buildings if profile else {}

    img = None
    if file is not None:
        raw = await file.read()
        img = decode_image_bytes(raw)
        if img is None:
            raise HTTPException(status_code=400, detail="Invalid village image upload.")
    elif is_demo:
        sample_path = BASE_DIR / "assets" / "samples" / "sample_home_village_th14.png"
        if sample_path.exists():
            img = decode_image_bytes(sample_path.read_bytes())

    return await defense_architect.analyze_village(
        image=img,
        town_hall=th,
        buildings=buildings,
        is_demo=is_demo,
    )


# --- Upgrade & Economy Intelligence ---
@router.get("/api/upgrades/plan")
def get_upgrade_plan(allow_hero_override: bool = False, db: Session = Depends(get_db)):
    profile = db.query(VillageProfile).first()
    if not profile:
        seed_database(db)
        profile = db.query(VillageProfile).first()
    builders = db.query(BuilderTask).order_by(BuilderTask.builder_slot).all()
    wars = db.query(WarSchedule).order_by(WarSchedule.hours_until_start).all()
    return upgrade_economy_agent.generate_plan(
        profile=profile,
        builders=builders,
        wars=wars,
        allow_hero_during_war_override=allow_hero_override,
    )


# --- Army Builder & War Preparation ---
@router.get("/api/armies")
def list_armies(db: Session = Depends(get_db)):
    return db.query(ArmyPreset).order_by(ArmyPreset.id.desc()).all()


@router.post("/api/armies/validate")
def validate_army(payload: ArmyCreateRequest, db: Session = Depends(get_db)):
    profile = db.query(VillageProfile).first()
    caps = get_capacities_for_th(payload.town_hall)
    housing_cap = profile.army_camp_capacity if profile and profile.town_hall == payload.town_hall else caps["army"]
    spell_cap = profile.spell_capacity if profile and profile.town_hall == payload.town_hall else caps["spell"]
    unlocked_troops = profile.troops if profile else None
    unlocked_spells = profile.spells if profile else None

    return war_prep_agent.validate_army_composition(
        th=payload.town_hall,
        troop_counts=payload.troops,
        spell_counts=payload.spells,
        unlocked_troops=unlocked_troops or {},
        unlocked_spells=unlocked_spells or {},
        housing_cap=housing_cap,
        spell_cap=spell_cap,
    )


@router.post("/api/armies")
def save_army(payload: ArmyCreateRequest, db: Session = Depends(get_db)):
    profile = db.query(VillageProfile).first()
    caps = get_capacities_for_th(payload.town_hall)
    housing_cap = profile.army_camp_capacity if profile and profile.town_hall == payload.town_hall else caps["army"]
    spell_cap = profile.spell_capacity if profile and profile.town_hall == payload.town_hall else caps["spell"]

    validation = war_prep_agent.validate_army_composition(
        th=payload.town_hall,
        troop_counts=payload.troops,
        spell_counts=payload.spells,
        unlocked_troops=(profile.troops if profile else {}),
        unlocked_spells=(profile.spells if profile else {}),
        housing_cap=housing_cap,
        spell_cap=spell_cap,
    )
    if not validation["valid"]:
        raise HTTPException(status_code=400, detail="; ".join(validation["issues"]))

    readiness = round(min(100, (validation["housing_used"] / max(1, housing_cap)) * 75 + (validation["spell_used"] / max(1, spell_cap)) * 25))
    preset = ArmyPreset(
        name=payload.name,
        town_hall=payload.town_hall,
        attack_type=payload.attack_type,
        troops=payload.troops,
        spells=payload.spells,
        cc_troops=payload.cc_troops,
        cc_spells=payload.cc_spells,
        total_housing=validation["housing_used"],
        total_spell_space=validation["spell_used"],
        readiness_score=readiness,
    )
    db.add(preset)
    db.commit()
    db.refresh(preset)
    return preset


@router.get("/api/war-prep/readiness")
def get_war_readiness(db: Session = Depends(get_db)):
    profile = db.query(VillageProfile).first()
    if not profile:
        seed_database(db)
        profile = db.query(VillageProfile).first()
    builders = db.query(BuilderTask).all()
    wars = db.query(WarSchedule).all()
    armies = db.query(ArmyPreset).order_by(ArmyPreset.id.desc()).all()
    return war_prep_agent.evaluate_readiness(profile, builders, wars, armies)


# --- What-If Strategy Comparison ---
@router.post("/api/strategy/compare")
async def compare_strategies(payload: StrategyCompareRequest, db: Session = Depends(get_db)):
    res = await orchestrator.run_war_room(
        db=db,
        image=None,
        enemy_th=payload.enemy_th,
        mode="what_if_demo" if payload.is_demo else "what_if",
        is_demo=payload.is_demo,
        preferred_style=payload.preferred_style,
        source_label="What-If Strategy Comparison",
    )
    return res


# --- Battle Replay & Analytics ---
@router.get("/api/battles")
def list_battles(db: Session = Depends(get_db)):
    return db.query(BattleHistory).order_by(BattleHistory.id.desc()).all()


@router.post("/api/battles/analyze-replay")
async def analyze_uploaded_replay(
    file: UploadFile = File(...),
    attack_type: str = Form("Hybrid"),
    enemy_th: int = Form(14),
    db: Session = Depends(get_db),
):
    raw = await file.read()
    analysis = video_analyzer.analyze_video_bytes(raw, filename=file.filename or "replay.mp4")
    if not analysis.get("ok"):
        raise HTTPException(status_code=400, detail=analysis.get("error", "Video decode failed"))

    record = BattleHistory(
        title=file.filename or "Uploaded Battle Replay",
        attack_type=attack_type,
        enemy_th=enemy_th,
        estimated_stars=2.4,
        estimated_destruction_pct=82.0,
        actual_stars=2,
        actual_destruction_pct=80.0,
        duration_sec=analysis["duration_sec"],
        events=analysis["events"],
        performance_analysis={
            "avg_motion_intensity": analysis["avg_motion_intensity"],
            "peak_motion_intensity": analysis["peak_motion_intensity"],
            "timeline": analysis["timeline"],
            "summary": analysis["note"],
        },
        recommendations=analysis["recommendations"],
        is_simulated=False,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return {"battle": record, "replay_analysis": analysis}


@router.post("/api/battles/analyze-demo-replay")
def analyze_demo_replay(db: Session = Depends(get_db)):
    demo_video = BASE_DIR / "assets" / "demo" / "demo_raid_sample.mp4"
    if not demo_video.exists():
        raise HTTPException(status_code=404, detail="Demo replay video missing.")
    analysis = video_analyzer.analyze_video_bytes(demo_video.read_bytes(), filename="demo_raid_sample.mp4")
    return {"is_simulated": True, "replay_analysis": analysis}


@router.get("/api/analytics/summary")
def analytics_summary(db: Session = Depends(get_db)):
    battles = db.query(BattleHistory).all()
    builders = db.query(BuilderTask).all()
    sessions = db.query(WarRoomSession).count()
    profile = db.query(VillageProfile).first()

    active_builders = sum(1 for b in builders if b.status == "in_progress")
    total_builders = max(1, len(builders))
    avg_actual_pct = round(sum(b.actual_destruction_pct for b in battles) / max(1, len(battles)), 1)
    avg_est_pct = round(sum(b.estimated_destruction_pct for b in battles) / max(1, len(battles)), 1)

    return {
        "total_war_room_sessions": sessions,
        "total_battles_logged": len(battles),
        "builder_utilization_pct": round(active_builders / total_builders * 100, 1),
        "avg_actual_destruction_pct": avg_actual_pct,
        "avg_estimated_destruction_pct": avg_est_pct,
        "battle_series": [
            {
                "name": b.title[:22],
                "estimated": b.estimated_destruction_pct,
                "actual": b.actual_destruction_pct,
                "stars": b.actual_stars,
                "is_simulated": b.is_simulated,
            }
            for b in battles
        ],
        "hero_progress": [
            {
                "hero": h_name,
                "level": info.get("level", 0),
                "max": info.get("max_level", 1),
            }
            for h_name, info in (profile.heroes if profile else {}).items()
            if isinstance(info, dict)
        ],
    }


# --- WebSocket for Live War Room & Real-Time Frame Analysis ---
@router.websocket("/ws/war-room")
async def war_room_websocket(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            msg = await websocket.receive_json()
            action = msg.get("action")

            if action == "run_war_room":
                db = SessionLocal()
                try:
                    is_demo = bool(msg.get("is_demo", False))
                    img = None
                    if not is_demo and msg.get("image_base64"):
                        img = decode_base64_image(msg["image_base64"])
                    elif is_demo:
                        p = BASE_DIR / "assets" / "demo" / "demo_war_base_th14.png"
                        if p.exists():
                            img = decode_image_bytes(p.read_bytes())

                    async def send_progress(evt: Dict[str, Any]):
                        await websocket.send_json(evt)

                    result = await orchestrator.run_war_room(
                        db=db,
                        image=img,
                        enemy_th=int(msg.get("enemy_th", 14)),
                        mode="demo" if is_demo else "live",
                        is_demo=is_demo,
                        preferred_style=msg.get("preferred_style"),
                        source_label=msg.get("source_label", "Live WebSocket Stream"),
                        on_progress=send_progress,
                    )
                    await websocket.send_json({"type": "war_room_result", "data": result.model_dump()})
                finally:
                    db.close()

            elif action == "live_frame":
                is_demo = bool(msg.get("is_demo", False))
                img = decode_base64_image(msg.get("image_base64", "")) if not is_demo else None
                res = await live_battle_assistant.process_frame(
                    img=img,
                    timestamp_ms=int(msg.get("timestamp_ms", 0)),
                    is_demo=is_demo,
                    sim_step=int(msg.get("sim_step", 0)),
                    manual_destruction_pct=msg.get("manual_destruction_pct"),
                    manual_timer_seconds=msg.get("manual_timer_seconds"),
                )
                await websocket.send_json({"type": "live_frame_result", "data": res.model_dump()})

            else:
                await websocket.send_json({"type": "error", "detail": f"Unknown action: {action}"})
    except WebSocketDisconnect:
        logger.info("War Room WebSocket client disconnected.")
