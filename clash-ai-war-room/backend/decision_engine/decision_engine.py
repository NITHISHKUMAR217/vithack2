"""Decision Engine — Finalizes winning strategy blueprint and normalizes tactical overlay markers."""

from typing import List
from backend.agents.schemas import AttackStrategyPlan, OverlayMarker


class DecisionEngine:
    def select_blueprint(
        self,
        strategies: List[AttackStrategyPlan],
        selected_strategy_id: str,
    ) -> List[OverlayMarker]:
        chosen = next((s for s in strategies if s.strategy_id == selected_strategy_id), None)
        if chosen is None and strategies:
            chosen = strategies[0]
        if chosen is None:
            return []

        # Ensure all coordinates are cleanly clamped in [0.02, 0.98]
        normalized: List[OverlayMarker] = []
        for m in chosen.overlay_markers:
            normalized.append(
                m.model_copy(
                    update={
                        "x": round(min(max(m.x, 0.02), 0.98), 4),
                        "y": round(min(max(m.y, 0.02), 0.98), 4),
                        "x2": round(min(max(m.x2, 0.02), 0.98), 4) if m.x2 is not None else None,
                        "y2": round(min(max(m.y2, 0.02), 0.98), 4) if m.y2 is not None else None,
                    }
                )
            )
        return normalized


decision_engine = DecisionEngine()
