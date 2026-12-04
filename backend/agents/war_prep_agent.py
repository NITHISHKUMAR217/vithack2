"""Agent 7: War Preparation Agent — War Readiness Score (0-100), army validation, and war checklist."""

from typing import Any, Dict, List
from backend.agents.game_data import (
    SPELL_CATALOG,
    TROOP_CATALOG,
    get_capacities_for_th,
    is_spell_unlocked,
    is_troop_unlocked,
)
from backend.agents.schemas import AgentMessage
from backend.database.models import ArmyPreset, BuilderTask, VillageProfile, WarSchedule


class WarPrepAgent:
    name = "War Preparation Agent"

    def evaluate_readiness(
        self,
        profile: VillageProfile,
        builders: List[BuilderTask],
        wars: List[WarSchedule],
        armies: List[ArmyPreset],
    ) -> Dict[str, Any]:
        th = profile.town_hall
        caps = get_capacities_for_th(th)
        heroes = profile.heroes or {}
        troops = profile.troops or {}
        spells = profile.spells or {}
        buildings = profile.buildings or {}

        # 1. Hero Readiness (25 pts)
        active_heroes = 0
        total_heroes = 0
        upgrading_heroes = []
        hero_level_ratios = []
        for h_name, h_info in heroes.items():
            if not isinstance(h_info, dict):
                continue
            total_heroes += 1
            lvl = int(h_info.get("level", 0))
            mx = max(1, int(h_info.get("max_level", 1)))
            hero_level_ratios.append(min(1.0, lvl / mx))
            if h_info.get("upgrading"):
                upgrading_heroes.append(h_name)
            else:
                active_heroes += 1

        avail_ratio = (active_heroes / max(total_heroes, 1))
        lvl_ratio = sum(hero_level_ratios) / max(len(hero_level_ratios), 1)
        hero_score = round(25 * (0.7 * avail_ratio + 0.3 * lvl_ratio))

        # 2. Army Readiness (25 pts)
        primary_army = armies[0] if armies else None
        army_validation = (
            self.validate_army_composition(
                th,
                primary_army.troops,
                primary_army.spells,
                troops,
                spells,
                profile.army_camp_capacity or caps["army"],
                profile.spell_capacity or caps["spell"],
            )
            if primary_army
            else {"valid": False, "housing_used": 0, "housing_cap": caps["army"], "spell_used": 0, "spell_cap": caps["spell"], "issues": ["No war army preset configured."]}
        )
        army_fill = min(1.0, army_validation["housing_used"] / max(army_validation["housing_cap"], 1))
        army_score = round(25 * army_fill) if army_validation["valid"] else round(15 * army_fill)

        # 3. Spell Availability (15 pts)
        spell_fill = min(1.0, army_validation["spell_used"] / max(army_validation["spell_cap"], 1))
        spell_score = round(15 * spell_fill)

        # 4. Clan Castle Readiness (10 pts)
        cc_ready = bool(primary_army and primary_army.cc_troops)
        cc_score = 10 if cc_ready else 4

        # 5. Laboratory Progression (10 pts)
        lab_idle = (profile.lab_current_research or {}).get("status", "idle") == "idle"
        unlocked_troop_count = sum(1 for v in troops.values() if v > 0)
        lab_score = min(10, round((unlocked_troop_count / 12) * 8) + (0 if lab_idle else 2))

        # 6. Defensive Preparation (10 pts)
        def_ratios = []
        for b_info in buildings.values():
            if isinstance(b_info, dict):
                def_ratios.append(min(1.0, b_info.get("level", 1) / max(1, b_info.get("max_for_th", 1))))
        def_score = round(10 * (sum(def_ratios) / max(len(def_ratios), 1)))

        # 7. Upcoming Upgrade Conflict Score (5 pts if clean, 0 if conflict)
        upcoming_wars = [w for w in wars if w.status in ("upcoming", "prep_day", "battle_day")]
        conflict_notes: List[str] = []
        for w in upcoming_wars:
            for req in w.required_heroes or []:
                if req in upgrading_heroes:
                    conflict_notes.append(f"{req} is upgrading during {w.war_name} ({w.hours_until_start:.0f}h away)!")
        conflict_score = 0 if conflict_notes else 5

        total_score = max(0, min(100, hero_score + army_score + spell_score + cc_score + lab_score + def_score + conflict_score))

        checklist = [
            {
                "id": "chk_heroes",
                "title": "Verify Required War Heroes Awake",
                "done": len(conflict_notes) == 0 and len(upgrading_heroes) == 0,
                "detail": "All heroes awake and ready for war day." if not upgrading_heroes else f"Upgrading: {', '.join(upgrading_heroes)}",
            },
            {
                "id": "chk_army",
                "title": f"Train Primary War Army ({primary_army.name if primary_army else 'None'})",
                "done": army_validation["valid"] and army_validation["housing_used"] >= army_validation["housing_cap"] * 0.9,
                "detail": f"{army_validation['housing_used']}/{army_validation['housing_cap']} housing space, {army_validation['spell_used']}/{army_validation['spell_cap']} spell space.",
            },
            {
                "id": "chk_cc",
                "title": "Request Clan Castle War Reinforcement",
                "done": cc_ready,
                "detail": f"Configured CC: {primary_army.cc_troops if primary_army else 'Unset'} (Capacity {profile.clan_castle_capacity})",
            },
            {
                "id": "chk_lab",
                "title": "Eliminate Idle Laboratory Downtime",
                "done": not lab_idle,
                "detail": "Lab active." if not lab_idle else "Laboratory is currently IDLE — queue a war troop/spell upgrade.",
            },
            {
                "id": "chk_builders",
                "title": "Assign Idle Builders & Prep War Base",
                "done": not any(b.status == "idle" for b in builders),
                "detail": "All builders busy." if not any(b.status == "idle" for b in builders) else "Assign idle builder before war day.",
            },
        ]

        breakdown = [
            {"factor": "Hero Readiness", "score": hero_score, "max": 25, "detail": f"{active_heroes}/{total_heroes} awake"},
            {"factor": "Army Readiness", "score": army_score, "max": 25, "detail": f"{army_validation['housing_used']}/{army_validation['housing_cap']} housing"},
            {"factor": "Spell Availability", "score": spell_score, "max": 15, "detail": f"{army_validation['spell_used']}/{army_validation['spell_cap']} spell cap"},
            {"factor": "Clan Castle", "score": cc_score, "max": 10, "detail": "Reinforcement set" if cc_ready else "Missing CC request"},
            {"factor": "Lab Progression", "score": lab_score, "max": 10, "detail": "Active" if not lab_idle else "Lab idle"},
            {"factor": "Defensive Prep", "score": def_score, "max": 10, "detail": "Key war defenses vs TH cap"},
            {"factor": "Conflict Check", "score": conflict_score, "max": 5, "detail": "No hero/war conflict" if not conflict_notes else conflict_notes[0]},
        ]

        report = AgentMessage(
            agent_name=self.name,
            status="warning" if conflict_notes or total_score < 75 else "completed",
            summary=f"War Readiness Score: {total_score}/100. {len([c for c in checklist if c['done']])}/{len(checklist)} war prep checks complete.",
            confidence=0.93,
            verification_status="verified",
            evidence=[f"{b['factor']}: {b['score']}/{b['max']} ({b['detail']})" for b in breakdown[:4]],
            recommendations=[c["title"] + " — " + c["detail"] for c in checklist if not c["done"]] or ["Squad is war-ready. Double-check enemy CC pull range before attacking."],
        )

        return {
            "war_readiness_score": total_score,
            "breakdown": breakdown,
            "checklist": checklist,
            "training_priorities": [
                "1. Train primary war army + backup funnel troops (Baby Dragon / Super Wall Breakers).",
                "2. Request Siege Machine + high-level CC troops at least 2 hours before War Day.",
                "3. Keep Hero & Power Potions ready if pushing a higher Town Hall mirror.",
            ],
            "army_validation": army_validation,
            "conflict_notes": conflict_notes,
            "agent_report": report.model_dump(),
        }

    def validate_army_composition(
        self,
        th: int,
        troop_counts: Dict[str, int],
        spell_counts: Dict[str, int],
        unlocked_troops: Dict[str, int],
        unlocked_spells: Dict[str, int],
        housing_cap: int,
        spell_cap: int,
    ) -> Dict[str, Any]:
        issues: List[str] = []
        housing_used = 0
        spell_used = 0

        for name, qty in troop_counts.items():
            if qty <= 0:
                continue
            if not is_troop_unlocked(name, th, unlocked_troops):
                issues.append(f"Troop '{name}' is locked or unverified for TH{th}.")
            info = TROOP_CATALOG.get(name)
            if info:
                housing_used += info["housing"] * qty
            else:
                issues.append(f"Unknown troop '{name}' in composition.")

        for name, qty in spell_counts.items():
            if qty <= 0:
                continue
            if not is_spell_unlocked(name, th, unlocked_spells):
                issues.append(f"Spell '{name}' is locked or unverified for TH{th}.")
            info = SPELL_CATALOG.get(name)
            if info:
                spell_used += info["space"] * qty
            else:
                issues.append(f"Unknown spell '{name}' in composition.")

        if housing_used > housing_cap:
            issues.append(f"Army housing {housing_used} exceeds capacity {housing_cap}.")
        if spell_used > spell_cap:
            issues.append(f"Spell space {spell_used} exceeds capacity {spell_cap}.")

        return {
            "valid": len(issues) == 0,
            "housing_used": housing_used,
            "housing_cap": housing_cap,
            "spell_used": spell_used,
            "spell_cap": spell_cap,
            "issues": issues,
        }


war_prep_agent = WarPrepAgent()
