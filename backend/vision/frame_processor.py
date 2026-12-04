"""Computer Vision frame processor using OpenCV, optional YOLO/ONNX adapter, and HUD inspection."""

import base64
import logging
from typing import Any, Dict, List, Optional, Tuple
import cv2
import numpy as np

from backend.agents.schemas import DetectionItem
from backend.config import get_settings

logger = logging.getLogger(__name__)


def decode_image_bytes(raw_bytes: bytes) -> Optional[np.ndarray]:
    if not raw_bytes:
        return None
    arr = np.frombuffer(raw_bytes, dtype=np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    return img


def decode_base64_image(data_url_or_b64: str) -> Optional[np.ndarray]:
    if not data_url_or_b64:
        return None
    payload = data_url_or_b64.split(",")[-1].strip()
    try:
        raw = base64.b64decode(payload)
        return decode_image_bytes(raw)
    except Exception:
        return None


def encode_image_base64(img: np.ndarray, ext: str = ".jpg") -> str:
    ok, buf = cv2.imencode(ext, img, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
    if not ok:
        return ""
    return base64.b64encode(buf.tobytes()).decode("ascii")


class VisionFrameProcessor:
    """Extracts structural base features, defensive candidate clusters, and HUD signals from frames."""

    def __init__(self) -> None:
        self.settings = get_settings()
        self._yolo_model = None
        if self.settings.yolo_weights_path:
            self._try_load_yolo(self.settings.yolo_weights_path)

    def _try_load_yolo(self, weights_path: str) -> None:
        try:
            from ultralytics import YOLO  # type: ignore

            self._yolo_model = YOLO(weights_path)
            logger.info("Loaded YOLO weights from %s", weights_path)
        except Exception as exc:
            logger.warning("Could not load YOLO weights (%s); using OpenCV pipeline.", exc)
            self._yolo_model = None

    def analyze_base_image(self, img: np.ndarray) -> Tuple[List[DetectionItem], Dict[str, Any]]:
        """Run OpenCV structural & color-cluster analysis (plus YOLO if configured) on a base frame."""
        h, w = img.shape[:2]
        if h == 0 or w == 0:
            return [], {"error": "Empty frame"}

        # Normalize analysis copy while preserving normalized [0..1] coordinates
        resized = cv2.resize(img, (960, 540), interpolation=cv2.INTER_AREA)
        hsv = cv2.cvtColor(resized, cv2.COLOR_BGR2HSV)
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)

        # 1. Grass / deployment border detection (green hues in CoC arena)
        grass_mask = cv2.inRange(hsv, np.array([30, 35, 35]), np.array([88, 255, 230]))
        grass_ratio = float(np.count_nonzero(grass_mask)) / float(grass_mask.size)

        # 2. Wall / compartment edge density
        edges = cv2.Canny(gray, 70, 170)
        edge_density = float(np.count_nonzero(edges)) / float(edges.size)

        # 3. Playfield ROI (exclude outer HUD bars)
        roi_mask = np.zeros_like(gray, dtype=np.uint8)
        roi_mask[int(540 * 0.10):int(540 * 0.84), int(960 * 0.10):int(960 * 0.90)] = 255

        detections: List[DetectionItem] = []

        # Optional YOLO inference if model is loaded
        if self._yolo_model is not None:
            try:
                results = self._yolo_model.predict(resized, verbose=False)
                for idx, r in enumerate(results):
                    for b_idx, box in enumerate(r.boxes):
                        conf = float(box.conf[0])
                        if conf < 0.25:
                            continue
                        cls_id = int(box.cls[0])
                        cls_name = r.names.get(cls_id, f"Structure_{cls_id}")
                        x1, y1, x2, y2 = box.xyxy[0].tolist()
                        cx = float(((x1 + x2) / 2.0) / 960.0)
                        cy = float(((y1 + y2) / 2.0) / 540.0)
                        rad = float(max(x2 - x1, y2 - y1) / 960.0 * 0.6)
                        detections.append(
                            DetectionItem(
                                id=f"yolo_{idx}_{b_idx}",
                                object_type=cls_name,
                                label=cls_name,
                                x=round(min(max(cx, 0.02), 0.98), 4),
                                y=round(min(max(cy, 0.02), 0.98), 4),
                                radius=round(min(max(rad, 0.03), 0.18), 4),
                                confidence=round(conf, 3),
                                detection_status="detected" if conf >= self.settings.vision_confidence_threshold else "low_confidence",
                                threat_level="high" if conf >= 0.6 else "medium",
                            )
                        )
            except Exception as exc:
                logger.warning("YOLO inference failed: %s", exc)

        # OpenCV heuristic cluster detector when YOLO isn't active or found nothing
        if not detections:
            detections = self._opencv_cluster_detections(hsv, gray, roi_mask)

        # Quadrant density summary for tactical entry-point reasoning
        quadrants = self._compute_quadrant_density(edges)

        metrics = {
            "resolution": f"{w}x{h}",
            "grass_border_ratio": round(grass_ratio, 3),
            "wall_edge_density": round(edge_density, 3),
            "quadrant_complexity": quadrants,
            "vision_backend": "yolo+opencv" if self._yolo_model is not None else "opencv_structural_cv",
        }
        return detections, metrics

    def _opencv_cluster_detections(
        self, hsv: np.ndarray, gray: np.ndarray, roi_mask: np.ndarray
    ) -> List[DetectionItem]:
        """Identify visually distinct high-priority structure candidates without fabricating unseen items."""
        candidates: List[DetectionItem] = []

        # High-saturation crimson/orange clusters (Inferno Towers / Scattershots / Air Defenses)
        red1 = cv2.inRange(hsv, np.array([0, 120, 90]), np.array([14, 255, 255]))
        red2 = cv2.inRange(hsv, np.array([162, 120, 90]), np.array([180, 255, 255]))
        red_mask = cv2.bitwise_and(cv2.bitwise_or(red1, red2), roi_mask)
        red_mask = cv2.morphologyEx(red_mask, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))

        # Gold / Eagle / Town Hall bright metallic clusters
        gold_mask = cv2.inRange(hsv, np.array([16, 110, 130]), np.array([34, 255, 255]))
        gold_mask = cv2.bitwise_and(gold_mask, roi_mask)
        gold_mask = cv2.morphologyEx(gold_mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))

        # Teal / Cyan / Dark Elixir / TH14-15 energy clusters
        cyan_mask = cv2.inRange(hsv, np.array([82, 95, 95]), np.array([118, 255, 255]))
        cyan_mask = cv2.bitwise_and(cyan_mask, roi_mask)
        cyan_mask = cv2.morphologyEx(cyan_mask, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))

        def extract_blobs(mask: np.ndarray, prefix: str, obj_type: str, threat: str, max_items: int, base_conf: float):
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            scored = []
            for c in contours:
                area = cv2.contourArea(c)
                if 90 <= area <= 18000:
                    m = cv2.moments(c)
                    if m["m00"] > 0:
                        cx = float(m["m10"] / m["m00"]) / 960.0
                        cy = float(m["m01"] / m["m00"]) / 540.0
                        scored.append((area, cx, cy))
            scored.sort(key=lambda item: item[0], reverse=True)
            for i, (area, cx, cy) in enumerate(scored[:max_items]):
                conf = min(0.86, base_conf + min(area / 4500.0, 0.25))
                status = "detected" if conf >= self.settings.vision_confidence_threshold else "low_confidence"
                candidates.append(
                    DetectionItem(
                        id=f"{prefix}_{i+1}",
                        object_type=obj_type,
                        label=f"{obj_type} #{i+1}",
                        x=round(cx, 4),
                        y=round(cy, 4),
                        radius=0.055 if obj_type in ("Town Hall", "Eagle Artillery") else 0.045,
                        confidence=round(conf, 3),
                        detection_status=status,
                        threat_level=threat,  # type: ignore[arg-type]
                    )
                )

        # Pick central-most / largest gold or cyan cluster as Town Hall candidate if present
        extract_blobs(cyan_mask, "th_cyan", "Town Hall / Core Signature", "critical", 1, 0.56)
        extract_blobs(gold_mask, "eagle_gold", "High-Value Gold Defense (Eagle/CC)", "high", 2, 0.52)
        extract_blobs(red_mask, "fire_threat", "Heavy Defense Cluster (Inferno/Scatter/AD)", "high", 5, 0.54)

        # If image has very low saturation (e.g. grayscale/dark capture), report brightness structure honestly
        if not candidates:
            mean_val = float(np.mean(gray))
            candidates.append(
                DetectionItem(
                    id="core_unverified_1",
                    object_type="Unverified Base Core",
                    label="Base Core (Low Visual Confidence — Confirm Manually)",
                    x=0.5,
                    y=0.48,
                    radius=0.09,
                    confidence=0.35 if mean_val > 20 else 0.15,
                    detection_status="low_confidence",
                    threat_level="info",
                )
            )
        return candidates

    def _compute_quadrant_density(self, edges: np.ndarray) -> Dict[str, float]:
        h, w = edges.shape
        cy, cx = h // 2, w // 2
        quads = {
            "NW (10-12 o'clock)": edges[:cy, :cx],
            "NE (12-3 o'clock)": edges[:cy, cx:],
            "SW (6-9 o'clock)": edges[cy:, :cx],
            "SE (3-6 o'clock)": edges[cy:, cx:],
        }
        return {k: round(float(np.count_nonzero(v)) / float(v.size), 4) for k, v in quads.items()}

    def inspect_live_hud(self, img: np.ndarray) -> Dict[str, Any]:
        """Inspect live frame HUD regions for troop bar activity & destruction badge contrast."""
        resized = cv2.resize(img, (960, 540), interpolation=cv2.INTER_AREA)
        gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)

        # Bottom-right destruction % zone & bottom troop bar activity
        badge_roi = gray[int(540 * 0.72):int(540 * 0.86), int(960 * 0.80):int(960 * 0.96)]
        troop_bar_roi = resized[int(540 * 0.85):int(540 * 0.99), int(960 * 0.08):int(960 * 0.92)]
        timer_roi = gray[int(540 * 0.03):int(540 * 0.12), int(960 * 0.42):int(960 * 0.58)]

        badge_contrast = float(np.std(badge_roi)) / 128.0
        timer_contrast = float(np.std(timer_roi)) / 128.0
        troop_bar_saturation = float(np.mean(cv2.cvtColor(troop_bar_roi, cv2.COLOR_BGR2HSV)[:, :, 1])) / 255.0

        hud_confidence = round(min(0.9, (badge_contrast * 0.4 + timer_contrast * 0.3 + troop_bar_saturation * 0.3)), 3)

        return {
            "hud_confidence": hud_confidence,
            "troop_bar_active": troop_bar_saturation > 0.22,
            "badge_contrast": round(badge_contrast, 3),
            "timer_contrast": round(timer_contrast, 3),
            "requires_manual_confirmation": hud_confidence < self.settings.vision_confidence_threshold,
        }


frame_processor = VisionFrameProcessor()
