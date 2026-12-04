from pathlib import Path
from fastapi.testclient import TestClient

from backend.main import app


def test_health_and_policy():
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert data["scrcpy_used"] is False
        assert data["automation_policy"] == "recommendation_only_no_input_injection"


def test_upgrade_cwl_hero_protection_and_idle_detection():
    with TestClient(app) as client:
        client.post("/api/village/reset-demo")
        res = client.get("/api/upgrades/plan")
        assert res.status_code == 200
        data = res.json()
        assert data["idle_builder_count"] >= 1
        assert data["lab_is_idle"] is True
        # Grand Warden / Royal Champion / Barbarian King blocked from multi-day upgrade before CWL
        assert len(data["hero_war_protections"]) >= 1
        assert any("BLOCKED" in msg for msg in data["hero_war_protections"])


def test_army_builder_enforces_capacity_and_unlocks():
    with TestClient(app) as client:
        # Exceeding TH14 capacity (300) should fail with 400
        bad_payload = {
            "name": "Overfilled Dragon Spam",
            "town_hall": 14,
            "attack_type": "Air",
            "troops": {"Dragon": 20},  # 400 housing > 300
            "spells": {"Rage Spell": 2},
        }
        res_bad = client.post("/api/armies", json=bad_payload)
        assert res_bad.status_code == 400

        # Locked troop for TH9 (Electro Titan requires TH14) should be invalid
        res_locked = client.post(
            "/api/armies/validate",
            json={
                "name": "Invalid TH9",
                "town_hall": 9,
                "attack_type": "Ground",
                "troops": {"Electro Titan": 2},
                "spells": {"Rage Spell": 2},
            },
        )
        assert res_locked.status_code == 200
        assert res_locked.json()["valid"] is False

        # Valid TH14 army succeeds
        good_payload = {
            "name": "Balanced Queen Charge Miners",
            "town_hall": 14,
            "attack_type": "Hybrid",
            "troops": {"Healer": 5, "Miner": 20, "Hog Rider": 15, "Wizard": 5, "Baby Dragon": 1, "Balloon": 1},
            "spells": {"Healing Spell": 2, "Rage Spell": 2, "Freeze Spell": 2, "Poison Spell": 1},
        }
        res_good = client.post("/api/armies", json=good_payload)
        assert res_good.status_code == 200
        assert res_good.json()["total_housing"] <= 300


def test_war_readiness_score_and_breakdown():
    with TestClient(app) as client:
        res = client.get("/api/war-prep/readiness")
        assert res.status_code == 200
        data = res.json()
        assert 0 <= data["war_readiness_score"] <= 100
        assert len(data["breakdown"]) == 7
        assert len(data["checklist"]) >= 4


def test_war_room_orchestrator_demo_and_image_upload():
    with TestClient(app) as client:
        # 1. Demo mode
        res_demo = client.post(
            "/api/war-room/analyze-frame",
            json={"is_demo": True, "enemy_th": 14, "mode": "demo"},
        )
        assert res_demo.status_code == 200
        demo_data = res_demo.json()
        assert demo_data["is_simulated"] is True
        assert len(demo_data["strategies"]) >= 2
        assert len(demo_data["critic_reviews"]) >= 2
        assert demo_data["chief_reviewer"]["agent_name"] == "Chief Reviewer"
        assert all(0.0 <= m["x"] <= 1.0 and 0.0 <= m["y"] <= 1.0 for m in demo_data["overlay_markers"])

        # 2. Real image upload via OpenCV pipeline
        sample_img = Path("assets/samples/sample_war_base_th14.png")
        assert sample_img.exists()
        with sample_img.open("rb") as f:
            res_up = client.post(
                "/api/war-room/analyze-upload",
                files={"file": ("sample_war_base_th14.png", f, "image/png")},
                data={"enemy_th": "14"},
            )
        assert res_up.status_code == 200
        up_data = res_up.json()
        assert up_data["is_simulated"] is False
        assert len(up_data["scout_report"]["detections"]) >= 1


def test_defense_architect_and_demo_replay():
    with TestClient(app) as client:
        res_def = client.post("/api/defense/analyze", data={"is_demo": "true", "town_hall": "14"})
        assert res_def.status_code == 200
        def_data = res_def.json()
        assert "guarantees" in def_data["disclaimer"].lower()
        assert def_data["scores"]["overall"] > 0

        res_rep = client.post("/api/battles/analyze-demo-replay")
        assert res_rep.status_code == 200
        rep_data = res_rep.json()
        assert rep_data["is_simulated"] is True
        assert rep_data["replay_analysis"]["ok"] is True
        assert rep_data["replay_analysis"]["sampled_frames"] > 0
