"""Driver face and facial landmark detector using MediaPipe Tasks FaceLandmarker."""

from __future__ import annotations

import logging
from pathlib import Path
import time
from typing import Any

import cv2
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

from modules.drowsiness_detection.eye_analyzer import (
    LEFT_EYE,
    RIGHT_EYE,
    eye_aspect_ratio,
    mean_ear,
)
from modules.drowsiness_detection.yawning_detector import (
    MOUTH_BOTTOM,
    MOUTH_LEFT,
    MOUTH_RIGHT,
    MOUTH_TOP,
    mouth_aspect_ratio,
)
from modules.drowsiness_detection.head_pose import estimate_head_pose
from modules.drowsiness_detection.dms_analyzer import DMSFatigueEngine

logger = logging.getLogger(__name__)


class FaceDetector:
    def __init__(self, config: dict | None = None):
        cfg = config or {}
        drowsy_cfg = cfg.get("drowsiness_detection", {})

        self.ear_threshold = float(drowsy_cfg.get("ear_threshold", 0.235))
        self.ear_close_seconds = float(drowsy_cfg.get("ear_close_seconds", 0.9))
        self.mar_threshold = float(drowsy_cfg.get("mar_threshold", 0.58))
        self.yawn_seconds = float(drowsy_cfg.get("yawn_seconds", 0.9))
        self.min_confidence = float(drowsy_cfg.get("min_face_confidence", 0.5))

        root_dir = Path(__file__).resolve().parents[2]
        local_model = Path("models/face_landmarker.task")
        root_model = root_dir / "models/face_landmarker.task"
        self.model_path = local_model if local_model.exists() else root_model
        self.detector: Any = None
        self._error: str | None = None

        # Temporal state tracking & Automotive DMS Fusion Engine
        self.dms_engine = DMSFatigueEngine()
        self.eye_closed_start: float | None = None
        self.eye_open_start: float | None = None
        self.smooth_ear: float | None = None
        self.yawn_start: float | None = None
        self.last_ear: float | None = None
        self.last_mar: float | None = None
        self.last_inference_ms: float = 0.0

        self._init_detector()

    def _init_detector(self) -> None:
        if not self.model_path.exists():
            self._error = f"Model asset {self.model_path} not found."
            return
        try:
            base_options = python.BaseOptions(model_asset_path=str(self.model_path))
            options = vision.FaceLandmarkerOptions(
                base_options=base_options,
                output_face_blendshapes=False,
                num_faces=1,
                min_face_detection_confidence=self.min_confidence,
            )
            self.detector = vision.FaceLandmarker.create_from_options(options)
            self._error = None
        except Exception as exc:
            self._error = f"MediaPipe FaceLandmarker init failed: {exc}"
            self.detector = None

    def ready(self) -> tuple[bool, str]:
        if self.detector is not None:
            return True, f"MediaPipe FaceLandmarker active ({self.model_path})"
        return False, self._error or "Face detector is not initialized."

    def analyze(self, frame, now: float | None = None) -> dict:
        """Detect face landmarks, compute EAR/MAR, and track drowsiness durations."""
        moment = time.monotonic() if now is None else now
        default_result = {
            "face_detected": False,
            "ear": None,
            "mar": None,
            "closed_duration_s": 0.0,
            "yawn_duration_s": 0.0,
            "severity": "safe",
            "hazard_type": None,
            "fatigue_score": 0,
            "primary_cause": "NO_FACE",
            "perclos_pct": 0.0,
            "calibration_status": self.dms_engine.calibrator.status() if hasattr(self, "dms_engine") else "IDLE",
            "calibrated_threshold": self.ear_threshold,
            "head_pose": {
                "success": False,
                "pitch": 0.0,
                "yaw": 0.0,
                "roll": 0.0,
                "nose_endpoint": None,
                "nod_detected": False,
                "distracted": False,
            },
            "landmarks": None,
            "eye_points": None,
            "mouth_points": None,
            "inference_ms": 0.0,
            "indicator_label": "No face detected in cabin frame",
        }

        if self.detector is None or frame is None:
            return default_result

        h, w = frame.shape[:2]
        t0 = time.perf_counter()
        try:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            result = self.detector.detect(mp_image)
        except Exception as exc:
            logger.warning(f"Face landmark detection error: {exc}")
            return default_result
        finally:
            self.last_inference_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        default_result["inference_ms"] = self.last_inference_ms

        if not result.face_landmarks:
            # Face not in view: reset accumulators
            self.eye_closed_start = None
            self.eye_open_start = None
            self.smooth_ear = None
            self.yawn_start = None
            return default_result

        landmarks = result.face_landmarks[0]
        # Pixel coordinates (x, y)
        coords = [(lm.x * w, lm.y * h) for lm in landmarks]

        # 1. Eye Aspect Ratio (EAR)
        left_pts = [coords[idx] for idx in LEFT_EYE]
        right_pts = [coords[idx] for idx in RIGHT_EYE]
        left_ear = eye_aspect_ratio(left_pts)
        right_ear = eye_aspect_ratio(right_pts)
        raw_ear = mean_ear(left_ear, right_ear)
        self.last_ear = raw_ear

        # Exponential moving average filter to eliminate single-frame landmark flicker
        if raw_ear is not None:
            if self.smooth_ear is None:
                self.smooth_ear = raw_ear
            else:
                self.smooth_ear = 0.70 * raw_ear + 0.30 * self.smooth_ear
        ear = self.smooth_ear

        # 2. Mouth Aspect Ratio (MAR)
        m_left = coords[MOUTH_LEFT]
        m_right = coords[MOUTH_RIGHT]
        m_top = coords[MOUTH_TOP]
        m_bottom = coords[MOUTH_BOTTOM]
        mar = mouth_aspect_ratio(m_left, m_right, m_top, m_bottom)
        self.last_mar = mar

        # 3. Dynamic Threshold & Eye Closure Duration with Anti-Flutter Grace Period
        calibrator_thr = self.dms_engine.calibrator.threshold
        effective_threshold = calibrator_thr if self.dms_engine.calibrator.calibrated else self.ear_threshold

        # Consider eyes closed if either raw or smoothed EAR dips below threshold
        eyes_shut = (raw_ear is not None and raw_ear < effective_threshold) or (ear is not None and ear < effective_threshold)

        closed_duration = 0.0
        if eyes_shut:
            if self.eye_closed_start is None:
                self.eye_closed_start = moment
            self.eye_open_start = None  # Reset recovery counter
            closed_duration = moment - self.eye_closed_start
        else:
            # EYES APPEAR OPEN: do NOT reset immediately! Use 0.25s hysteresis grace period
            if self.eye_closed_start is not None:
                if self.eye_open_start is None:
                    self.eye_open_start = moment
                open_duration = moment - self.eye_open_start

                if open_duration >= 0.25:
                    # Truly recovered open eyes
                    self.eye_closed_start = None
                    self.eye_open_start = None
                    closed_duration = 0.0
                else:
                    # Within grace period: continue accumulating closure duration
                    closed_duration = moment - self.eye_closed_start
            else:
                closed_duration = 0.0

        # 4. Yawn Duration Tracking
        yawn_duration = 0.0
        if mar is not None and mar > self.mar_threshold:
            if self.yawn_start is None:
                self.yawn_start = moment
            yawn_duration = moment - self.yawn_start
        else:
            self.yawn_start = None

        # 5. 3D Head Pose Kinematics (Perspective-n-Point)
        head_pose = estimate_head_pose(coords, frame.shape)

        # 6. Multi-Factor Automotive DMS Fatigue Fusion (NHTSA / Euro NCAP)
        dms_metrics = self.dms_engine.evaluate(
            ear=ear,
            mar=mar,
            closed_duration_s=closed_duration,
            yawn_duration_s=yawn_duration,
            head_pose=head_pose,
            now=moment,
        )

        severity = dms_metrics["severity"]
        hazard_type = dms_metrics["hazard_type"]
        fatigue_score = dms_metrics["fatigue_score"]
        primary_cause = dms_metrics["primary_cause"]
        perclos_pct = dms_metrics["perclos_pct"]
        calibration_status = dms_metrics["calibration_status"]

        # Indicator label
        indicator_label = (
            f"DMS Fatigue Index: {fatigue_score}% | "
            f"PERCLOS: {perclos_pct}% | "
            f"Pitch: {head_pose.get('pitch', 0.0)}° | "
            f"State: {primary_cause}"
        )

        return {
            "face_detected": True,
            "ear": None if ear is None else round(ear, 3),
            "mar": None if mar is None else round(mar, 3),
            "closed_duration_s": round(closed_duration, 2),
            "yawn_duration_s": round(yawn_duration, 2),
            "severity": severity,
            "hazard_type": hazard_type,
            "fatigue_score": fatigue_score,
            "primary_cause": primary_cause,
            "perclos_pct": perclos_pct,
            "calibration_status": calibration_status,
            "calibrated_threshold": dms_metrics.get("calibrated_threshold"),
            "head_pose": head_pose,
            "indicator_label": indicator_label,
            "landmarks": coords,
            "eye_points": {"left": left_pts, "right": right_pts},
            "mouth_points": [m_left, m_right, m_top, m_bottom],
            "inference_ms": self.last_inference_ms,
        }

