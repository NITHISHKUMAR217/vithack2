"""Video replay analyzer using OpenCV frame sampling for battle timeline and tactical review."""

import tempfile
from pathlib import Path
from typing import Any, Dict, List
import cv2
import numpy as np

from backend.vision.frame_processor import frame_processor


class VideoReplayAnalyzer:
    def analyze_video_bytes(self, raw_bytes: bytes, filename: str = "replay.mp4") -> Dict[str, Any]:
        suffix = Path(filename).suffix or ".mp4"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(raw_bytes)
            tmp_path = tmp.name

        cap = cv2.VideoCapture(tmp_path)
        try:
            if not cap.isOpened():
                return {
                    "ok": False,
                    "error": "Could not decode video stream. Ensure MP4/WebM codec is supported.",
                }

            fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
            duration_sec = int(total_frames / fps) if total_frames > 0 and fps > 0 else 0

            # Sample ~1 frame every 2 seconds (up to 40 samples)
            sample_interval = max(1, int(fps * 2))
            prev_gray = None
            timeline: List[Dict[str, Any]] = []
            events: List[Dict[str, Any]] = []
            last_detections = []

            frame_idx = 0
            sampled = 0
            while sampled < 40:
                ret, frame = cap.read()
                if not ret:
                    break
                if frame_idx % sample_interval == 0:
                    time_sec = int(frame_idx / fps) if fps > 0 else sampled * 2
                    small = cv2.resize(frame, (320, 180))
                    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)

                    motion_score = 0.0
                    if prev_gray is not None:
                        diff = cv2.absdiff(gray, prev_gray)
                        motion_score = float(np.mean(diff)) / 255.0
                    prev_gray = gray

                    hud_info = frame_processor.inspect_live_hud(frame)
                    if sampled == 0:
                        last_detections, _ = frame_processor.analyze_base_image(frame)

                    # Detect high-activity surges (deployments, spell drops, Town Hall explosion)
                    if motion_score > 0.09:
                        events.append(
                            {
                                "time_sec": time_sec,
                                "event": "High-intensity combat / deployment or spell wave detected",
                                "motion_intensity": round(motion_score, 3),
                                "confidence": round(min(0.85, 0.45 + motion_score * 2.0), 2),
                            }
                        )

                    timeline.append(
                        {
                            "time_sec": time_sec,
                            "motion_intensity": round(motion_score, 3),
                            "hud_confidence": hud_info["hud_confidence"],
                            "troop_bar_active": hud_info["troop_bar_active"],
                        }
                    )
                    sampled += 1
                frame_idx += 1

            avg_motion = float(np.mean([t["motion_intensity"] for t in timeline])) if timeline else 0.0
            peak_motion = max([t["motion_intensity"] for t in timeline], default=0.0)

            recommendations = []
            if len(events) < 2:
                recommendations.append(
                    "Low visual surge separation detected — upload full-resolution raid clip or verify troop deployment pacing."
                )
            else:
                recommendations.append(
                    f"Detected {len(events)} distinct combat intensity surges; check whether Rage/Eternal Tome overlapped with peak core engagement."
                )
            recommendations.append(
                "Review early-raid flank clearance (first 25s) to ensure main army pack did not split around perimeter trash buildings."
            )

            return {
                "ok": True,
                "filename": filename,
                "duration_sec": duration_sec or (sampled * 2),
                "sampled_frames": sampled,
                "avg_motion_intensity": round(avg_motion, 3),
                "peak_motion_intensity": round(peak_motion, 3),
                "timeline": timeline,
                "events": events,
                "initial_detections": [d.model_dump() for d in last_detections],
                "recommendations": recommendations,
                "note": "Motion and HUD signals are extracted directly via OpenCV frame sampling; verify exact star/percentage milestones visually.",
            }
        finally:
            cap.release()
            try:
                Path(tmp_path).unlink(missing_ok=True)
            except Exception:
                pass


video_analyzer = VideoReplayAnalyzer()
