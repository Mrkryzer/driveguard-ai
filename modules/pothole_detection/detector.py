"""Pothole and road distress detector with GPS speed-aware warnings."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import time
from typing import Any

# Ensure Ultralytics isolates its runtime settings in workspace to avoid Windows sandbox EPERM
os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(__file__).resolve().parents[2] / ".yolo"))

from modules.object_detection.distance_estimator import approximate_distance_m
from modules.pothole_detection.speed_analyzer import severity_for_ttc, time_to_reach_s

logger = logging.getLogger(__name__)

# RDD2022 physical width priors (meters) for optical pin-hole distance calculation
DISTRESS_WIDTH_PRIORS_M = {
    "longitudinal crack": 0.8,
    "transverse crack": 1.2,
    "alligator crack": 1.0,
    "pothole": 0.65,
    "other": 0.50,
}


class PotholeDetector:
    def __init__(self, config: dict | None = None):
        cfg = config or {}
        pothole_cfg = cfg.get("pothole_detection", {})
        settings = cfg.get("settings", {})

        self.conf_threshold = float(pothole_cfg.get("confidence_threshold", 0.40))
        self.caution_ttc_s = float(pothole_cfg.get("caution_ttc_s", 3.0))
        self.danger_ttc_s = float(pothole_cfg.get("danger_ttc_s", 1.5))
        self.pothole_class_names = [
            str(name).lower() for name in pothole_cfg.get("pothole_class_names", ["pothole", "d40"])
        ]
        self.focal_length_px = float(settings.get("focal_length_px", 800.0))
        self.device = str(settings.get("device", "cpu"))

        # Known average dimension for pothole/crack prior (meters)
        self.pothole_width_m = 0.65

        model_name = pothole_cfg.get("model", "models/pothole_yolov8s.pt")
        candidates = [
            Path(model_name),
            Path("models") / Path(model_name).name,
            Path("models/pothole_yolov8s.pt"),
        ]
        self.model_path: Path | None = None
        for cand in candidates:
            if cand.exists():
                self.model_path = cand
                break

        self.model: Any = None
        self._error: str | None = None
        self.last_inference_ms: float = 0.0
        self._load_model()

    def _load_model(self) -> None:
        if self.model_path is None or not self.model_path.exists():
            self._error = "Pothole weights file not found."
            return
        try:
            from ultralytics import YOLO
            self.model = YOLO(str(self.model_path))
            self._error = None
        except Exception as exc:
            self._error = f"Failed to load pothole model: {exc}"
            self.model = None

    def ready(self) -> tuple[bool, str]:
        if self.model is not None:
            return True, f"Pothole detector active ({self.model_path})"
        return False, self._error or "Pothole model is not loaded."

    def detect(self, frame, speed_kmh: float = 40.0) -> list[dict]:
        """Detect road distress and compute speed-aware Time-To-Collision (TTC)."""
        if self.model is None or frame is None:
            return []

        h, w = frame.shape[:2]
        t0 = time.perf_counter()
        try:
            results = self.model.predict(
                source=frame,
                conf=self.conf_threshold,
                device=self.device,
                verbose=False,
            )
        except Exception as exc:
            logger.warning(f"Pothole detection failed: {exc}")
            return []
        finally:
            self.last_inference_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        if not results:
            return []

        res = results[0]
        boxes = res.boxes
        if boxes is None or len(boxes) == 0:
            return []

        potholes = []
        for box in boxes:
            coords = box.xyxy[0].tolist()
            x1, y1, x2, y2 = coords
            conf = float(box.conf[0])
            cls_id = int(box.cls[0])
            raw_label = self.model.names.get(cls_id, f"class_{cls_id}")
            label_lower = raw_label.lower()

            # Filter for pothole or road damage
            is_pothole_match = any(name in label_lower for name in self.pothole_class_names)
            if not is_pothole_match and "crack" not in label_lower and "pothole" not in label_lower:
                continue

            # Approximate distance using class-specific physical prior
            prior_w = DISTRESS_WIDTH_PRIORS_M.get(label_lower, self.pothole_width_m)
            box_width_px = max(1.0, x2 - x1)
            dist_w = approximate_distance_m(box_width_px, prior_w, self.focal_length_px)

            # Perspective ground distance: potholes appearing lower in the road view are closer
            ground_y = y2 / h
            # Empirical ground mapping: horizon at ~0.55, near bumper at 1.0
            if ground_y > 0.55:
                dist_perspective = max(2.0, (1.0 - ground_y) / (ground_y - 0.50 + 1e-4) * 12.0)
            else:
                dist_perspective = 45.0

            distance_m = dist_w if dist_w is not None and 1.0 <= dist_w <= 60.0 else dist_perspective
            ttc_s = time_to_reach_s(distance_m, max(5.0, speed_kmh))
            severity = severity_for_ttc(ttc_s, self.caution_ttc_s, self.danger_ttc_s)

            hazard_type = "pothole" if "pothole" in label_lower else "road_crack"

            potholes.append({
                "hazard_type": hazard_type,
                "label": raw_label,
                "class_name": raw_label,
                "confidence": round(conf, 3),
                "box": [round(c, 1) for c in (x1, y1, x2, y2)],
                "distance_m": round(distance_m, 1),
                "speed_kmh": round(speed_kmh, 1),
                "ttc_s": None if ttc_s is None else round(ttc_s, 2),
                "severity": severity,
                "inference_ms": self.last_inference_ms,
            })

        return potholes

