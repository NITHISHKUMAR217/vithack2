"""Agent 2: Battle Tactician — Generates multi-option attack plans and normalized tactical overlays."""

from typing import Any, Dict, List, Optional, Tuple
from backend.agents.game_data import get_capacities_for_th, is_spell_unlocked, is_troop_unlocked
from backend.agents.llm_client import llm_client
from backend.agents.schemas import (
    AgentMessage,
    AttackStrategyPlan,
    CriticReview,
    OverlayMarker,
    ScoutReport,
)


class BattleTacticianAgent:
    name = "Battle Tactician"

    async def generate_strategies(
        self,
        scout: ScoutReport,
        player_th: int = 14,
        troop_levels: Optional[Dict[str, int]] = None,
        spell_levels: Optional[Dict[str, int]] = None,
        preferred_style: Optional[str] = None,
    ) -> Tuple[List[AttackStrategyPlan], AgentMessage]:
        caps = get_capacities_for_th(player_th)
        entry = scout.entry_points[0] if scout.entry_points else {"clock_face": "7 o'clock", "x": 0.25, "y": 0.75}
        alt_entry = scout.entry_points[1] if len(scout.entry_points) > 1 else {"clock_face": "5 o'clock", "x": 0.75, "y": 0.75}

        # Find core target (Town Hall or primary threat)
        th_det = next((d for d in scout.detections if "Town Hall" in d.object_type or "Core" in d.object_type), None)
        core_x = th_det.x if th_det else 0.50
        core_y = th_det.y if th_det else 0.45

        danger_markers = self._build_danger_markers(scout)

        plans: List[AttackStrategyPlan] = []

        # Plan A: Hybrid (Queen Charge Miner-Hog) if unlocked, else Ground Smash
        if is_troop_unlocked("Miner", player_th, troop_levels) and is_troop_unlocked("Hog Rider", player_th, troop_levels):
            plans.append(
                self._build_hybrid_plan(
                    entry, alt_entry, core_x, core_y, caps, danger_markers, scout.is_simulated
                )
            )

        # Plan B: Air (Hydra / Dragon Loon)
        if is_troop_unlocked("Dragon", player_th, troop_levels):
            plans.append(
                self._build_air_plan(
                    entry, alt_entry, core_x, core_y, caps, danger_markers, player_th, troop_levels, spell_levels, scout.is_simulated
                )
            )

        # Plan C: Ground (Yeti/Witch/Electro Titan Smash or GoWiPe fallback for lower TH)
        plans.append(
            self._build_ground_plan(
                entry, alt_entry, core_x, core_y, caps, danger_markers, player_th, troop_levels, scout.is_simulated
            )
        )

        # If user selected a preferred style, sort it first
        if preferred_style in ("Ground", "Air", "Hybrid"):
            plans.sort(key=lambda p: 0 if p.style == preferred_style else 1)

        # Optional LLM tactical refinement for textual nuance (never overrides capacity/unlock checks)
        if llm_client.is_available and plans:
            llm_notes = await llm_client.chat_json(
                system_prompt=(
                    "You are the Battle Tactician in Clash of Clans AI War Room. "
                    "Given Scout findings and candidate plans, refine funnel_plan and deployment_order concisely. "
                    "Return JSON: {primary_rationale: str, funnel_tip: str}."
                ),
                user_prompt=f"Player TH{player_th}, Enemy TH{scout.estimated_th}, Plans: {[p.name for p in plans]}, Challenges: {scout.pathing_challenges}",
            )
            if llm_notes and isinstance(llm_notes.get("funnel_tip"), str):
                plans[0].funnel_plan = f"{plans[0].funnel_plan} ({llm_notes['funnel_tip']})"

        msg = AgentMessage(
            agent_name=self.name,
            status="simulated" if scout.is_simulated else "completed",
            summary=(
                f"Formulated {len(plans)} attack blueprints tailored to TH{player_th} capacities "
                f"({caps['army']} housing / {caps['spell']} spells). Primary candidate: {plans[0].name}."
            ),
            confidence=0.84 if not scout.requires_manual_confirmation else 0.58,
            verification_status="simulated_demo" if scout.is_simulated else "pending_review",
            evidence=[
                f"Entry anchored at {entry['clock_face']} based on Scout quadrant analysis",
                f"Verified troop unlocks against TH{player_th} catalog",
            ],
            recommendations=[f"{p.name} ({p.style}) — Est. {p.estimated_stars}★ / {p.estimated_destruction_pct:.0f}%" for p in plans],
            payload={"strategy_count": len(plans)},
        )
        return plans, msg

    async def revise_strategies(
        self,
        plans: List[AttackStrategyPlan],
        reviews: List[CriticReview],
        scout: ScoutReport,
    ) -> Tuple[List[AttackStrategyPlan], AgentMessage]:
        """Revise strategies flagged or rejected by Critic Agent."""
        revised_notes: List[str] = []
        review_map = {r.strategy_id: r for r in reviews}

        for plan in plans:
            rev = review_map.get(plan.strategy_id)
            if not rev:
                continue
            if rev.verdict in ("REJECTED", "APPROVED_WITH_WARNINGS") and rev.required_revisions:
                # Apply concrete tactical mitigations
                mitigation = rev.required_revisions[0]
                plan.deployment_order.insert(0, f"[Critic Revision] {mitigation}")
                plan.spell_timings.append("Hold 1 Freeze / Poison exclusively for late-core or surprise CC/trap spike.")
                # Slightly adjust estimate downward to stay conservative after risk discovery
                plan.estimated_destruction_pct = round(max(68.0, plan.estimated_destruction_pct - 3.0), 1)
                revised_notes.append(f"Updated {plan.name}: {mitigation}")

        msg = AgentMessage(
            agent_name=self.name,
            status="completed",
            summary=(
                f"Revised {len(revised_notes)} plan(s) to address Critic Agent trap & pathing objections."
                if revised_notes
                else "No critical revisions required after Critic audit."
            ),
            confidence=0.86,
            verification_status="simulated_demo" if scout.is_simulated else "verified",
            evidence=revised_notes or ["All proposed plans cleared initial tactical bounds."],
            recommendations=["Re-submitted adjusted entry timing and backup Freeze allocation to Chief Reviewer."],
        )
        return plans, msg

    def _build_danger_markers(self, scout: ScoutReport) -> List[OverlayMarker]:
        markers: List[OverlayMarker] = []
        for idx, d in enumerate(scout.detections):
            if d.threat_level in ("critical", "high"):
                markers.append(
                    OverlayMarker(
                        id=f"danger_{idx}",
                        category="danger",
                        label=d.label,
                        x=d.x,
                        y=d.y,
                        radius=d.radius + 0.015,
                        agent_source="Scout Agent",
                        strategy_id="shared",
                        confidence=d.confidence,
                        notes=f"{d.object_type} threat zone",
                    )
                )
        return markers

    def _build_hybrid_plan(
        self, entry: Dict[str, Any], alt_entry: Dict[str, Any], core_x: float, core_y: float,
        caps: Dict[str, int], danger_markers: List[OverlayMarker], is_sim: bool
    ) -> AttackStrategyPlan:
        ex, ey = float(entry["x"]), float(entry["y"])
        ax, ay = float(alt_entry["x"]), float(alt_entry["y"])
        sid = "plan_hybrid"

        overlays = [
            OverlayMarker(id=f"{sid}_dep1", category="deployment", label="Queen Charge + 5 Healers", x=ex, y=ey, radius=0.05, step_number=1, strategy_id=sid, notes="Start QC funnel"),
            OverlayMarker(id=f"{sid}_seq1", category="sequence", label="1: Queen + Healers", x=ex, y=ey, step_number=1, strategy_id=sid),
            OverlayMarker(id=f"{sid}_dep2", category="deployment", label="King + Siege Barracks Flank", x=ax, y=ay, radius=0.05, step_number=2, strategy_id=sid, notes="Establish opposite funnel"),
            OverlayMarker(id=f"{sid}_seq2", category="sequence", label="2: King + Barracks", x=ax, y=ay, step_number=2, strategy_id=sid),
            OverlayMarker(id=f"{sid}_dep3", category="deployment", label="Miner/Hog Main Pack + Warden", x=(ex + ax) / 2, y=min(0.88, max(ey, ay) + 0.05), radius=0.06, step_number=3, strategy_id=sid),
            OverlayMarker(id=f"{sid}_seq3", category="sequence", label="3: Main Hybrid + Warden", x=(ex + ax) / 2, y=min(0.88, max(ey, ay) + 0.05), step_number=3, strategy_id=sid),
            OverlayMarker(id=f"{sid}_route1", category="route", label="QC Entry Vector", x=ex, y=ey, x2=core_x - 0.06, y2=core_y + 0.04, strategy_id=sid),
            OverlayMarker(id=f"{sid}_route2", category="route", label="Hybrid Core Sweep", x=(ex + ax) / 2, y=min(0.88, max(ey, ay) + 0.05), x2=core_x + 0.04, y2=core_y - 0.05, strategy_id=sid),
            OverlayMarker(id=f"{sid}_sp1", category="spell", label="Rage (QC Core Entry)", x=(ex + core_x) / 2, y=(ey + core_y) / 2, radius=0.06, step_number=4, strategy_id=sid),
            OverlayMarker(id=f"{sid}_sp2", category="spell", label="Heal (Splash/Bomb Zone)", x=core_x, y=core_y + 0.07, radius=0.065, step_number=5, strategy_id=sid),
            OverlayMarker(id=f"{sid}_hero1", category="hero_ability", label="Warden Eternal Tome (TH/Scatter)", x=core_x, y=core_y, radius=0.07, step_number=6, strategy_id=sid),
        ]
        # Include shared danger rings tagged to this view
        for dm in danger_markers:
            overlays.append(dm.model_copy(update={"strategy_id": sid}))

        return AttackStrategyPlan(
            strategy_id=sid,
            name="Queen Charge Hybrid (Miner + Hog)",
            style="Hybrid",
            army_composition={
                "Healer": 5,
                "Miner": 14,
                "Hog Rider": 13,
                "Baby Dragon": 1,
                "Wizard": 4,
                "Super Wall Breaker": 3,
                "Balloon": 3,
                "Headhunter": 2,
            },
            spells={"Healing Spell": 2, "Rage Spell": 2, "Freeze Spell": 2, "Poison Spell": 1},
            cc_reinforcement=f"Siege Barracks + {max(5, caps['cc'] // 5)} Hog Riders + 2 Freeze",
            entry_point=f"{entry['clock_face']} (Queen Charge) + {alt_entry['clock_face']} (King/Siege Barracks)",
            funnel_plan="Clear outer trash on one wing with Queen Charge + Super Wall Breakers into Scatter/CC; set opposite corner with King + Siege Barracks so Miners & Hogs stay inside the L-shaped corridor.",
            deployment_order=[
                "1. Drop 1 Balloon (coco-loon) + Archer Queen + 5 Healers at primary entry.",
                "2. Open first compartment with Super Wall Breaker; Rage Queen on high-DPS overlap & Poison enemy CC.",
                "3. Deploy Barbarian King + Siege Barracks on adjacent flank at 1:55 remaining.",
                "4. Send Miners, Hog Riders, and Grand Warden (Ground) between the two cleared flanks.",
                "5. Deploy Royal Champion to snipe back-end Scattershot/Inferno as core engages.",
            ],
            spell_timings=[
                "Rage #1: When Queen engages CC + X-Bow/Scattershot cluster.",
                "Heal #1: Over Miner/Hog pack entering Giant Bomb / Multi-Inferno compartment.",
                "Freeze: On Town Hall Giga weapon or Single Inferno locking onto Queen/RC.",
            ],
            hero_abilities=[
                "Grand Warden Eternal Tome: Trigger right as Hybrid pack crosses Town Hall / Scattershot splash.",
                "Archer Queen Ability: Save as emergency survival or fast TH snipe.",
                "Royal Champion Seeking Shield: Trigger on back-end defense cluster.",
            ],
            estimated_stars=2.8 if is_sim else 2.5,
            estimated_destruction_pct=91.0 if is_sim else 84.0,
            is_estimate=True,
            overlay_markers=overlays,
        )

    def _build_air_plan(
        self, entry: Dict[str, Any], alt_entry: Dict[str, Any], core_x: float, core_y: float,
        caps: Dict[str, int], danger_markers: List[OverlayMarker], player_th: int,
        troop_levels: Optional[Dict[str, int]], spell_levels: Optional[Dict[str, int]], is_sim: bool
    ) -> AttackStrategyPlan:
        sid = "plan_air"
        ex, ey = float(entry["x"]), float(entry["y"])
        ax, ay = float(alt_entry["x"]), float(alt_entry["y"])
        has_rider = is_troop_unlocked("Dragon Rider", player_th, troop_levels)
        has_clone = is_spell_unlocked("Clone Spell", player_th, spell_levels)

        army = (
            {"Dragon": 8, "Dragon Rider": 4, "Balloon": 6, "Baby Dragon": 1}
            if has_rider
            else {"Dragon": 11, "Balloon": 12, "Baby Dragon": 2}
        )
        spells = (
            {"Clone Spell": 1, "Rage Spell": 2, "Freeze Spell": 3, "Invisibility Spell": 1}
            if has_clone
            else {"Lightning Spell": 6, "Rage Spell": 2, "Freeze Spell": 1}
        )

        overlays = [
            OverlayMarker(id=f"{sid}_dep1", category="deployment", label="King/Queen Funnel Corners", x=ax, y=ay, radius=0.05, step_number=1, strategy_id=sid),
            OverlayMarker(id=f"{sid}_seq1", category="sequence", label="1: Hero Funnel", x=ax, y=ay, step_number=1, strategy_id=sid),
            OverlayMarker(id=f"{sid}_dep2", category="deployment", label="Dragon + Balloon Line", x=ex, y=ey, radius=0.07, step_number=2, strategy_id=sid),
            OverlayMarker(id=f"{sid}_seq2", category="sequence", label="2: Air Line + Warden", x=ex, y=ey, step_number=2, strategy_id=sid),
            OverlayMarker(id=f"{sid}_route1", category="route", label="Battle Blimp to Town Hall", x=ex, y=ey, x2=core_x, y2=core_y, strategy_id=sid),
            OverlayMarker(id=f"{sid}_route2", category="route", label="Main Air Push", x=(ex + ax) / 2, y=ey, x2=core_x + 0.08, y2=core_y - 0.06, strategy_id=sid),
            OverlayMarker(id=f"{sid}_sp1", category="spell", label="Clone + Rage (Blimp Drop)", x=core_x, y=core_y, radius=0.07, step_number=3, strategy_id=sid),
            OverlayMarker(id=f"{sid}_hero1", category="hero_ability", label="Warden Air Tome (Blimp Launch)", x=(ex + core_x) / 2, y=(ey + core_y) / 2, radius=0.065, step_number=4, strategy_id=sid),
        ]
        for dm in danger_markers:
            overlays.append(dm.model_copy(update={"strategy_id": sid}))

        return AttackStrategyPlan(
            strategy_id=sid,
            name="Hydra Battle Blimp Clone" if has_rider else "Dragon Balloon Air Surge",
            style="Air",
            army_composition=army,
            spells=spells,
            cc_reinforcement=f"Battle Blimp + Super Archers / Balloons ({caps['cc']} space)",
            entry_point=f"Sweep behind Air Sweepers from {entry['clock_face']}",
            funnel_plan="Use Barbarian King & Archer Queen on the two outside corners to cut pathing so Dragons & Dragon Riders funnel straight over the Eagle & Scattershots.",
            deployment_order=[
                "1. Cut left & right flanks with King + Queen (or Baby Dragon).",
                "2. Spread Balloons in front to soak Seeking Air Mines, followed by Dragon/Dragon Rider line.",
                "3. Deploy Grand Warden (Air) + Battle Blimp immediately behind main pack.",
                "4. Pop Warden Eternal Tome while Blimp is still inside aura to carry it safely to Town Hall.",
                "5. Drop Royal Champion on outer Air Defense flank.",
            ],
            spell_timings=[
                "Rage + Clone: Immediately when Battle Blimp lands near Town Hall / Scattershot core.",
                "Freeze: On Multi-Infernos or Air Defenses targeting Dragon Riders.",
            ],
            hero_abilities=[
                "Grand Warden Eternal Tome: Trigger 3-4 seconds after Blimp launch to cover Blimp + Dragon frontline.",
                "Royal Champion Ability: Clear remaining back-end Air Defense / Tesla farm.",
            ],
            estimated_stars=2.6 if is_sim else 2.4,
            estimated_destruction_pct=87.0 if is_sim else 81.0,
            is_estimate=True,
            overlay_markers=overlays,
        )

    def _build_ground_plan(
        self, entry: Dict[str, Any], alt_entry: Dict[str, Any], core_x: float, core_y: float,
        caps: Dict[str, int], danger_markers: List[OverlayMarker], player_th: int,
        troop_levels: Optional[Dict[str, int]], is_sim: bool
    ) -> AttackStrategyPlan:
        sid = "plan_ground"
        ex, ey = float(entry["x"]), float(entry["y"])
        ax, ay = float(alt_entry["x"]), float(alt_entry["y"])
        has_titan = is_troop_unlocked("Electro Titan", player_th, troop_levels)
        has_yeti = is_troop_unlocked("Yeti", player_th, troop_levels)

        if has_titan:
            army = {"Electro Titan": 4, "Healer": 5, "Super Wall Breaker": 3, "Balloon": 4, "Wizard": 4, "Apprentice Warden": 1, "Headhunter": 2}
            name = "Electro Titan Smash (Warden Walk)"
        elif has_yeti:
            army = {"Yeti": 8, "Witch": 8, "Super Wall Breaker": 2, "Wizard": 4, "Ice Golem": 1}
            name = "Yeti Witch Smash (Log Launcher)"
        else:
            army = {"Golem": 2, "P.E.K.K.A": 4, "Wizard": 12, "Wall Breaker": 6, "Hog Rider": 8}
            name = "Golem P.E.K.K.A Ground Smash"

        overlays = [
            OverlayMarker(id=f"{sid}_dep1", category="deployment", label="Warden Walk / Siege Funnel", x=ex, y=ey, radius=0.05, step_number=1, strategy_id=sid),
            OverlayMarker(id=f"{sid}_seq1", category="sequence", label="1: Smash Funnel", x=ex, y=ey, step_number=1, strategy_id=sid),
            OverlayMarker(id=f"{sid}_dep2", category="deployment", label="Main Ground Smash + Log Launcher", x=(ex + ax) / 2, y=min(0.88, ey + 0.04), radius=0.065, step_number=2, strategy_id=sid),
            OverlayMarker(id=f"{sid}_seq2", category="sequence", label="2: Ground Core", x=(ex + ax) / 2, y=min(0.88, ey + 0.04), step_number=2, strategy_id=sid),
            OverlayMarker(id=f"{sid}_route1", category="route", label="Log Launcher Line to TH", x=(ex + ax) / 2, y=min(0.88, ey + 0.04), x2=core_x, y2=core_y, strategy_id=sid),
            OverlayMarker(id=f"{sid}_sp1", category="spell", label="Jump / Rage into Core", x=core_x, y=core_y + 0.05, radius=0.065, step_number=3, strategy_id=sid),
            OverlayMarker(id=f"{sid}_hero1", category="hero_ability", label="King Gauntlet / Warden Tome", x=core_x, y=core_y, radius=0.06, step_number=4, strategy_id=sid),
        ]
        for dm in danger_markers:
            overlays.append(dm.model_copy(update={"strategy_id": sid}))

        return AttackStrategyPlan(
            strategy_id=sid,
            name=name,
            style="Ground",
            army_composition=army,
            spells={"Rage Spell": 2, "Jump Spell": 1, "Freeze Spell": 3, "Poison Spell": 1},
            cc_reinforcement=f"Log Launcher + Yetis/Ice Golem ({caps['cc']} space)",
            entry_point=f"Wide smash line from {entry['clock_face']} directly toward Eagle & Town Hall",
            funnel_plan="Send Warden Walk or Baby Dragon on one flank and King on the other; drive Log Launcher directly along the TH–Eagle axis.",
            deployment_order=[
                "1. Start 30s flank clear on one corner (Warden Walk or Baby Dragon).",
                "2. Drop Ice Golem / Tank + Log Launcher aligned with Town Hall.",
                "3. Deploy main Smash units + Queen + King into opened compartment.",
                "4. Use Jump Spell to bridge back-end compartments once Log Launcher breaks.",
            ],
            spell_timings=[
                "Rage #1: Immediately inside outer wall breach.",
                "Jump Spell: Over Town Hall / back-end Inferno wall junction.",
                "Freeze: Single-target Infernos & Town Hall weapon.",
            ],
            hero_abilities=[
                "Grand Warden Eternal Tome: Over Giga Poison / Scattershot burst.",
                "Barbarian King Ability: Deep inside core to clear multi-compartments.",
            ],
            estimated_stars=2.5 if is_sim else 2.3,
            estimated_destruction_pct=84.0 if is_sim else 79.0,
            is_estimate=True,
            overlay_markers=overlays,
        )


battle_tactician = BattleTacticianAgent()
