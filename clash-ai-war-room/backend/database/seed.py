from sqlalchemy.orm import Session
from backend.database.models import (
    ArmyPreset,
    BattleHistory,
    BuilderTask,
    VillageProfile,
    WarSchedule,
)


def seed_database(db: Session, force_reset: bool = False) -> None:
    if force_reset:
        db.query(BuilderTask).delete()
        db.query(WarSchedule).delete()
        db.query(ArmyPreset).delete()
        db.query(BattleHistory).delete()
        db.query(VillageProfile).delete()
        db.commit()

    if db.query(VillageProfile).first() is None:
        profile = VillageProfile(
            player_tag="#9V8Q2WAR",
            player_name="Chief Commander",
            town_hall=14,
            laboratory_level=12,
            blacksmith_level=7,
            clan_castle_capacity=45,
            army_camp_capacity=300,
            spell_capacity=11,
            builder_count=6,
            gold=14200000,
            elixir=12600000,
            dark_elixir=268000,
            max_gold=20000000,
            max_elixir=20000000,
            max_dark_elixir=320000,
            heroes={
                "Barbarian King": {"level": 76, "max_level": 80, "upgrading": False, "hours_remaining": 0},
                "Archer Queen": {"level": 78, "max_level": 80, "upgrading": False, "hours_remaining": 0},
                "Grand Warden": {"level": 52, "max_level": 55, "upgrading": False, "hours_remaining": 0},
                "Royal Champion": {"level": 27, "max_level": 30, "upgrading": False, "hours_remaining": 0},
                "Minion Prince": {"level": 44, "max_level": 50, "upgrading": False, "hours_remaining": 0},
            },
            troops={
                "Balloon": 10,
                "Dragon": 9,
                "Dragon Rider": 3,
                "Electro Dragon": 5,
                "Miner": 8,
                "Hog Rider": 11,
                "Healer": 7,
                "Baby Dragon": 8,
                "Wizard": 10,
                "Wall Breaker": 10,
                "Super Wall Breaker": 10,
                "Yeti": 4,
                "Bowler": 6,
                "Lava Hound": 6,
                "Headhunter": 3,
                "Electro Titan": 2,
                "Ice Golem": 6,
                "Archer": 10,
                "Barbarian": 10,
                "Minion": 10,
            },
            spells={
                "Rage Spell": 6,
                "Healing Spell": 8,
                "Freeze Spell": 7,
                "Lightning Spell": 9,
                "Poison Spell": 8,
                "Invisibility Spell": 4,
                "Clone Spell": 7,
                "Earthquake Spell": 5,
                "Jump Spell": 4,
                "Haste Spell": 5,
            },
            buildings={
                "Scattershot": {"level": 3, "max_for_th": 3, "count": 2},
                "Inferno Tower": {"level": 7, "max_for_th": 8, "count": 3},
                "Eagle Artillery": {"level": 5, "max_for_th": 5, "count": 1},
                "Air Defense": {"level": 11, "max_for_th": 12, "count": 4},
                "X-Bow": {"level": 8, "max_for_th": 9, "count": 4},
                "Wizard Tower": {"level": 13, "max_for_th": 14, "count": 5},
                "Clan Castle": {"level": 10, "max_for_th": 10, "count": 1},
                "Gold Storage": {"level": 15, "max_for_th": 15, "count": 4},
                "Elixir Storage": {"level": 15, "max_for_th": 15, "count": 4},
            },
            magic_items={
                "Book of Heroes": 1,
                "Book of Fighting": 1,
                "Book of Building": 0,
                "Builder Potion": 2,
                "Research Potion": 2,
                "Hammer of Heroes": 0,
            },
            lab_current_research={
                "status": "idle",
                "troop_or_spell": None,
                "hours_remaining": 0,
            },
            confirmed_by_user=True,
        )
        db.add(profile)

    if db.query(BuilderTask).first() is None:
        tasks = [
            BuilderTask(
                builder_slot=1,
                target_name="Inferno Tower #2",
                category="Defense",
                current_level=7,
                target_level=8,
                resource_type="Gold",
                cost=13500000,
                hours_remaining=2.5,
                status="in_progress",
            ),
            BuilderTask(
                builder_slot=2,
                target_name="Air Defense #4",
                category="Defense",
                current_level=11,
                target_level=12,
                resource_type="Gold",
                cost=11200000,
                hours_remaining=2.8,
                status="in_progress",
            ),
            BuilderTask(
                builder_slot=3,
                target_name="X-Bow #1",
                category="Defense",
                current_level=8,
                target_level=9,
                resource_type="Gold",
                cost=12800000,
                hours_remaining=46.0,
                status="in_progress",
            ),
            BuilderTask(
                builder_slot=4,
                target_name="Blacksmith",
                category="Army",
                current_level=7,
                target_level=8,
                resource_type="Elixir",
                cost=8500000,
                hours_remaining=19.5,
                status="in_progress",
            ),
            BuilderTask(
                builder_slot=5,
                target_name="Hidden Tesla #3",
                category="Trap",
                current_level=12,
                target_level=13,
                resource_type="Gold",
                cost=9600000,
                hours_remaining=31.0,
                status="in_progress",
            ),
            BuilderTask(
                builder_slot=6,
                target_name="Idle Builder",
                category="Idle",
                current_level=0,
                target_level=0,
                resource_type="None",
                cost=0,
                hours_remaining=0.0,
                status="idle",
            ),
        ]
        db.add_all(tasks)

    if db.query(WarSchedule).first() is None:
        wars = [
            WarSchedule(
                war_name="Clan War League — Round 1",
                war_type="CWL",
                hours_until_start=16.0,
                duration_hours=24.0,
                required_heroes=["Archer Queen", "Grand Warden", "Royal Champion", "Barbarian King"],
                status="prep_day",
                notes="Critical CWL War Day starts in 16 hours. Do NOT start multi-day Hero upgrades without Book of Heroes.",
            ),
            WarSchedule(
                war_name="Clan War League — Round 2",
                war_type="CWL",
                hours_until_start=40.0,
                duration_hours=24.0,
                required_heroes=["Archer Queen", "Grand Warden", "Royal Champion"],
                status="upcoming",
                notes="Consecutive CWL battle day.",
            ),
        ]
        db.add_all(wars)

    if db.query(ArmyPreset).first() is None:
        armies = [
            ArmyPreset(
                name="Queen Charge Hybrid (TH14)",
                town_hall=14,
                attack_type="Hybrid",
                troops={
                    "Healer": 5,
                    "Miner": 14,
                    "Hog Rider": 13,
                    "Baby Dragon": 1,
                    "Wizard": 4,
                    "Super Wall Breaker": 3,
                    "Balloon": 3,
                    "Headhunter": 2,
                    "Archer": 4,
                },
                spells={"Healing Spell": 2, "Rage Spell": 2, "Freeze Spell": 2, "Poison Spell": 1},
                cc_troops={"Hog Rider": 9},
                cc_spells={"Freeze Spell": 2},
                total_housing=300,
                total_spell_space=11,
                readiness_score=96,
            ),
            ArmyPreset(
                name="Hydra Clone Blimp (TH14)",
                town_hall=14,
                attack_type="Air",
                troops={
                    "Dragon": 8,
                    "Dragon Rider": 4,
                    "Balloon": 6,
                    "Baby Dragon": 1,
                },
                spells={"Clone Spell": 1, "Rage Spell": 2, "Freeze Spell": 3, "Invisibility Spell": 1},
                cc_troops={"Super Archer": 3, "Super Wizard": 1},
                cc_spells={"Invisibility Spell": 2},
                total_housing=300,
                total_spell_space=11,
                readiness_score=92,
            ),
        ]
        db.add_all(armies)

    if db.query(BattleHistory).first() is None:
        history = [
            BattleHistory(
                title="[SIMULATED DEMO] CWL Warmup vs Anti-2 Ring TH14",
                attack_type="Hybrid",
                enemy_th=14,
                estimated_stars=2.8,
                estimated_destruction_pct=91.0,
                actual_stars=3,
                actual_destruction_pct=100.0,
                duration_sec=148,
                events=[
                    {"time_sec": 8, "event": "Queen Charge deployed at 6 o'clock"},
                    {"time_sec": 34, "event": "Enemy CC lured & neutralized with Poison"},
                    {"time_sec": 56, "event": "Siege Barracks + King funnel at 4 o'clock"},
                    {"time_sec": 68, "event": "Main Miner/Hog pack deployed between 4-6"},
                    {"time_sec": 92, "event": "Grand Warden Eternal Tome over Scattershot core"},
                ],
                performance_analysis={
                    "funnel_score": 94,
                    "spell_timing_score": 89,
                    "hero_value_score": 96,
                    "summary": "Clean Queen Charge secured Eagle Artillery and Town Hall before Hybrid pack entered core.",
                },
                recommendations=[
                    "Deploy Balloon 2s earlier ahead of Healers to catch Seeking Air Mines.",
                    "Save second Freeze for Back-end Single Inferno.",
                ],
                is_simulated=True,
            ),
            BattleHistory(
                title="[SIMULATED DEMO] Classic War vs Box TH14",
                attack_type="Air",
                enemy_th=14,
                estimated_stars=2.5,
                estimated_destruction_pct=84.0,
                actual_stars=2,
                actual_destruction_pct=81.0,
                duration_sec=162,
                events=[
                    {"time_sec": 12, "event": "Battle Blimp launched toward TH core"},
                    {"time_sec": 24, "event": "Tornado Trap delayed Blimp by 4s"},
                    {"time_sec": 74, "event": "Dragons split near 9 o'clock Air Sweeper"},
                ],
                performance_analysis={
                    "funnel_score": 76,
                    "spell_timing_score": 82,
                    "hero_value_score": 79,
                    "summary": "Tornado trap near Town Hall disrupted Blimp landing; dragons drifted off-path.",
                },
                recommendations=[
                    "Send Hound or Freeze Air Sweeper before launching Battle Blimp.",
                    "Use Baby Dragon on flank corner to prevent Dragon split.",
                ],
                is_simulated=True,
            ),
        ]
        db.add_all(history)

    db.commit()
