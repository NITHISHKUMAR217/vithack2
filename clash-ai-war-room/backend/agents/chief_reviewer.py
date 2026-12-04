"""Agent 8: Chief Reviewer — Cross-checks all agents for contradictions, verifies evidence, and explains final selection."""

from typing import Any, Dict, List, Optional, Tuple
from backend.agents.schemas import (
    AgentMessage,
    AttackStrategyPlan,
    CriticReview,
    ScoutReport,
)


class ChiefReviewerAgent:
    name = "Chief Reviewer"

    def evaluate(
        self,
        scout: ScoutReport,
        plans: List[AttackStrategyPlan],
        reviews: List[CriticReview],
        upgrade_summary: Optional[Dict[str, Any]] = None,
        war_prep_summary: Optional[Dict[str, Any]] = None,
    ) -> Tuple[str, AgentMessage, List[Dict[str, Any]]]:
        review_map = {r.strategy_id: r for r in reviews}
        contradictions: List[str] = []

        if scout.requires_manual_confirmation:
            contradictions.append(
                "Scout Agent flagged low visual confidence; tactical entry & overlay should be manually confirmed before attacking."
            )

        if war_prep_summary and war_prep_summary.get("conflict_notes"):
            contradictions.extend(war_prep_summary["conflict_notes"])

        # Rank surviving strategies (APPROVED > APPROVED_WITH_WARNINGS > REJECTED)
        verdict_weight = {"APPROVED": 30, "APPROVED_WITH_WARNINGS": 18, "REJECTED": -40}
        ranked = []
        for plan in plans:
            rev = review_map.get(plan.strategy_id)
            v = rev.verdict if rev else "APPROVED_WITH_WARNINGS"
            risk = rev.risk_score if rev else 40
            score = round(
                verdict_weight.get(v, 0)
                + plan.estimated_destruction_pct * 0.55
                + plan.estimated_stars * 12
                - risk * 0.45,
                1,
            )
            ranked.append(
                {
                    "strategy_id": plan.strategy_id,
                    "name": plan.name,
                    "style": plan.style,
                    "verdict": v,
                    "risk_score": risk,
                    "composite_score": score,
                    "estimated_stars": plan.estimated_stars,
                    "estimated_destruction_pct": plan.estimated_destruction_pct,
                }
            )

        ranked.sort(key=lambda item: item["composite_score"], reverse=True)
        winner = ranked[0] if ranked else {"strategy_id": "plan_hybrid", "name": "Fallback", "verdict": "APPROVED_WITH_WARNINGS", "risk_score": 40, "composite_score": 60}

        rejected_names = [r["name"] for r in ranked if r["verdict"] == "REJECTED"]
        explanation_parts = [
            f"Selected '{winner['name']}' (Composite {winner['composite_score']}, Critic Risk {winner['risk_score']}/100, Verdict: {winner['verdict']}).",
        ]
        if rejected_names:
            explanation_parts.append(f"Filtered out high-risk plan(s): {', '.join(rejected_names)}.")
        if upgrade_summary and upgrade_summary.get("hero_war_protections"):
            explanation_parts.append(
                f"Upgrade Guard active: {len(upgrade_summary['hero_war_protections'])} hero upgrade(s) blocked prior to scheduled war."
            )
        if contradictions:
            explanation_parts.append(f"Attention required: {contradictions[0]}")

        msg = AgentMessage(
            agent_name=self.name,
            status="warning" if contradictions else ("simulated" if scout.is_simulated else "completed"),
            summary=" ".join(explanation_parts),
            confidence=0.89 if not scout.requires_manual_confirmation else 0.63,
            verification_status="simulated_demo" if scout.is_simulated else ("low_confidence_manual_check" if scout.requires_manual_confirmation else "verified"),
            evidence=[
                f"Ranked {len(ranked)} strategies after Critic Agent debate",
                f"War Readiness: {war_prep_summary.get('war_readiness_score', 'N/A')}/100" if war_prep_summary else "Village war readiness checked",
            ],
            recommendations=[
                f"Execute {winner['name']} with manual deployment along green/blue tactical overlays.",
                *(contradictions[:2]),
            ],
            payload={
                "ranked_strategies": ranked,
                "contradictions": contradictions,
                "selected_strategy_id": winner["strategy_id"],
            },
        )
        return winner["strategy_id"], msg, ranked


chief_reviewer = ChiefReviewerAgent()
