"""Agent 3: Critic Agent — Audits proposed attack plans for traps, pathing, concentration, and unsupported assumptions."""

from typing import Dict, List, Optional, Tuple
from backend.agents.llm_client import llm_client
from backend.agents.schemas import (
    AgentMessage,
    AttackStrategyPlan,
    CriticReview,
    ScoutReport,
)


class CriticAgent:
    name = "Critic Agent"

    async def review_strategies(
        self,
        plans: List[AttackStrategyPlan],
        scout: ScoutReport,
        hero_status: Optional[Dict[str, Dict]] = None,
    ) -> Tuple[List[CriticReview], AgentMessage]:
        reviews: List[CriticReview] = []
        upgrading_heroes = [
            h for h, info in (hero_status or {}).items() if isinstance(info, dict) and info.get("upgrading")
        ]

        for plan in plans:
            trap_risks: List[str] = []
            pathing_risks: List[str] = []
            coverage_risks: List[str] = []
            concentration_risks: List[str] = []
            unsupported: List[str] = []
            revisions: List[str] = []
            risk_score = 22

            if scout.requires_manual_confirmation:
                unsupported.append(
                    "Scout detection confidence is low; exact Inferno mode (Single vs Multi) and Air Sweeper facing are unverified."
                )
                risk_score += 24
                revisions.append("Confirm Town Hall & Inferno Tower modes visually before locking spell timing.")

            if upgrading_heroes:
                unsupported.append(
                    f"Plan assumes full Hero roster, but {', '.join(upgrading_heroes)} marked as currently upgrading."
                )
                risk_score += 28
                revisions.append(f"Adjust funnel or use Hero Potion / Book before attacking without {', '.join(upgrading_heroes)}.")

            if plan.style == "Hybrid":
                trap_risks.append("Potential Double Giant Bomb or Spring Trap corridor between outer AD and core Scattershot.")
                trap_risks.append("Seeking Air Mines along QC entry perimeter could snipe Healers early.")
                pathing_risks.append("If King/Barracks flank stalls early, Miners & Hogs will split outside Town Hall ring.")
                coverage_risks.append("Overlapping Scattershot + Giga Poison splash threatens Hogs unless Warden Tome is timed cleanly.")
                revisions.append("Lead Queen Charge with 1-2 Balloons (coco-loons) to absorb Seeking Air Mines.")
                risk_score += 14

            elif plan.style == "Air":
                trap_risks.append("Tornado Trap near Town Hall core can stall Battle Blimp short of clone landing zone.")
                trap_risks.append("Black Seeking Air Mines clustered near Air Defenses endanger Dragon Riders.")
                coverage_risks.append("Unchecked Air Sweeper facing entry vector can push Dragons into Giga Inferno damage.")
                concentration_risks.append("Clumped Dragons under Multi-Inferno + Scattershot splash lose HP rapidly without early Freeze.")
                revisions.append("Use Grand Warden Tome strictly to protect Blimp until inside Town Hall aura or send Lava Hound tank.")
                risk_score += 22

            elif plan.style == "Ground":
                trap_risks.append("Tornado Trap + Hidden Tesla farm in core gap can stall Log Launcher before reaching Town Hall.")
                pathing_risks.append("Wide ring compartments risk side-drifting Titans/Yetis away from center.")
                concentration_risks.append("Heavy melee pack bunched inside Jump/core takes amplified Scattershot + Eagle splash.")
                revisions.append("Widen flank cut by 15 seconds with Baby Dragon/Wizard before dropping Log Launcher.")
                risk_score += 26

            # Determine verdict — Critic can REJECT plans with high unmitigated risk
            if risk_score >= 62 or (plan.style == "Ground" and len(scout.detections) >= 8 and risk_score >= 48):
                verdict = "REJECTED"
            elif risk_score >= 34:
                verdict = "APPROVED_WITH_WARNINGS"
            else:
                verdict = "APPROVED"

            reviews.append(
                CriticReview(
                    strategy_id=plan.strategy_id,
                    strategy_name=plan.name,
                    verdict=verdict,  # type: ignore[arg-type]
                    risk_score=min(98, risk_score),
                    trap_zone_risks=trap_risks,
                    pathing_risks=pathing_risks,
                    defensive_coverage_risks=coverage_risks,
                    concentration_risks=concentration_risks,
                    unsupported_assumptions=unsupported,
                    required_revisions=revisions,
                )
            )

        # Optional LLM adversarial critique enrichment
        if llm_client.is_available and reviews:
            llm_crit = await llm_client.chat_json(
                system_prompt=(
                    "You are the Critic Agent in Clash of Clans AI War Room. "
                    "Briefly highlight the #1 trap or pathing flaw in the primary plan. Return JSON: {top_warning: str}."
                ),
                user_prompt=f"Primary plan: {plans[0].name}, Enemy TH{scout.estimated_th}, Reviews: {[r.verdict for r in reviews]}",
            )
            if llm_crit and isinstance(llm_crit.get("top_warning"), str):
                reviews[0].trap_zone_risks.append(llm_crit["top_warning"])

        rejected_count = sum(1 for r in reviews if r.verdict == "REJECTED")
        warn_count = sum(1 for r in reviews if r.verdict == "APPROVED_WITH_WARNINGS")

        summary = (
            f"Audited {len(reviews)} strategies: {rejected_count} REJECTED, "
            f"{warn_count} approved with tactical warnings. "
            f"Lowest risk plan: {min(reviews, key=lambda r: r.risk_score).strategy_name} "
            f"(risk {min(reviews, key=lambda r: r.risk_score).risk_score}/100)."
        )

        msg = AgentMessage(
            agent_name=self.name,
            status="rejected" if rejected_count > 0 else ("warning" if warn_count > 0 else "completed"),
            summary=summary,
            confidence=0.88 if not scout.requires_manual_confirmation else 0.72,
            verification_status="rejected" if rejected_count == len(reviews) else "verified",
            evidence=[
                f"{r.strategy_name}: {r.verdict} (Risk {r.risk_score}/100)" for r in reviews
            ],
            recommendations=[r.required_revisions[0] for r in reviews if r.required_revisions][:3],
            payload={"reviews": [r.model_dump() for r in reviews]},
        )
        return reviews, msg


critic_agent = CriticAgent()
