"""Agent 4: Live Battle Assistant — Processes live stream frames for real-time callouts and HUD telemetry."""

from typing import Optional
import numpy as np

from backend.agents.schemas import (
    AgentMessage,
    LiveFrameAnalysisResponse,
    OverlayMarker,
)
from backend.vision.frame_processor import frame_processor


class LiveBattleAssistantAgent:
    name = "Live Battle Assistant"

    async def process_frame(
        self,
        img: Optional[np.ndarray],
        timestamp_ms: int,
        is_demo: bool = False,
        manual_destruction_pct: Optional[float] = None,
        manual_timer_seconds: Optional[int] = None,
        sim_step: int = 0,
    ) -> LiveFrameAnalysisResponse:
        if is_demo:
            return self._simulated_frame(timestamp_ms, sim_step)

        if img is None:
            report = AgentMessage(
                agent_name=self.name,
                status="needs_confirmation",
                summary="No live video frame received. Connect screen capture or upload a frame.",
                confidence=0.0,
                verification_status="low_confidence_manual_check",
                recommendations=["Click 'Connect Live Screen' or 'OBS Virtual Camera' to begin streaming."],
            )
            return LiveFrameAnalysisResponse(
                frame_timestamp_ms=timestamp_ms,
                is_simulated=False,
                hud_confidence=0.0,
                requires_manual_confirmation=True,
                live_assistant_report=report,
            )

        detections, cv_metrics = frame_processor.analyze_base_image(img)
        hud = frame_processor.inspect_live_hud(img)

        low_conf = hud["requires_manual_confirmation"]
        events = []
        alerts = []

        if hud["troop_bar_active"]:
            events.append("Active troop bar detected at bottom HUD.")
            alerts.append("Keep funnel intact before releasing core spell reserve.")
        else:
            events.append("Low troop-bar saturation (Scout/Prep phase or post-deployment).")

        if low_conf and manual_destruction_pct is None:
            alerts.append(
                "HUD destruction % / battle timer confidence is below threshold — confirm battle progress manually or enter HUD check."
            )

        if manual_destruction_pct is not None and manual_destruction_pct >= 45.0:
            alerts.append("Approaching 50% milestone — reserve Freeze/Warden ability for Town Hall Giga activation.")

        markers = [
            OverlayMarker(
                id=f"live_det_{i}",
                category="danger" if d.threat_level in ("critical", "high") else "deployment",
                label=d.label,
                x=d.x,
                y=d.y,
                radius=d.radius,
                agent_source=self.name,
                confidence=d.confidence,
            )
            for i, d in enumerate(detections[:6])
        ]

        report = AgentMessage(
            agent_name=self.name,
            status="needs_confirmation" if low_conf else "completed",
            summary=(
                f"Processed live frame ({cv_metrics.get('resolution', '?')}). "
                f"HUD confidence {hud['hud_confidence']:.2f}. "
                + ("Manual HUD confirmation requested." if low_conf else "Live tracking active.")
            ),
            confidence=hud["hud_confidence"],
            verification_status="low_confidence_manual_check" if low_conf else "verified",
            evidence=events,
            recommendations=alerts or ["Maintain deployment rhythm along blue tactical route."],
            payload={"hud": hud, "cv_metrics": cv_metrics},
        )

        return LiveFrameAnalysisResponse(
            frame_timestamp_ms=timestamp_ms,
            is_simulated=False,
            destruction_pct=manual_destruction_pct,
            battle_timer_seconds=manual_timer_seconds,
            hud_confidence=hud["hud_confidence"],
            requires_manual_confirmation=low_conf,
            detected_events=events,
            tactical_alerts=alerts,
            detections=detections,
            overlay_markers=markers,
            live_assistant_report=report,
        )

    def _simulated_frame(self, timestamp_ms: int, sim_step: int) -> LiveFrameAnalysisResponse:
        phase = sim_step % 5
        pct_map = [0.0, 22.0, 48.0, 74.0, 93.0]
        timer_map = [178, 145, 110, 68, 28]
        event_map = [
            "SIMULATED DEMO: Queen Charge + Coco-Loon opening at 7 o'clock",
            "SIMULATED DEMO: Enemy Clan Castle lured — Poison + Rage deployed",
            "SIMULATED DEMO: King + Siege Barracks funnel cleared; Hybrid pack entering core",
            "SIMULATED DEMO: Grand Warden Eternal Tome triggered over Scattershot & TH14",
            "SIMULATED DEMO: Royal Champion cleanup sweeping back-end defenses",
        ]
        alert_map = [
            "Deploy Super Wall Breaker now to open South-West compartment.",
            "Drop Rage + Poison over Queen vs CC troops.",
            "Release Miners & Hogs between 5 and 7 o'clock.",
            "Trigger Eternal Tome + Heal inside Town Hall Giga Poison.",
            "Deploy final Freeze on Single Inferno if RC drops below 40% HP.",
        ]

        markers = [
            OverlayMarker(
                id="sim_live_1",
                category="deployment" if phase < 3 else "hero_ability",
                label=alert_map[phase],
                x=0.28 + phase * 0.08,
                y=0.72 - phase * 0.06,
                radius=0.06,
                step_number=phase + 1,
                agent_source=self.name,
                confidence=0.95,
            ),
            OverlayMarker(
                id="sim_live_spell",
                category="spell",
                label="Recommended Spell Window",
                x=0.50,
                y=0.47,
                radius=0.07,
                agent_source=self.name,
                confidence=0.92,
            ),
        ]

        report = AgentMessage(
            agent_name=self.name,
            status="simulated",
            summary=f"[SIMULATED DEMO STREAM] {event_map[phase]}",
            confidence=0.95,
            verification_status="simulated_demo",
            evidence=[f"Demo phase {phase + 1}/5", f"Simulated destruction: {pct_map[phase]}%"],
            recommendations=[alert_map[phase]],
        )

        return LiveFrameAnalysisResponse(
            frame_timestamp_ms=timestamp_ms,
            is_simulated=True,
            destruction_pct=pct_map[phase],
            battle_timer_seconds=timer_map[phase],
            hud_confidence=0.95,
            requires_manual_confirmation=False,
            detected_events=[event_map[phase]],
            tactical_alerts=[alert_map[phase]],
            detections=[],
            overlay_markers=markers,
            live_assistant_report=report,
        )


live_battle_assistant = LiveBattleAssistantAgent()
