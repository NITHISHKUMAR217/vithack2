"""Agent 1: Scout Agent — Detects enemy defensive structures, coverage, CC zone, and entry points."""

from typing import Any, Dict, List, Optional, Tuple
import numpy as np

from backend.agents.llm_client import llm_client
from backend.agents.schemas import AgentMessage, DetectionItem, ScoutReport
from backend.vision.frame_processor import encode_image_base64, frame_processor


class ScoutAgent:
    name = "Scout Agent"

    async def analyze(
        self,
        image: Optional[np.ndarray] = None,
        enemy_th: int = 14,
        is_demo: bool = False,
        manual_notes: str = "",
    ) -> Tuple[ScoutReport, AgentMessage]:
        detections: List[DetectionItem] = []
        cv_metrics: Dict[str, Any] = {}

        if is_demo:
            detections, cv_metrics = self._demo_detections(enemy_th)
        elif image is not None:
            detections, cv_metrics = frame_processor.analyze_base_image(image)
            # Optional Vision LLM refinement when configured
            if llm_client.is_available:
                b64 = encode_image_base64(image)
                llm_out = await llm_client.chat_json(
                    system_prompt=(
                        "You are the Scout Agent for Clash of Clans AI War Room. "
                        "Inspect the screenshot and list ONLY defenses you clearly observe with normalized x,y in [0,1]. "
                        "Never fabricate unseen buildings. Return JSON with keys: estimated_th (int), "
                        "detections (list of {object_type, label, x, y, confidence, threat_level}), "
                        "weak_compartments (list of str), pathing_challenges (list of str)."
                    ),
                    user_prompt=f"Analyze this enemy base (hint TH{enemy_th}). Notes: {manual_notes}",
                    image_base64=b64,
                )
                if llm_out and isinstance(llm_out.get("detections"), list) and llm_out["detections"]:
                    parsed: List[DetectionItem] = []
                    for idx, d in enumerate(llm_out["detections"][:16]):
                        try:
                            parsed.append(
                                DetectionItem(
                                    id=f"vlm_{idx+1}",
                                    object_type=str(d.get("object_type", "Defense")),
                                    label=str(d.get("label", d.get("object_type", "Defense"))),
                                    x=float(min(max(d.get("x", 0.5), 0.02), 0.98)),
                                    y=float(min(max(d.get("y", 0.5), 0.02), 0.98)),
                                    radius=0.05,
                                    confidence=float(min(max(d.get("confidence", 0.72), 0.1), 0.99)),
                                    detection_status="detected" if float(d.get("confidence", 0.7)) >= 0.55 else "low_confidence",
                                    threat_level=d.get("threat_level", "high") if d.get("threat_level") in ("critical", "high", "medium", "low", "info") else "high",
                                )
                            )
                        except Exception:
                            continue
                    if parsed:
                        detections = parsed
                        cv_metrics["vision_backend"] = "vision_llm+opencv"
        else:
            # No image supplied — honest unverified report
            detections = [
                DetectionItem(
                    id="unverified_core",
                    object_type="Unverified Base",
                    label="No Screenshot Provided — Upload or Connect Screen",
                    x=0.5,
                    y=0.5,
                    radius=0.1,
                    confidence=0.15,
                    detection_status="unverified",
                    threat_level="info",
                )
            ]
            cv_metrics = {"vision_backend": "none"}

        low_conf = all(d.detection_status in ("low_confidence", "unverified") for d in detections)
        quads = cv_metrics.get("quadrant_complexity", {})
        sorted_quads = sorted(quads.items(), key=lambda kv: kv[1]) if quads else []

        entry_points = self._derive_entry_points(detections, sorted_quads)
        weak_compartments = self._derive_weak_compartments(detections, sorted_quads, is_demo)
        pathing_challenges = self._derive_pathing_challenges(detections, cv_metrics)

        # Estimate Clan Castle trigger radius centered near Town Hall / core cluster
        core_det = next((d for d in detections if "Town Hall" in d.object_type or "Core" in d.object_type), detections[0])
        cc_zone = {
            "x": round(min(max(core_det.x + 0.03, 0.2), 0.8), 3),
            "y": round(min(max(core_det.y - 0.03, 0.2), 0.8), 3),
            "radius": 0.18,
        }

        report = ScoutReport(
            estimated_th=enemy_th,
            is_simulated=is_demo,
            requires_manual_confirmation=low_conf and not is_demo,
            detections=detections,
            cc_threat_zone=cc_zone,
            entry_points=entry_points,
            weak_compartments=weak_compartments,
            pathing_challenges=pathing_challenges,
            cv_metrics=cv_metrics,
        )

        high_threats = [d.label for d in detections if d.threat_level in ("critical", "high")]
        summary = (
            f"{'[SIMULATED DEMO] ' if is_demo else ''}"
            f"Mapped {len(detections)} base structures/clusters (TH{enemy_th} profile). "
            f"Top entry candidate: {entry_points[0]['clock_face']} ({entry_points[0]['rationale']})."
        )
        if report.requires_manual_confirmation:
            summary += " Low visual confidence detected — manual confirmation advised."

        msg = AgentMessage(
            agent_name=self.name,
            status="simulated" if is_demo else ("needs_confirmation" if report.requires_manual_confirmation else "completed"),
            summary=summary,
            confidence=round(sum(d.confidence for d in detections) / max(len(detections), 1), 2),
            verification_status="simulated_demo" if is_demo else ("low_confidence_manual_check" if report.requires_manual_confirmation else "verified"),
            evidence=high_threats[:6] or ["Structural contour & quadrant complexity scan"],
            recommendations=[
                f"Primary entry: {entry_points[0]['clock_face']}",
                f"Watch CC trigger zone around ({cc_zone['x']:.2f}, {cc_zone['y']:.2f})",
            ],
            payload=report.model_dump(),
        )
        return report, msg

    def _derive_entry_points(self, detections: List[DetectionItem], sorted_quads: List[Tuple[str, float]]) -> List[Dict[str, Any]]:
        if sorted_quads:
            weakest_q, _ = sorted_quads[0]
            second_q, _ = sorted_quads[1] if len(sorted_quads) > 1 else sorted_quads[0]
            map_coords = {
                "NW (10-12 o'clock)": (0.24, 0.24, "11 o'clock"),
                "NE (12-3 o'clock)": (0.76, 0.24, "2 o'clock"),
                "SW (6-9 o'clock)": (0.24, 0.76, "7 o'clock"),
                "SE (3-6 o'clock)": (0.76, 0.76, "5 o'clock"),
            }
            p1 = map_coords.get(weakest_q, (0.25, 0.75, "7 o'clock"))
            p2 = map_coords.get(second_q, (0.75, 0.75, "5 o'clock"))
            return [
                {
                    "clock_face": p1[2],
                    "x": p1[0],
                    "y": p1[1],
                    "rationale": f"Lowest wall/compartment density in {weakest_q}",
                },
                {
                    "clock_face": p2[2],
                    "x": p2[0],
                    "y": p2[1],
                    "rationale": f"Secondary funnel flank via {second_q}",
                },
            ]
        return [
            {"clock_face": "6 o'clock", "x": 0.42, "y": 0.80, "rationale": "Direct approach toward core & Town Hall"},
            {"clock_face": "3 o'clock", "x": 0.78, "y": 0.48, "rationale": "Flank clear away from multi-target splash cluster"},
        ]

    def _derive_weak_compartments(
        self, detections: List[DetectionItem], sorted_quads: List[Tuple[str, float]], is_demo: bool
    ) -> List[str]:
        if is_demo:
            return [
                "South-West Air Defense & Wizard Tower compartment has wide wall spacing (vulnerable to Queen Charge / Super Wall Breaker).",
                "North-East Scattershot sits within 5 tiles of outer trash ring, allowing early Flame Flinger or Balloon snip.",
            ]
        if sorted_quads:
            return [
                f"{sorted_quads[0][0]} exhibits lower edge complexity, indicating looser wall compartments.",
                "Outer perimeter structures create clean funneling anchors if cleared before main deployment.",
            ]
        return ["Upload full-base war view for deeper compartment segmentation."]

    def _derive_pathing_challenges(self, detections: List[DetectionItem], cv_metrics: Dict[str, Any]) -> List[str]:
        challenges = []
        if len(detections) >= 4:
            challenges.append("Multiple overlapping high-threat defense clusters create cross-fire corridors near core.")
        edge_d = cv_metrics.get("wall_edge_density", 0.0)
        if edge_d > 0.14:
            challenges.append("High wall compartment density detected — Super Wall Breakers or Jump/Earthquake needed to prevent troop ring-pathing.")
        else:
            challenges.append("Moderate compartment spacing — maintain tight flank funnel so troops don't drift outside core.")
        return challenges

    def _demo_detections(self, enemy_th: int) -> Tuple[List[DetectionItem], Dict[str, Any]]:
        dets = [
            DetectionItem(id="demo_th", object_type="Town Hall", label=f"Town Hall {enemy_th} (Giga Inferno)", x=0.50, y=0.45, radius=0.065, confidence=0.96, detection_status="simulated_demo", threat_level="critical"),
            DetectionItem(id="demo_ea", object_type="Eagle Artillery", label="Eagle Artillery", x=0.50, y=0.64, radius=0.055, confidence=0.93, detection_status="simulated_demo", threat_level="critical"),
            DetectionItem(id="demo_sc1", object_type="Scattershot", label="Scattershot West", x=0.35, y=0.43, radius=0.05, confidence=0.91, detection_status="simulated_demo", threat_level="high"),
            DetectionItem(id="demo_sc2", object_type="Scattershot", label="Scattershot East", x=0.65, y=0.43, radius=0.05, confidence=0.90, detection_status="simulated_demo", threat_level="high"),
            DetectionItem(id="demo_inf1", object_type="Inferno Tower", label="Multi Inferno North-West", x=0.38, y=0.30, radius=0.045, confidence=0.89, detection_status="simulated_demo", threat_level="high"),
            DetectionItem(id="demo_inf2", object_type="Inferno Tower", label="Single Inferno South-East", x=0.63, y=0.60, radius=0.045, confidence=0.88, detection_status="simulated_demo", threat_level="high"),
            DetectionItem(id="demo_ad1", object_type="Air Defense", label="Air Defense SW", x=0.33, y=0.63, radius=0.04, confidence=0.87, detection_status="simulated_demo", threat_level="medium"),
            DetectionItem(id="demo_ad2", object_type="Air Defense", label="Air Defense NE", x=0.67, y=0.29, radius=0.04, confidence=0.86, detection_status="simulated_demo", threat_level="medium"),
            DetectionItem(id="demo_xb1", object_type="X-Bow", label="X-Bow Core North", x=0.50, y=0.31, radius=0.04, confidence=0.85, detection_status="simulated_demo", threat_level="medium"),
            DetectionItem(id="demo_cc", object_type="Clan Castle", label="Clan Castle", x=0.50, y=0.54, radius=0.045, confidence=0.92, detection_status="simulated_demo", threat_level="high"),
        ]
        metrics = {
            "resolution": "1280x720",
            "grass_border_ratio": 0.24,
            "wall_edge_density": 0.165,
            "quadrant_complexity": {
                "SW (6-9 o'clock)": 0.128,
                "SE (3-6 o'clock)": 0.149,
                "NW (10-12 o'clock)": 0.172,
                "NE (12-3 o'clock)": 0.181,
            },
            "vision_backend": "simulated_demo_dataset",
        }
        return dets, metrics


scout_agent = ScoutAgent()
