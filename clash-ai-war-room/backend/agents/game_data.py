"""Accurate Clash of Clans Town Hall reference tables (housing, spells, unlocks, hero caps)."""

from typing import Dict, Any

TH_CAPACITIES: Dict[int, Dict[str, int]] = {
    8: {"army": 200, "spell": 7, "cc": 25},
    9: {"army": 220, "spell": 9, "cc": 30},
    10: {"army": 240, "spell": 11, "cc": 35},
    11: {"army": 260, "spell": 11, "cc": 35},
    12: {"army": 280, "spell": 11, "cc": 40},
    13: {"army": 300, "spell": 11, "cc": 45},
    14: {"army": 300, "spell": 11, "cc": 45},
    15: {"army": 320, "spell": 11, "cc": 50},
    16: {"army": 320, "spell": 11, "cc": 50},
    17: {"army": 340, "spell": 11, "cc": 55},
}

TROOP_CATALOG: Dict[str, Dict[str, Any]] = {
    "Barbarian": {"housing": 1, "min_th": 1, "type": "ground"},
    "Archer": {"housing": 1, "min_th": 1, "type": "ground"},
    "Giant": {"housing": 5, "min_th": 1, "type": "ground"},
    "Wall Breaker": {"housing": 2, "min_th": 3, "type": "ground"},
    "Balloon": {"housing": 5, "min_th": 4, "type": "air"},
    "Wizard": {"housing": 4, "min_th": 5, "type": "ground"},
    "Healer": {"housing": 14, "min_th": 6, "type": "air"},
    "Dragon": {"housing": 20, "min_th": 7, "type": "air"},
    "P.E.K.K.A": {"housing": 25, "min_th": 8, "type": "ground"},
    "Baby Dragon": {"housing": 10, "min_th": 9, "type": "air"},
    "Miner": {"housing": 6, "min_th": 10, "type": "ground"},
    "Electro Dragon": {"housing": 30, "min_th": 11, "type": "air"},
    "Yeti": {"housing": 18, "min_th": 12, "type": "ground"},
    "Dragon Rider": {"housing": 25, "min_th": 13, "type": "air"},
    "Electro Titan": {"housing": 32, "min_th": 14, "type": "ground"},
    "Root Rider": {"housing": 20, "min_th": 15, "type": "ground"},
    "Minion": {"housing": 2, "min_th": 7, "type": "air"},
    "Hog Rider": {"housing": 5, "min_th": 7, "type": "ground"},
    "Valkyrie": {"housing": 8, "min_th": 8, "type": "ground"},
    "Golem": {"housing": 30, "min_th": 8, "type": "ground"},
    "Witch": {"housing": 12, "min_th": 9, "type": "ground"},
    "Lava Hound": {"housing": 30, "min_th": 9, "type": "air"},
    "Bowler": {"housing": 6, "min_th": 10, "type": "ground"},
    "Ice Golem": {"housing": 15, "min_th": 11, "type": "ground"},
    "Headhunter": {"housing": 6, "min_th": 12, "type": "ground"},
    "Apprentice Warden": {"housing": 20, "min_th": 13, "type": "ground"},
    "Super Wall Breaker": {"housing": 8, "min_th": 11, "type": "ground"},
    "Sneaky Goblin": {"housing": 3, "min_th": 11, "type": "ground"},
}

SPELL_CATALOG: Dict[str, Dict[str, Any]] = {
    "Lightning Spell": {"space": 1, "min_th": 5},
    "Healing Spell": {"space": 2, "min_th": 6},
    "Rage Spell": {"space": 2, "min_th": 7},
    "Jump Spell": {"space": 2, "min_th": 9},
    "Freeze Spell": {"space": 1, "min_th": 9},
    "Clone Spell": {"space": 3, "min_th": 10},
    "Invisibility Spell": {"space": 1, "min_th": 11},
    "Recall Spell": {"space": 2, "min_th": 13},
    "Poison Spell": {"space": 1, "min_th": 8},
    "Earthquake Spell": {"space": 1, "min_th": 8},
    "Haste Spell": {"space": 1, "min_th": 9},
    "Skeleton Spell": {"space": 1, "min_th": 9},
    "Bat Spell": {"space": 1, "min_th": 10},
    "Overgrowth Spell": {"space": 2, "min_th": 12},
}

HERO_UNLOCK_TH: Dict[str, Dict[str, Any]] = {
    "Barbarian King": {"min_th": 7, "max_at_14": 80, "max_at_15": 90, "max_at_16": 95},
    "Archer Queen": {"min_th": 9, "max_at_14": 80, "max_at_15": 90, "max_at_16": 95},
    "Grand Warden": {"min_th": 11, "max_at_14": 55, "max_at_15": 65, "max_at_16": 70},
    "Royal Champion": {"min_th": 13, "max_at_14": 30, "max_at_15": 40, "max_at_16": 45},
    "Minion Prince": {"min_th": 9, "max_at_14": 50, "max_at_15": 60, "max_at_16": 70},
}


def get_capacities_for_th(th: int) -> Dict[str, int]:
    clamped = max(8, min(17, th))
    return TH_CAPACITIES.get(clamped, TH_CAPACITIES[14])


def is_troop_unlocked(troop_name: str, th: int, troop_levels: Dict[str, int] | None = None) -> bool:
    info = TROOP_CATALOG.get(troop_name)
    if not info:
        return False
    if th < info["min_th"]:
        return False
    if troop_levels is not None and troop_name in troop_levels:
        return troop_levels[troop_name] > 0
    return True


def is_spell_unlocked(spell_name: str, th: int, spell_levels: Dict[str, int] | None = None) -> bool:
    info = SPELL_CATALOG.get(spell_name)
    if not info:
        return False
    if th < info["min_th"]:
        return False
    if spell_levels is not None and spell_name in spell_levels:
        return spell_levels[spell_name] > 0
    return True
