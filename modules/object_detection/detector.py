"""Surrounding object detection using YOLOv8 and geometric distance estimation."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import time
from typing import Any

# Ensure Ultralytics isolates its runtime settings in workspace to avoid Windows sandbox EPERM
os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(__file__).resolve().parents[2] / ".yolo"))

from modules.object_detection.distance_estimator import approximate_distance_m, zone_for_distance
from modules.object_detection.tracker import TrackGate
from modules.window_monitoring.boundary_analyzer import point_in_polygon

logger = logging.getLogger(__name__)

COCO_LABELS = {
    0: "person",
    1: "bicycle",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
    9: "traffic light",
    11: "stop sign",
}


class ObjectDetector:
    def __init__(self, config: dict | None = None):
        cfg = config or {}
        settings = cfg.get("settings", {})
        obj_cfg = cfg.get("object_detection", {})

        self.conf_threshold = float(settings.get("confidence_threshold", 0.45))
        self.iou_threshold = float(settings.get("iou_threshold", 0.5))
        self.device = str(settings.get("device", "cpu"))
        self.focal_length_px = float(settings.get("focal_length_px", 800.0))
        self.warning_distance_m = float(settings.get("warning_distance_m", 50.0))
        self.critical_distance_m = float(settings.get("critical_distance_m", 20.0))
        self.class_widths_m = settings.get("class_widths_m", {
            "person": 0.5,
            "bicycle": 0.6,
            "car": 1.8,
            "motorcycle": 0.8,
            "bus": 2.5,
            "truck": 2.5,
            "traffic light": 0.3,
            "stop sign": 0.75,
        })

        self.classes = obj_cfg.get("classes", list(COCO_LABELS.keys()))
        self.warning_zone = obj_cfg.get("warning_zone", [])
        self.critical_zone = obj_cfg.get("critical_zone", [])
        self.track_gate = TrackGate()

        # Locate model weights
        root_dir = Path(__file__).resolve().parents[2]
        model_name = obj_cfg.get("model", "yolov8n.pt")
        candidates = [
            Path(model_name),
            root_dir / model_name,
            Path("models") / Path(model_name).name,
            root_dir / "models" / Path(model_name).name,
            Path("models") / "yolov8n.pt",
            root_dir / "models" / "yolov8n.pt",
            Path("yolov8n.pt"),
            root_dir / "yolov8n.pt",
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
            self._error = "YOLOv8 weights file not found."
            return
        try:
            from ultralytics import YOLO
            self.model = YOLO(str(self.model_path))
            self._error = None
        except Exception as exc:
            self._error = f"Failed to load YOLO model: {exc}"
            self.model = None

    def ready(self) -> tuple[bool, str]:
        if self.model is not None:
            return True, f"YOLOv8 active ({self.model_path})"
        return False, self._error or "YOLOv8 model is not loaded."

    def detect(self, frame) -> list[dict]:
        """Detect and track objects in frame, returning hazard assessments."""
        if self.model is None or frame is None:
            return []

        h, w = frame.shape[:2]
        t0 = time.perf_counter()
        try:
            results = self.model.track(
                source=frame,
                persist=True,
                tracker="bytetrack.yaml",
                classes=self.classes,
                conf=self.conf_threshold,
                iou=self.iou_threshold,
                device=self.device,
                verbose=False,
            )
        except Exception:
            # Fallback to standard prediction if tracker encounters single-frame issue
            try:
                results = self.model.predict(
                    source=frame,
                    classes=self.classes,
                    conf=self.conf_threshold,
                    iou=self.iou_threshold,
                    device=self.device,
                    verbose=False,
                )
            except Exception as exc:
                logger.warning(f"Detection failed: {exc}")
                return []
        finally:
            self.last_inference_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        if not results:
            return []

        res = results[0]
        boxes = res.boxes
        if boxes is None or len(boxes) == 0:
            return []

        detections = []
        for i, box in enumerate(boxes):
            coords = box.xyxy[0].tolist()
            x1, y1, x2, y2 = coords
            conf = float(box.conf[0])
            cls_id = int(box.cls[0])
            class_name = COCO_LABELS.get(cls_id, self.model.names.get(cls_id, f"obj_{cls_id}"))

            track_id = None
            if box.id is not None:
                track_id = str(int(box.id[0]))

            # Approximate distance
            box_width_px = max(1.0, x2 - x1)
            known_w = float(self.class_widths_m.get(class_name, 1.5))
            distance_m = approximate_distance_m(box_width_px, known_w, self.focal_length_px)

            # Spatial zone assessment (using normalized bottom-center point of bounding box)
            norm_x = ((x1 + x2) / 2.0) / w
            norm_y = y2 / h

            in_critical = point_in_polygon(norm_x, norm_y, self.critical_zone)
            in_warning = point_in_polygon(norm_x, norm_y, self.warning_zone)
            dist_severity = zone_for_distance(distance_m, self.warning_distance_m, self.critical_distance_m)

            # Spatial corridor risk assessment:
            # - In critical zone (immediate stopping corridor ahead): direct danger
            # - In warning zone (travel path ahead): danger if close, caution if medium
            # - Outside corridor (sidewalk/oncoming peripheral lane): at most caution
            if in_critical:
                severity = "danger"
            elif in_warning:
                severity = "danger" if dist_severity == "danger" else "caution"
            else:
                # Outside main forward driving corridor
                if dist_severity == "danger" and norm_y > 0.8:
                    severity = "caution"  # Nearby peripheral object
                else:
                    severity = "safe"

            is_new_alert = False
            if track_id is not None:
                is_new_alert = self.track_gate.first_time(f"{track_id}_{severity}")

            detections.append({
                "hazard_type": "vehicle_approaching" if class_name in ("car", "bus", "truck", "motorcycle") else class_name,
                "class_name": class_name,
                "confidence": round(conf, 3),
                "box": [round(c, 1) for c in (x1, y1, x2, y2)],
                "distance_m": None if distance_m is None else round(distance_m, 1),
                "severity": severity,
                "track_id": track_id,
                "is_new_alert": is_new_alert,
                "in_critical_zone": in_critical,
                "in_warning_zone": in_warning,
                "inference_ms": self.last_inference_ms,
            })

        return detections

    def detect_cabin_objects(
        self,
        frame,
        classes: tuple[int, ...] = (67,),
        conf_threshold: float | None = None,
    ) -> list[dict]:
        """Detect cabin objects (default: COCO class 67 'cell phone') using the loaded YOLOv8n weights."""
        if self.model is None or frame is None:
            return []

        conf_thr = float(conf_threshold if conf_threshold is not None else max(0.28, self.conf_threshold - 0.1))
        t0 = time.perf_counter()
        try:
            results = self.model.predict(
                source=frame,
                classes=list(classes),
                conf=conf_thr,
                iou=self.iou_threshold,
                imgsz=320,
                device=self.device,
                verbose=False,
            )
        except Exception as exc:
            logger.warning(f"Cabin object detection failed: {exc}")
            return []
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        if not results or results[0].boxes is None:
            return []

        items = []
        for box in results[0].boxes:
            coords = box.xyxy[0].tolist()
            conf = float(box.conf[0])
            cls_id = int(box.cls[0])
            class_name = self.model.names.get(cls_id, f"obj_{cls_id}")
            items.append({
                "class_id": cls_id,
                "class_name": class_name,
                "confidence": round(conf, 3),
                "box": [round(c, 1) for c in coords],
                "inference_ms": elapsed_ms,
            })
        return items

