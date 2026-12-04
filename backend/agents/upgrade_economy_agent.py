"""Agent 6: Upgrade & Economy Agent — Builder/Lab scheduling, resource caps, magic items, and CWL hero protection."""

from typing import Any, Dict, List
from backend.agents.schemas import AgentMessage
from backend.database.models import BuilderTask, VillageProfile, WarSchedule


class UpgradeEconomyAgent:
    name = "Upgrade & Economy Agent"

    def generate_plan(
        self,
        profile: VillageProfile,
        builders: List[BuilderTask],
        wars: List[WarSchedule],
        allow_hero_during_war_override: bool = False,
    ) -> Dict[str, Any]:
        idle_builders = [b for b in builders if b.status == "idle"]
        finishing_soon = [b for b in builders if b.status == "in_progress" and 0 < b.hours_remaining <= 4.0]
        lab_status = profile.lab_current_research or {"status": "idle"}
        lab_is_idle = lab_status.get("status", "idle") == "idle"

        # Inspect upcoming wars within next 7 days (168h)
        upcoming_wars = sorted(
            [w for w in wars if w.status in ("upcoming", "prep_day", "battle_day")],
            key=lambda w: w.hours_until_start,
        )
        protected_heroes: Dict[str, WarSchedule] = {}
        for war in upcoming_wars:
            if war.hours_until_start <= 120:  # 5-day protection window for long hero upgrades
                for hero_name in war.required_heroes or []:
                    if hero_name not in protected_heroes:
                        protected_heroes[hero_name] = war

        alerts: List[Dict[str, str]] = []
        if idle_builders:
            alerts.append(
                {
                    "severity": "high",
                    "type": "idle_builder",
                    "message": f"{len(idle_builders)} Builder(s) currently IDLE! Assign an upgrade immediately to avoid lost builder-hours.",
                }
            )
        if finishing_soon:
            names = ", ".join(f"Builder #{b.builder_slot} ({b.target_name} in {b.hours_remaining:.1f}h)" for b in finishing_soon)
            alerts.append(
                {
                    "severity": "info",
                    "type": "builder_finishing_soon",
                    "message": f"Builders finishing soon: {names}. Queue next upgrades & check resource overflow.",
                }
            )
        if lab_is_idle:
            alerts.append(
                {
                    "severity": "high",
                    "type": "idle_lab",
                    "message": "Laboratory is IDLE! Start a priority war troop or spell upgrade immediately.",
                }
            )

        # Storage overflow warnings
        gold_pct = round(profile.gold / max(profile.max_gold, 1) * 100, 1)
        elixir_pct = round(profile.elixir / max(profile.max_elixir, 1) * 100, 1)
        de_pct = round(profile.dark_elixir / max(profile.max_dark_elixir, 1) * 100, 1)
        if gold_pct >= 85 or elixir_pct >= 85 or de_pct >= 85:
            alerts.append(
                {
                    "severity": "warning",
                    "type": "storage_cap",
                    "message": f"Storage near cap (Gold {gold_pct}%, Elixir {elixir_pct}%, DE {de_pct}%). Dump excess into walls or immediate upgrades.",
                }
            )

        magic = profile.magic_items or {}
        hero_books = int(magic.get("Book of Heroes", 0))
        fighting_books = int(magic.get("Book of Fighting", 0))
        builder_potions = int(magic.get("Builder Potion", 0))

        schedule: List[Dict[str, Any]] = []
        hero_warnings: List[str] = []

        # 1. Evaluate Laboratory recommendation
        if lab_is_idle:
            lab_rec = {
                "slot": "Laboratory",
                "target": "Miner / Hog Rider or Dragon Rider (Primary War Core)",
                "category": "Laboratory",
                "resource": "Elixir / Dark Elixir",
                "estimated_cost": "12,000,000 Elixir" if profile.elixir >= 10000000 else "180,000 DE",
                "duration_hours": 168.0,
                "priority": "CRITICAL",
                "war_safe": True,
                "magic_item_tip": (
                    "Use Book of Fighting (1 available) right after starting highest-cost Lab upgrade to finish before CWL."
                    if fighting_books > 0
                    else "Queue Research Potion if owned to accelerate before War Day."
                ),
                "rationale": "Laboratory is currently idle; research runs in parallel with builders and boosts war offense without locking heroes.",
            }
            schedule.append(lab_rec)

        # 2. Evaluate Hero upgrades with CWL / War Conflict Protection
        heroes = profile.heroes or {}
        for hero_name, info in heroes.items():
            if not isinstance(info, dict):
                continue
            lvl = int(info.get("level", 0))
            mx = int(info.get("max_level", lvl))
            if lvl >= mx or info.get("upgrading"):
                continue

            conflict_war = protected_heroes.get(hero_name)
            if conflict_war and not allow_hero_during_war_override:
                if hero_books > 0 and hero_name == "Archer Queen":
                    schedule.append(
                        {
                            "slot": "Builder (Instant via Book)",
                            "target": f"{hero_name} Lv {lvl} → {lvl + 1}",
                            "category": "Hero",
                            "resource": "Dark Elixir",
                            "estimated_cost": "240,000 DE",
                            "duration_hours": 0.0,
                            "priority": "HIGH (BOOK ONLY)",
                            "war_safe": True,
                            "magic_item_tip": f"Use 1x Book of Heroes immediately so {hero_name} stays 100% READY for {conflict_war.war_name} ({conflict_war.hours_until_start:.0f}h away).",
                            "rationale": f"Normal 7-day upgrade BLOCKED by {conflict_war.war_name}; Book of Heroes makes upgrade zero-downtime.",
                        }
                    )
                    hero_books -= 1
                else:
                    msg = (
                        f"BLOCKED: {hero_name} (Lv {lvl}/{mx}) upgrade deferred — required for {conflict_war.war_name} "
                        f"starting in {conflict_war.hours_until_start:.0f}h. Starting a multi-day upgrade would disable {hero_name} on War Day."
                    )
                    hero_warnings.append(msg)
                    alerts.append({"severity": "critical", "type": "war_hero_conflict", "message": msg})
            else:
                schedule.append(
                    {
                        "slot": f"Builder #{idle_builders[0].builder_slot if idle_builders else 'Next Free'}",
                        "target": f"{hero_name} Lv {lvl} → {lvl + 1}",
                        "category": "Hero",
                        "resource": "Dark Elixir",
                        "estimated_cost": "235,000 DE",
                        "duration_hours": 144.0,
                        "priority": "HIGH (Override Active)" if conflict_war else "HIGH",
                        "war_safe": conflict_war is None,
                        "magic_item_tip": "Confirm war opt-out if starting without Book of Heroes." if conflict_war else "Safe window between wars.",
                        "rationale": "Hero DPS/ability scaling is highest-impact offensive progression.",
                    }
                )

        # 3. Evaluate Defense & Blacksmith upgrades from buildings below TH cap
        buildings = profile.buildings or {}
        slot_candidates = [b.builder_slot for b in idle_builders] + [b.builder_slot for b in finishing_soon]
        slot_idx = 0
        for b_name, b_info in buildings.items():
            if not isinstance(b_info, dict):
                continue
            lvl = int(b_info.get("level", 0))
            mx = int(b_info.get("max_for_th", lvl))
            if lvl < mx:
                assigned_slot = slot_candidates[slot_idx] if slot_idx < len(slot_candidates) else "Queued"
                slot_idx += 1
                schedule.append(
                    {
                        "slot": f"Builder #{assigned_slot}",
                        "target": f"{b_name} Lv {lvl} → {lvl + 1}",
                        "category": "Defense",
                        "resource": "Gold",
                        "estimated_cost": "12,500,000 Gold",
                        "duration_hours": 120.0,
                        "priority": "HIGH" if b_name in ("Inferno Tower", "Scattershot", "Eagle Artillery", "Air Defense") else "MEDIUM",
                        "war_safe": True,
                        "magic_item_tip": (
                            f"Apply Builder Potion ({builder_potions} available) to finish finishing builders before CWL prep."
                            if builder_potions > 0 and finishing_soon
                            else "Defenses remain active on War Base during upgrades."
                        ),
                        "rationale": f"Below TH{profile.town_hall} cap ({lvl}/{mx}); upgrading defense does NOT disable it in Clan War.",
                    }
                )

        # 4. Blacksmith equipment progression note
        blacksmith_plan = (
            f"Blacksmith Lv {profile.blacksmith_level} (upgrading)"
            if any("Blacksmith" in b.target_name and b.status == "in_progress" for b in builders)
            else f"Blacksmith Lv {profile.blacksmith_level} — prioritize Hero Equipment ores for Queen & Warden first."
        )

        # Build timeline events (for visual Gantt/timeline UI)
        timeline = []
        for b in builders:
            if b.status == "in_progress":
                timeline.append(
                    {
                        "type": "builder",
                        "label": f"B{b.builder_slot}: {b.target_name}",
                        "start_hour": 0,
                        "end_hour": round(b.hours_remaining, 1),
                        "status": "finishing_soon" if b.hours_remaining <= 4 else "active",
                    }
                )
        for w in upcoming_wars:
            timeline.append(
                {
                    "type": "war",
                    "label": f"{w.war_type}: {w.war_name}",
                    "start_hour": round(w.hours_until_start, 1),
                    "end_hour": round(w.hours_until_start + w.duration_hours, 1),
                    "status": w.status,
                }
            )

        report = AgentMessage(
            agent_name=self.name,
            status="warning" if (idle_builders or lab_is_idle or hero_warnings) else "completed",
            summary=(
                f"TH{profile.town_hall} Economy Audit: {len(idle_builders)} idle builder(s), "
                f"{len(finishing_soon)} finishing <=4h, Lab {'IDLE' if lab_is_idle else 'Active'}. "
                f"Protected {len(hero_warnings)} hero upgrade(s) from CWL/War conflict."
            ),
            confidence=0.94,
            verification_status="verified" if profile.confirmed_by_user else "low_confidence_manual_check",
            evidence=[a["message"] for a in alerts[:4]],
            recommendations=[f"{item['slot']}: {item['target']} [{item['priority']}]" for item in schedule[:4]],
        )

        return {
            "town_hall": profile.town_hall,
            "confirmed_by_user": profile.confirmed_by_user,
            "idle_builder_count": len(idle_builders),
            "finishing_soon_count": len(finishing_soon),
            "lab_is_idle": lab_is_idle,
            "resource_utilization": {
                "gold_pct": gold_pct,
                "elixir_pct": elixir_pct,
                "dark_elixir_pct": de_pct,
            },
            "alerts": alerts,
            "hero_war_protections": hero_warnings,
            "blacksmith_guidance": blacksmith_plan,
            "schedule": schedule,
            "timeline": timeline,
            "agent_report": report.model_dump(),
        }


upgrade_economy_agent = UpgradeEconomyAgent()
