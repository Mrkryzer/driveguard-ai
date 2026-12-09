"""Unified AI Inference Service wrapping existing DriveGuard AI vision modules.

Reuses existing FaceDetector (MediaPipe Tasks FaceLandmarker + EAR/MAR/HeadPose)
and existing ObjectDetector (YOLOv8n COCO weights, including class 67 'cell phone')
without duplicating or replacing the trained models.
"""

from __future__ import annotations

import os
import threading
import time
from pathlib import Path
from typing import Any

import numpy as np

from core.config_manager import ConfigManager
from modules.drowsiness_detection.face_detector import FaceDetector
from modules.object_detection.detector import ObjectDetector
from modules.pothole_detection.detector import PotholeDetector
from modules.window_monitoring.pose_detector import PoseDetector


class InferenceService:
    """Thread-safe service coordinating real existing AI inference for DMS sessions."""

    def __init__(self, root_dir: Path, settings: dict | None = None):
        self.root_dir = Path(root_dir)
        os.environ.setdefault("YOLO_CONFIG_DIR", str(self.root_dir / ".yolo"))

        self.cfg_mgr = ConfigManager(self.root_dir / "config.yaml")
        self.cfg_snapshot = self.cfg_mgr.snapshot()
        self.settings = settings or {}

        self._lock = threading.RLock()

        # Load existing AI detectors
        self.face_detector = FaceDetector(self.cfg_snapshot)
        self.object_detector = ObjectDetector(self.cfg_snapshot)
        self.pothole_detector = PotholeDetector(self.cfg_snapshot)
        self.pose_detector = PoseDetector(self.cfg_snapshot)

        # Runtime performance counters
        self.total_frames_processed: int = 0
        self.total_inference_ms: float = 0.0
        self.session_detectors: dict[str, FaceDetector] = {}
        self._apply_thresholds_to_detector(self.face_detector)

    def _apply_thresholds_to_detector(self, detector: FaceDetector) -> None:
        if "ear_threshold" in self.settings:
            detector.ear_threshold = float(self.settings["ear_threshold"])
        if "ear_close_seconds" in self.settings:
            detector.ear_close_seconds = float(self.settings["ear_close_seconds"])
        if "mar_threshold" in self.settings:
            detector.mar_threshold = float(self.settings["mar_threshold"])
        if "yawn_seconds" in self.settings:
            detector.yawn_seconds = float(self.settings["yawn_seconds"])

    def update_settings(self, settings: dict) -> None:
        with self._lock:
            self.settings = dict(settings)
            self._apply_thresholds_to_detector(self.face_detector)
            for det in self.session_detectors.values():
                self._apply_thresholds_to_detector(det)

    def _get_session_face_detector(self, session_id: str) -> FaceDetector:
        if session_id not in self.session_detectors:
            # Share the already-loaded MediaPipe detector handle so initialization is instant
            # while giving each monitoring session independent temporal EAR/PERCLOS accumulators.
            det = FaceDetector.__new__(FaceDetector)
            det.ear_threshold = self.face_detector.ear_threshold
            det.ear_close_seconds = self.face_detector.ear_close_seconds
            det.mar_threshold = self.face_detector.mar_threshold
            det.yawn_seconds = self.face_detector.yawn_seconds
            det.min_confidence = self.face_detector.min_confidence
            det.model_path = self.face_detector.model_path
            det.detector = self.face_detector.detector
            det._error = self.face_detector._error
            from modules.drowsiness_detection.dms_analyzer import DMSFatigueEngine
            det.dms_engine = DMSFatigueEngine()
            det.eye_closed_start = None
            det.eye_open_start = None
            det.smooth_ear = None
            det.yawn_start = None
            det.last_ear = None
            det.last_mar = None
            det.last_inference_ms = 0.0
            self._apply_thresholds_to_detector(det)
            self.session_detectors[session_id] = det
        return self.session_detectors[session_id]

    def clear_session(self, session_id: str) -> None:
        with self._lock:
            self.session_detectors.pop(session_id, None)

    def model_inventory(self) -> list[dict[str, Any]]:
        face_ready, face_reason = self.face_detector.ready()
        obj_ready, obj_reason = self.object_detector.ready()
        pot_ready, pot_reason = self.pothole_detector.ready()
        pose_ready, pose_reason = self.pose_detector.ready()

        avg_ms = (
            round(self.total_inference_ms / self.total_frames_processed, 2)
            if self.total_frames_processed > 0
            else 0.0
        )
        avg_fps = round(1000.0 / avg_ms, 1) if avg_ms > 0 else 0.0

        return [
            {
                "id": "mediapipe_face_landmarker",
                "name": "MediaPipe FaceLandmarker + DMS Analyzer",
                "version": "MediaPipe Tasks 478-pt + NHTSA EAR/MAR/PnP",
                "path": str(self.face_detector.model_path),
                "loaded": face_ready,
                "status_reason": face_reason,
                "capabilities": ["face_detection", "eye_status", "prolonged_eye_closure", "yawning", "head_pose", "perclos"],
                "active_in_dms": True,
                "total_processed_frames": self.total_frames_processed,
                "avg_inference_ms": avg_ms,
                "fps": avg_fps,
            },
            {
                "id": "yolov8n_cabin_phone",
                "name": "YOLOv8n Cabin Object / Phone Detector",
                "version": "Ultralytics YOLOv8n (COCO class 67: cell phone)",
                "path": str(self.object_detector.model_path),
                "loaded": obj_ready,
                "status_reason": obj_reason,
                "capabilities": ["phone_detection", "forward_vehicle_detection"],
                "active_in_dms": True,
                "total_processed_frames": self.total_frames_processed,
                "avg_inference_ms": self.object_detector.last_inference_ms,
                "fps": round(1000.0 / self.object_detector.last_inference_ms, 1)
                if self.object_detector.last_inference_ms > 0
                else 0.0,
            },
            {
                "id": "mediapipe_pose_landmarker",
                "name": "MediaPipe PoseLandmarker (Legacy Cabin Window)",
                "version": "MediaPipe Tasks 33-Joint Lite",
                "path": str(self.pose_detector.model_path),
                "loaded": pose_ready,
                "status_reason": pose_reason,
                "capabilities": ["passenger_window_intrusion"],
                "active_in_dms": False,
                "total_processed_frames": 0,
                "avg_inference_ms": self.pose_detector.last_inference_ms,
                "fps": 0.0,
            },
            {
                "id": "yolov8s_pothole",
                "name": "YOLOv8s RDD2022 Road Distress (Legacy Forward Cam)",
                "version": "YOLOv8s RDD2022",
                "path": str(self.pothole_detector.model_path),
                "loaded": pot_ready,
                "status_reason": pot_reason,
                "capabilities": ["pothole_detection"],
                "active_in_dms": False,
                "total_processed_frames": 0,
                "avg_inference_ms": self.pothole_detector.last_inference_ms,
                "fps": 0.0,
            },
        ]

    def process_driver_frame(
        self,
        session_id: str,
        frame_bgr: np.ndarray,
        now: float | None = None,
        run_phone_detection: bool = True,
    ) -> dict[str, Any]:
        """Run existing FaceDetector + YOLOv8n phone detection on a cabin frame."""
        t0 = time.perf_counter()
        with self._lock:
            face_det = self._get_session_face_detector(session_id)
            face_res = face_det.analyze(frame_bgr, now=now)

            phone_enabled = bool(self.settings.get("phone_detection_enabled", True)) and run_phone_detection
            phone_conf = float(self.settings.get("phone_confidence_threshold", 0.35))
            phone_detections: list[dict] = []
            if phone_enabled and self.object_detector.model is not None:
                phone_detections = self.object_detector.detect_cabin_objects(
                    frame_bgr, classes=(67,), conf_threshold=phone_conf
                )

            inference_ms = round((time.perf_counter() - t0) * 1000.0, 1)
            self.total_frames_processed += 1
            self.total_inference_ms += inference_ms

        return {
            "face_result": face_res,
            "phone_detections": phone_detections,
            "inference_ms": inference_ms,
        }
