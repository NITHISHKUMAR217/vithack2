"""Central AI Orchestrator — Coordinates all 8 agents, debate/revision loop, and WebSocket event streaming."""

from typing import Any, Awaitable, Callable, Dict, List, Optional
import numpy as np
from sqlalchemy.orm import Session

from backend.agents.battle_tactician import battle_tactician
from backend.agents.chief_reviewer import chief_reviewer
from backend.agents.critic_agent import critic_agent
from backend.agents.schemas import AgentMessage, WarRoomAnalysisResponse
from backend.agents.scout_agent import scout_agent
from backend.agents.upgrade_economy_agent import upgrade_economy_agent
from backend.agents.war_prep_agent import war_prep_agent
from backend.database.models import (
    ArmyPreset,
    BuilderTask,
    VillageProfile,
    WarRoomSession,
    WarSchedule,
)
from backend.decision_engine.decision_engine import decision_engine

ProgressCallback = Optional[Callable[[Dict[str, Any]], Awaitable[None]]]


class WarRoomOrchestrator:
    async def run_war_room(
        self,
        db: Session,
        image: Optional[np.ndarray] = None,
        enemy_th: int = 14,
        mode: str = "screenshot",
        is_demo: bool = False,
        preferred_style: Optional[str] = None,
        source_label: str = "Enemy War Base",
        on_progress: ProgressCallback = None,
    ) -> WarRoomAnalysisResponse:
        profile = db.query(VillageProfile).first()
        builders = db.query(BuilderTask).all()
        wars = db.query(WarSchedule).all()
        armies = db.query(ArmyPreset).all()

        player_th = profile.town_hall if profile else 14
        troop_levels = profile.troops if profile else None
        spell_levels = profile.spells if profile else None
        hero_status = profile.heroes if profile else None

        agent_messages: List[AgentMessage] = []

        async def emit(step: int, agent: str, status: str, detail: str):
            if on_progress:
                await on_progress(
                    {
                        "type": "agent_step",
                        "step": step,
                        "agent": agent,
                        "status": status,
                        "detail": detail,
                    }
                )

        # Step 1: Scout Agent
        await emit(1, "Scout Agent", "running", "Scanning base structures, defensive coverage, and entry angles...")
        scout_report, scout_msg = await scout_agent.analyze(
            image=image, enemy_th=enemy_th, is_demo=is_demo
        )
        agent_messages.append(scout_msg)
        await emit(1, "Scout Agent", scout_msg.status, scout_msg.summary)

        # Step 2: Battle Tactician
        await emit(2, "Battle Tactician", "running", "Formulating multi-style attack plans & deployment vectors...")
        strategies, tactician_msg = await battle_tactician.generate_strategies(
            scout=scout_report,
            player_th=player_th,
            troop_levels=troop_levels,
            spell_levels=spell_levels,
            preferred_style=preferred_style,
        )
        agent_messages.append(tactician_msg)
        await emit(2, "Battle Tactician", tactician_msg.status, tactician_msg.summary)

        # Step 3: Critic Agent
        await emit(3, "Critic Agent", "running", "Auditing trap zones, pathing risks, and hero assumptions...")
        critic_reviews, critic_msg = await critic_agent.review_strategies(
            plans=strategies,
            scout=scout_report,
            hero_status=hero_status,
        )
        agent_messages.append(critic_msg)
        await emit(3, "Critic Agent", critic_msg.status, critic_msg.summary)

        # Step 4: Battle Tactician Revision (if Critic flagged or rejected any plan)
        if any(r.verdict in ("REJECTED", "APPROVED_WITH_WARNINGS") for r in critic_reviews):
            await emit(4, "Battle Tactician (Revision)", "running", "Revising strategies for Critic trap & pathing objections...")
            strategies, revision_msg = await battle_tactician.revise_strategies(
                plans=strategies, reviews=critic_reviews, scout=scout_report
            )
            agent_messages.append(revision_msg)
            await emit(4, "Battle Tactician (Revision)", revision_msg.status, revision_msg.summary)

        # Step 5: Upgrade & War Prep Context
        upgrade_summary = None
        war_prep_summary = None
        if profile:
            await emit(5, "Upgrade & Economy Agent", "running", "Checking builder/lab status and CWL hero protections...")
            upgrade_summary = upgrade_economy_agent.generate_plan(profile, builders, wars)
            up_msg = AgentMessage(**upgrade_summary["agent_report"])
            agent_messages.append(up_msg)
            await emit(5, "Upgrade & Economy Agent", up_msg.status, up_msg.summary)

            await emit(6, "War Preparation Agent", "running", "Evaluating War Readiness Score and troop availability...")
            war_prep_summary = war_prep_agent.evaluate_readiness(profile, builders, wars, armies)
            wp_msg = AgentMessage(**war_prep_summary["agent_report"])
            agent_messages.append(wp_msg)
            await emit(6, "War Preparation Agent", wp_msg.status, wp_msg.summary)

        # Step 6: Chief Reviewer
        await emit(7, "Chief Reviewer", "running", "Cross-checking contradictions and ranking surviving strategies...")
        selected_id, chief_msg, _ = chief_reviewer.evaluate(
            scout=scout_report,
            plans=strategies,
            reviews=critic_reviews,
            upgrade_summary=upgrade_summary,
            war_prep_summary=war_prep_summary,
        )
        agent_messages.append(chief_msg)
        await emit(7, "Chief Reviewer", chief_msg.status, chief_msg.summary)

        # Step 7: Decision Engine
        overlay_markers = decision_engine.select_blueprint(strategies, selected_id)

        # Persist session to SQLite
        session_row = WarRoomSession(
            mode=mode,
            source_label=source_label,
            is_simulated=is_demo,
            enemy_th=enemy_th,
            scout_report=scout_report.model_dump(),
            strategies=[s.model_dump() for s in strategies],
            critic_reviews=[r.model_dump() for r in critic_reviews],
            chief_decision=chief_msg.model_dump(),
            overlay_markers=[m.model_dump() for m in overlay_markers],
            agent_timeline=[m.model_dump() for m in agent_messages],
        )
        db.add(session_row)
        db.commit()
        db.refresh(session_row)

        response = WarRoomAnalysisResponse(
            session_id=session_row.id,
            mode=mode,
            is_simulated=is_demo,
            scout_report=scout_report,
            strategies=strategies,
            critic_reviews=critic_reviews,
            selected_strategy_id=selected_id,
            chief_reviewer=chief_msg,
            agent_messages=agent_messages,
            overlay_markers=overlay_markers,
        )
        await emit(8, "Decision Engine", "completed", f"Finalized blueprint for {selected_id}")
        return response


orchestrator = WarRoomOrchestrator()
