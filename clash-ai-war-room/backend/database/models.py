from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, JSON, String, Text
from backend.database.db import Base


def utcnow():
    return datetime.now(timezone.utc)


class VillageProfile(Base):
    __tablename__ = "village_profiles"

    id = Column(Integer, primary_key=True, index=True)
    player_tag = Column(String(32), default="#WARROOM01")
    player_name = Column(String(64), default="Chief Commander")
    town_hall = Column(Integer, default=14, nullable=False)
    laboratory_level = Column(Integer, default=12, nullable=False)
    blacksmith_level = Column(Integer, default=7, nullable=False)
    clan_castle_capacity = Column(Integer, default=45, nullable=False)
    army_camp_capacity = Column(Integer, default=300, nullable=False)
    spell_capacity = Column(Integer, default=11, nullable=False)
    builder_count = Column(Integer, default=6, nullable=False)

    gold = Column(Integer, default=11500000, nullable=False)
    elixir = Column(Integer, default=9800000, nullable=False)
    dark_elixir = Column(Integer, default=215000, nullable=False)
    max_gold = Column(Integer, default=20000000, nullable=False)
    max_elixir = Column(Integer, default=20000000, nullable=False)
    max_dark_elixir = Column(Integer, default=320000, nullable=False)

    # Structured JSON maps verified/edited by the user
    heroes = Column(JSON, default=dict, nullable=False)
    troops = Column(JSON, default=dict, nullable=False)
    spells = Column(JSON, default=dict, nullable=False)
    buildings = Column(JSON, default=dict, nullable=False)
    magic_items = Column(JSON, default=dict, nullable=False)
    lab_current_research = Column(JSON, default=dict, nullable=False)

    confirmed_by_user = Column(Boolean, default=True, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class BuilderTask(Base):
    __tablename__ = "builder_tasks"

    id = Column(Integer, primary_key=True, index=True)
    builder_slot = Column(Integer, nullable=False)
    target_name = Column(String(100), nullable=False)
    category = Column(String(40), default="Defense")  # Defense, Hero, Resource, Army, Trap
    current_level = Column(Integer, default=1)
    target_level = Column(Integer, default=2)
    resource_type = Column(String(20), default="Gold")
    cost = Column(Integer, default=0)
    hours_remaining = Column(Float, default=0.0)
    status = Column(String(24), default="in_progress")  # idle, in_progress, completed
    created_at = Column(DateTime(timezone=True), default=utcnow)


class WarSchedule(Base):
    __tablename__ = "war_schedules"

    id = Column(Integer, primary_key=True, index=True)
    war_name = Column(String(100), nullable=False)
    war_type = Column(String(32), default="CWL")  # CWL, Classic War, Friendly War
    hours_until_start = Column(Float, default=18.0)
    duration_hours = Column(Float, default=24.0)
    required_heroes = Column(JSON, default=list, nullable=False)
    status = Column(String(24), default="upcoming")  # upcoming, prep_day, battle_day, completed
    notes = Column(Text, default="")
    created_at = Column(DateTime(timezone=True), default=utcnow)


class ArmyPreset(Base):
    __tablename__ = "army_presets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    town_hall = Column(Integer, default=14)
    attack_type = Column(String(32), default="Hybrid")  # Ground, Air, Hybrid
    troops = Column(JSON, default=dict, nullable=False)
    spells = Column(JSON, default=dict, nullable=False)
    cc_troops = Column(JSON, default=dict, nullable=False)
    cc_spells = Column(JSON, default=dict, nullable=False)
    total_housing = Column(Integer, default=0)
    total_spell_space = Column(Integer, default=0)
    readiness_score = Column(Integer, default=100)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class WarRoomSession(Base):
    __tablename__ = "war_room_sessions"

    id = Column(Integer, primary_key=True, index=True)
    mode = Column(String(32), default="screenshot")  # live, screenshot, demo, replay
    source_label = Column(String(120), default="Enemy War Base")
    is_simulated = Column(Boolean, default=False)
    enemy_th = Column(Integer, default=14)
    scout_report = Column(JSON, default=dict)
    strategies = Column(JSON, default=list)
    critic_reviews = Column(JSON, default=list)
    chief_decision = Column(JSON, default=dict)
    overlay_markers = Column(JSON, default=list)
    agent_timeline = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow)


class BattleHistory(Base):
    __tablename__ = "battle_history"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(120), nullable=False)
    attack_type = Column(String(32), default="Hybrid")
    enemy_th = Column(Integer, default=14)
    estimated_stars = Column(Float, default=2.6)
    estimated_destruction_pct = Column(Float, default=88.0)
    actual_stars = Column(Integer, default=3)
    actual_destruction_pct = Column(Float, default=94.0)
    duration_sec = Column(Integer, default=142)
    events = Column(JSON, default=list)
    performance_analysis = Column(JSON, default=dict)
    recommendations = Column(JSON, default=list)
    is_simulated = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
