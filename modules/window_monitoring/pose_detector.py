"""Pose estimation for passenger head/hand window hazard monitoring."""

from __future__ import annotations

import logging
from pathlib import Path
import time
from typing import Any

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

from modules.window_monitoring.boundary_analyzer import crossed_regions

logger = logging.getLogger(__name__)

# Key landmark indices in MediaPipe Pose (33 total)
HEAD_LANDMARKS = (0, 2, 5, 7, 8)  # Nose, eyes, ears
LEFT_HAND_LANDMARKS = (15, 17, 19)  # Wrist, pinky, index
RIGHT_HAND_LANDMARKS = (16, 18, 20)  # Wrist, pinky, index


class PoseDetector:
    def __init__(self, config: dict | None = None):
        cfg = config or {}
        wm_cfg = cfg.get("window_monitoring", {})
        self.min_confidence = float(wm_cfg.get("min_pose_confidence", 0.5))
        self.regions = wm_cfg.get("regions", {
            "left": [[0.00, 0.15], [0.22, 0.15], [0.22, 0.98], [0.00, 0.98]],
            "right": [[0.78, 0.15], [1.00, 0.15], [1.00, 0.98], [0.78, 0.98]],
        })

        self.model_path = Path("models/pose_landmarker_lite.task")
        self.detector: Any = None
        self._error: str | None = None
        self.last_inference_ms: float = 0.0
        self._init_detector()

    def _init_detector(self) -> None:
        if not self.model_path.exists():
            self._error = f"Model asset {self.model_path} not found."
            return
        try:
            base_options = python.BaseOptions(model_asset_path=str(self.model_path))
            options = vision.PoseLandmarkerOptions(
                base_options=base_options,
                num_poses=4,  # Detect multiple passengers
                min_pose_detection_confidence=self.min_confidence,
                min_pose_presence_confidence=self.min_confidence,
                min_tracking_confidence=self.min_confidence,
            )
            self.detector = vision.PoseLandmarker.create_from_options(options)
            self._error = None
        except Exception as exc:
            self._error = f"MediaPipe PoseLandmarker init failed: {exc}"
            self.detector = None

    def ready(self) -> tuple[bool, str]:
        if self.detector is not None:
            return True, f"MediaPipe PoseLandmarker active ({self.model_path})"
        return False, self._error or "Pose detector is not initialized."

    def analyze(self, frame) -> list[dict]:
        """Detect passenger pose landmarks and check for window boundary intrusions."""
        if self.detector is None or frame is None:
            return []

        h, w = frame.shape[:2]
        t0 = time.perf_counter()
        try:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            result = self.detector.detect(mp_image)
        except Exception as exc:
            logger.warning(f"Pose detection error: {exc}")
            return []
        finally:
            self.last_inference_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        if not result.pose_landmarks:
            return []

        hazards = []
        for person_idx, pose in enumerate(result.pose_landmarks):
            # Check head protrusion
            head_hits = set()
            for idx in HEAD_LANDMARKS:
                lm = pose[idx]
                if lm.visibility is not None and lm.visibility < 0.35:
                    continue
                hits = crossed_regions(lm.x, lm.y, self.regions)
                head_hits.update(hits)

            # Check hand protrusion
            hand_hits = set()
            for idx in LEFT_HAND_LANDMARKS + RIGHT_HAND_LANDMARKS:
                lm = pose[idx]
                if lm.visibility is not None and lm.visibility < 0.35:
                    continue
                hits = crossed_regions(lm.x, lm.y, self.regions)
                hand_hits.update(hits)

            # Head outside window is critical danger
            if head_hits:
                hazards.append({
                    "hazard_type": "window_head",
                    "person_idx": person_idx,
                    "region": list(head_hits)[0],
                    "severity": "danger",
                    "confidence": round(float(pose[0].presence or 0.8), 2),
                    "inference_ms": self.last_inference_ms,
                })
            # Hand outside window is caution/warning
            elif hand_hits:
                hazards.append({
                    "hazard_type": "window_hand",
                    "person_idx": person_idx,
                    "region": list(hand_hits)[0],
                    "severity": "caution",
                    "confidence": round(float(pose[15].presence or 0.8), 2),
                    "inference_ms": self.last_inference_ms,
                })

        return hazards

