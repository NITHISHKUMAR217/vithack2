"""Generates crisp synthetic Clash of Clans tactical war-base & village sample images and demo raid video."""

import json
from pathlib import Path
import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
DEMO_DIR = ROOT / "demo"
SAMPLES_DIR = ROOT / "samples"
DEMO_DIR.mkdir(parents=True, exist_ok=True)
SAMPLES_DIR.mkdir(parents=True, exist_ok=True)


def draw_clash_base(variant: str = "war_th14") -> np.ndarray:
    w, h = 1280, 720
    img = np.zeros((h, w, 3), dtype=np.uint8)

    # Rich Clash grass meadow gradient
    img[:, :] = (46, 118, 52)  # BGR green
    for y in range(0, h, 36):
        color = (42, 110, 48) if (y // 36) % 2 == 0 else (50, 124, 56)
        cv2.rectangle(img, (0, y), (w, y + 36), color, -1)

    # Outer deployment border grid
    cv2.rectangle(img, (110, 70), (w - 110, h - 90), (65, 145, 70), 2)

    # Wall compartments (gold/teal TH14 walls)
    wall_color = (75, 200, 215) if variant == "war_th14" else (180, 180, 200)
    compartments = [
        (360, 180, 920, 520),
        (480, 230, 800, 440),
        (260, 220, 470, 390),
        (810, 220, 1020, 390),
        (290, 400, 470, 540),
        (810, 400, 990, 540),
    ]
    for x1, y1, x2, y2 in compartments:
        cv2.rectangle(img, (x1, y1), (x2, y2), wall_color, 5)
        for wx in range(x1, x2, 20):
            cv2.circle(img, (wx, y1), 3, (210, 245, 255), -1)
            cv2.circle(img, (wx, y2), 3, (210, 245, 255), -1)

    def draw_structure(cx: int, cy: int, radius: int, bgr: tuple, label: str, ring_bgr=(255, 255, 255)):
        cv2.circle(img, (cx, cy), radius + 4, (25, 35, 28), -1)
        cv2.circle(img, (cx, cy), radius, bgr, -1)
        cv2.circle(img, (cx, cy), radius, ring_bgr, 2)
        cv2.putText(img, label, (cx - len(label) * 5, cy + radius + 16), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (235, 245, 240), 1, cv2.LINE_AA)

    # Town Hall (Cyan/Gold core)
    draw_structure(int(w * 0.50), int(h * 0.45), 34, (195, 185, 35), "TH14", (0, 230, 255))
    # Eagle Artillery (Gold)
    draw_structure(int(w * 0.50), int(h * 0.64), 26, (40, 195, 240), "EAGLE", (255, 240, 160))
    # Clan Castle
    draw_structure(int(w * 0.50), int(h * 0.54), 22, (165, 125, 195), "CC", (230, 210, 255))
    # Scattershots (Crimson)
    draw_structure(int(w * 0.35), int(h * 0.43), 24, (45, 50, 225), "SCATTER W", (120, 170, 255))
    draw_structure(int(w * 0.65), int(h * 0.43), 24, (45, 50, 225), "SCATTER E", (120, 170, 255))
    # Inferno Towers (Orange-Red)
    draw_structure(int(w * 0.38), int(h * 0.30), 20, (35, 85, 245), "INF NW", (180, 220, 255))
    draw_structure(int(w * 0.63), int(h * 0.60), 20, (35, 85, 245), "INF SE", (180, 220, 255))
    # Air Defenses (Red/Gold)
    draw_structure(int(w * 0.33), int(h * 0.63), 18, (40, 45, 190), "AD SW", (200, 210, 255))
    draw_structure(int(w * 0.67), int(h * 0.29), 18, (40, 45, 190), "AD NE", (200, 210, 255))
    # X-Bows
    draw_structure(int(w * 0.50), int(h * 0.31), 18, (70, 60, 150), "X-BOW", (210, 200, 240))

    # Perimeter trash buildings (Collectors / Storages)
    trash_coords = [
        (220, 210), (200, 340), (215, 480), (260, 580),
        (1060, 210), (1080, 340), (1065, 480), (1010, 580),
        (450, 135), (640, 125), (830, 135), (640, 600),
    ]
    for tx, ty in trash_coords:
        cv2.rectangle(img, (tx - 14, ty - 14), (tx + 14, ty + 14), (60, 165, 205), -1)
        cv2.rectangle(img, (tx - 14, ty - 14), (tx + 14, ty + 14), (20, 60, 75), 2)

    # Simulated Clash HUD header banner (explicitly labeled SIMULATED DEMO BASE)
    cv2.rectangle(img, (16, 14), (430, 52), (18, 22, 30), -1)
    cv2.putText(img, "SIMULATED DEMO BASE - TH14 WAR LAYOUT", (28, 39), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 215, 255), 2, cv2.LINE_AA)

    # Simulated bottom troop bar
    cv2.rectangle(img, (110, h - 68), (w - 110, h - 12), (20, 24, 34), -1)
    for i in range(9):
        bx = 135 + i * 112
        cv2.rectangle(img, (bx, h - 60), (bx + 92, h - 20), (45, 70, 120), -1)
        cv2.rectangle(img, (bx, h - 60), (bx + 92, h - 20), (110, 165, 235), 1)

    return img


def generate_all():
    war_base = draw_clash_base("war_th14")
    cv2.imwrite(str(DEMO_DIR / "demo_war_base_th14.png"), war_base)
    cv2.imwrite(str(SAMPLES_DIR / "sample_war_base_th14.png"), war_base)

    village_base = draw_clash_base("village_th14")
    cv2.putText(village_base, "HOME VILLAGE LAYOUT SAMPLE", (880, 39), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (120, 255, 160), 2, cv2.LINE_AA)
    cv2.imwrite(str(SAMPLES_DIR / "sample_home_village_th14.png"), village_base)

    # Create a short 6-second synthetic demo raid MP4 (24 fps, 144 frames)
    video_path = DEMO_DIR / "demo_raid_sample.mp4"
    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(video_path), fourcc, 12.0, (1280, 720))
    for f in range(72):
        frame = war_base.copy()
        progress = int((f / 71.0) * 100)
        # Moving simulated troop wave dots (visual demo only)
        qx = int(310 + f * 3.2)
        qy = int(540 - f * 2.4)
        cv2.circle(frame, (qx, qy), 12, (255, 100, 220), -1)
        cv2.circle(frame, (qx - 26, qy + 18), 9, (255, 240, 180), -1)
        if f > 24:
            mx = int(420 + (f - 24) * 5.0)
            my = int(580 - (f - 24) * 4.2)
            cv2.circle(frame, (mx, my), 15, (80, 255, 120), -1)
        if f > 36:
            cv2.circle(frame, (640, 324), 48, (80, 220, 255), 3)
        cv2.rectangle(frame, (1060, 535), (1245, 615), (18, 22, 30), -1)
        cv2.putText(frame, f"DEMO {progress}%", (1076, 585), cv2.FONT_HERSHEY_SIMPLEX, 0.85, (120, 255, 170), 2, cv2.LINE_AA)
        writer.write(frame)
    writer.release()

    sample_json = {
        "dataset_name": "Hackathon Demo Village & War Pack",
        "is_simulated": True,
        "town_hall": 14,
        "scenario": "Idle Lab + 2 Builders finishing within 3 hours + Upcoming CWL Round 1 in 16h requiring Archer Queen",
    }
    (DEMO_DIR / "demo_metadata.json").write_text(json.dumps(sample_json, indent=2), encoding="utf-8")


if __name__ == "__main__":
    generate_all()
    print("Generated demo & sample assets successfully.")
