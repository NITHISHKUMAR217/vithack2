from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class DetectionItem(BaseModel):
    id: str
    object_type: str
    label: str
    x: float = Field(ge=0.0, le=1.0, description="Normalized center X [0..1]")
    y: float = Field(ge=0.0, le=1.0, description="Normalized center Y [0..1]")
    radius: float = Field(default=0.06, ge=0.01, le=0.5)
    confidence: float = Field(ge=0.0, le=1.0)
    detection_status: Literal["detected", "low_confidence", "unverified", "simulated_demo"] = "detected"
    threat_level: Literal["critical", "high", "medium", "low", "info"] = "medium"


class OverlayMarker(BaseModel):
    id: str
    category: Literal[
        "deployment",     # GREEN
        "route",          # BLUE
        "danger",         # RED
        "spell",          # YELLOW
        "hero_ability",   # PURPLE
        "sequence",       # NUMBERED
    ]
    label: str
    x: float = Field(ge=0.0, le=1.0)
    y: float = Field(ge=0.0, le=1.0)
    x2: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    y2: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    radius: float = Field(default=0.055, ge=0.01, le=0.4)
    step_number: Optional[int] = None
    agent_source: str = "Battle Tactician"
    strategy_id: str = "plan_a"
    confidence: float = Field(default=0.82, ge=0.0, le=1.0)
    notes: str = ""


class AgentMessage(BaseModel):
    agent_name: str
    status: Literal["completed", "warning", "rejected", "needs_confirmation", "simulated"] = "completed"
    summary: str
    confidence: float = Field(ge=0.0, le=1.0)
    verification_status: Literal["verified", "pending_review", "rejected", "low_confidence_manual_check", "simulated_demo"] = "verified"
    evidence: List[str] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    payload: Dict[str, Any] = Field(default_factory=dict)


class ScoutReport(BaseModel):
    estimated_th: int = 14
    is_simulated: bool = False
    requires_manual_confirmation: bool = False
    detections: List[DetectionItem] = Field(default_factory=list)
    cc_threat_zone: Optional[Dict[str, float]] = None
    entry_points: List[Dict[str, Any]] = Field(default_factory=list)
    weak_compartments: List[str] = Field(default_factory=list)
    pathing_challenges: List[str] = Field(default_factory=list)
    cv_metrics: Dict[str, Any] = Field(default_factory=dict)


class AttackStrategyPlan(BaseModel):
    strategy_id: str
    name: str
    style: Literal["Ground", "Air", "Hybrid"]
    army_composition: Dict[str, int] = Field(default_factory=dict)
    spells: Dict[str, int] = Field(default_factory=dict)
    cc_reinforcement: str = ""
    entry_point: str = ""
    funnel_plan: str = ""
    deployment_order: List[str] = Field(default_factory=list)
    spell_timings: List[str] = Field(default_factory=list)
    hero_abilities: List[str] = Field(default_factory=list)
    estimated_stars: float = 2.6
    estimated_destruction_pct: float = 85.0
    is_estimate: bool = True
    overlay_markers: List[OverlayMarker] = Field(default_factory=list)


class CriticReview(BaseModel):
    strategy_id: str
    strategy_name: str
    verdict: Literal["APPROVED", "APPROVED_WITH_WARNINGS", "REJECTED"]
    risk_score: int = Field(ge=0, le=100)
    trap_zone_risks: List[str] = Field(default_factory=list)
    pathing_risks: List[str] = Field(default_factory=list)
    defensive_coverage_risks: List[str] = Field(default_factory=list)
    concentration_risks: List[str] = Field(default_factory=list)
    unsupported_assumptions: List[str] = Field(default_factory=list)
    required_revisions: List[str] = Field(default_factory=list)


class WarRoomAnalysisResponse(BaseModel):
    session_id: Optional[int] = None
    mode: str
    is_simulated: bool = False
    scout_report: ScoutReport
    strategies: List[AttackStrategyPlan]
    critic_reviews: List[CriticReview]
    selected_strategy_id: str
    chief_reviewer: AgentMessage
    agent_messages: List[AgentMessage]
    overlay_markers: List[OverlayMarker]
    disclaimer: str = "Recommendation-only tactical companion. Player retains full manual control."


class LiveFrameAnalysisResponse(BaseModel):
    frame_timestamp_ms: int
    is_simulated: bool = False
    destruction_pct: Optional[float] = None
    battle_timer_seconds: Optional[int] = None
    hud_confidence: float = 0.0
    requires_manual_confirmation: bool = False
    detected_events: List[str] = Field(default_factory=list)
    tactical_alerts: List[str] = Field(default_factory=list)
    detections: List[DetectionItem] = Field(default_factory=list)
    overlay_markers: List[OverlayMarker] = Field(default_factory=list)
    live_assistant_report: AgentMessage
