export type NavTab =
  | "command-center"
  | "live-battle"
  | "ai-war-room"
  | "attack-strategy"
  | "defense-architect"
  | "upgrade-intelligence"
  | "army-builder"
  | "war-preparation"
  | "battle-replay"
  | "analytics"
  | "settings";

export interface DetectionItem {
  id: string;
  object_type: string;
  label: string;
  x: number;
  y: number;
  radius: number;
  confidence: number;
  detection_status: "detected" | "low_confidence" | "unverified" | "simulated_demo";
  threat_level: "critical" | "high" | "medium" | "low" | "info";
}

export type OverlayCategory =
  | "deployment"
  | "route"
  | "danger"
  | "spell"
  | "hero_ability"
  | "sequence";

export interface OverlayMarker {
  id: string;
  category: OverlayCategory;
  label: string;
  x: number;
  y: number;
  x2?: number | null;
  y2?: number | null;
  radius: number;
  step_number?: number | null;
  agent_source: string;
  strategy_id: string;
  confidence: number;
  notes: string;
}

export interface AgentMessage {
  agent_name: string;
  status: "completed" | "warning" | "rejected" | "needs_confirmation" | "simulated";
  summary: string;
  confidence: number;
  verification_status: string;
  evidence: string[];
  recommendations: string[];
  payload?: Record<string, any>;
}

export interface ScoutReport {
  estimated_th: number;
  is_simulated: boolean;
  requires_manual_confirmation: boolean;
  detections: DetectionItem[];
  cc_threat_zone?: { x: number; y: number; radius: number } | null;
  entry_points: Array<{ clock_face: string; x: number; y: number; rationale: string }>;
  weak_compartments: string[];
  pathing_challenges: string[];
  cv_metrics: Record<string, any>;
}

export interface AttackStrategyPlan {
  strategy_id: string;
  name: string;
  style: "Ground" | "Air" | "Hybrid";
  army_composition: Record<string, number>;
  spells: Record<string, number>;
  cc_reinforcement: string;
  entry_point: string;
  funnel_plan: string;
  deployment_order: string[];
  spell_timings: string[];
  hero_abilities: string[];
  estimated_stars: number;
  estimated_destruction_pct: number;
  is_estimate: boolean;
  overlay_markers: OverlayMarker[];
}

export interface CriticReview {
  strategy_id: string;
  strategy_name: string;
  verdict: "APPROVED" | "APPROVED_WITH_WARNINGS" | "REJECTED";
  risk_score: number;
  trap_zone_risks: string[];
  pathing_risks: string[];
  defensive_coverage_risks: string[];
  concentration_risks: string[];
  unsupported_assumptions: string[];
  required_revisions: string[];
}

export interface WarRoomAnalysisResponse {
  session_id?: number;
  mode: string;
  is_simulated: boolean;
  scout_report: ScoutReport;
  strategies: AttackStrategyPlan[];
  critic_reviews: CriticReview[];
  selected_strategy_id: string;
  chief_reviewer: AgentMessage;
  agent_messages: AgentMessage[];
  overlay_markers: OverlayMarker[];
  disclaimer: string;
}

export interface LiveFrameAnalysisResponse {
  frame_timestamp_ms: number;
  is_simulated: boolean;
  destruction_pct?: number | null;
  battle_timer_seconds?: number | null;
  hud_confidence: number;
  requires_manual_confirmation: boolean;
  detected_events: string[];
  tactical_alerts: string[];
  detections: DetectionItem[];
  overlay_markers: OverlayMarker[];
  live_assistant_report: AgentMessage;
}

export interface VillageProfile {
  id: number;
  player_tag: string;
  player_name: string;
  town_hall: number;
  laboratory_level: number;
  blacksmith_level: number;
  clan_castle_capacity: number;
  army_camp_capacity: number;
  spell_capacity: number;
  builder_count: number;
  gold: number;
  elixir: number;
  dark_elixir: number;
  max_gold: number;
  max_elixir: number;
  max_dark_elixir: number;
  heroes: Record<string, { level: number; max_level: number; upgrading: boolean; hours_remaining: number }>;
  troops: Record<string, number>;
  spells: Record<string, number>;
  buildings: Record<string, { level: number; max_for_th: number; count: number }>;
  magic_items: Record<string, number>;
  lab_current_research: { status: string; troop_or_spell: string | null; hours_remaining: number };
  confirmed_by_user: boolean;
}

export interface BuilderTask {
  id: number;
  builder_slot: number;
  target_name: string;
  category: string;
  current_level: number;
  target_level: number;
  resource_type: string;
  cost: number;
  hours_remaining: number;
  status: string;
}

export interface WarSchedule {
  id: number;
  war_name: string;
  war_type: string;
  hours_until_start: number;
  duration_hours: number;
  required_heroes: string[];
  status: string;
  notes: string;
}

export interface ArmyPreset {
  id: number;
  name: string;
  town_hall: number;
  attack_type: string;
  troops: Record<string, number>;
  spells: Record<string, number>;
  cc_troops: Record<string, number>;
  cc_spells: Record<string, number>;
  total_housing: number;
  total_spell_space: number;
  readiness_score: number;
}
