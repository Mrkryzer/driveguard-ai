"""Pose estimation for passenger head/hand window hazard monitoring."""

from __future__ import annotations

import logging
from pathlib import Path
import time
from typing import Any

import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

from modules.window_monitoring.boundary_analyzer import crossed_regions

logger = logging.getLogger(__name__)

# Complete facial and arm landmarks for robust intrusion tracking
HEAD_LANDMARKS = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10)  # Nose, eyes, ears, mouth
LEFT_ARM_LANDMARKS = (11, 13, 15, 17, 19, 21)       # Shoulder, elbow, wrist, pinky, index, thumb
RIGHT_ARM_LANDMARKS = (12, 14, 16, 18, 20, 22)      # Shoulder, elbow, wrist, pinky, index, thumb

# Skeletal connections for rendering passenger wireframe
POSE_CONNECTIONS = [
    (11, 12),  # Shoulders
    (11, 13), (13, 15),  # Left arm
    (12, 14), (14, 16),  # Right arm
    (15, 17), (15, 19), (15, 21),  # Left hand
    (16, 18), (16, 20), (16, 22),  # Right hand
    (11, 23), (12, 24), (23, 24),  # Torso and hips
    (0, 1), (1, 2), (2, 3), (3, 7),  # Left cranial
    (0, 4), (4, 5), (5, 6), (6, 8),  # Right cranial
    (9, 10),  # Oral boundary
]


class PoseDetector:
    def __init__(self, config: dict | None = None):
        cfg = config or {}
        wm_cfg = cfg.get("window_monitoring", {})
        # Balanced confidence threshold for robust detection across mobile and desktop feeds
        self.min_confidence = float(wm_cfg.get("min_pose_confidence", 0.25))
        self.regions = wm_cfg.get("regions", {
            "left": [[0.00, 0.05], [0.25, 0.05], [0.25, 0.98], [0.00, 0.98]],
            "right": [[0.75, 0.05], [1.00, 0.05], [1.00, 0.98], [0.75, 0.98]],
        })

        self.model_path = Path("models/pose_landmarker_lite.task")
        self.detector: Any = None
        self._error: str | None = None
        self.last_inference_ms: float = 0.0
        self.last_hazards: list[dict] = []
        self._init_detector()

    def _init_detector(self) -> None:
        if not self.model_path.exists():
            self._error = f"Model asset {self.model_path} not found."
            return
        try:
            base_options = python.BaseOptions(model_asset_path=str(self.model_path))
            options = vision.PoseLandmarkerOptions(
                base_options=base_options,
                num_poses=4,  # Detect multiple vehicle occupants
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

    def analyze(self, frame: np.ndarray, draw_image: np.ndarray | None = None) -> list[dict]:
        """Detect passenger pose landmarks, check for window boundary intrusions, and render overlays."""
        if self.detector is None or frame is None:
            if draw_image is not None:
                self._draw_window_regions(draw_image, active_regions=set())
            return []

        h, w = frame.shape[:2]
        t0 = time.perf_counter()
        try:
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
            result = self.detector.detect(mp_image)
        except Exception as exc:
            logger.warning(f"Pose detection error: {exc}")
            if draw_image is not None:
                self._draw_window_regions(draw_image, active_regions=set())
            return []
        finally:
            self.last_inference_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        active_regions: set[str] = set()
        hazards: list[dict] = []
        intruding_pixels: list[tuple[int, int]] = []

        if result.pose_landmarks:
            for person_idx, pose in enumerate(result.pose_landmarks):
                # 1. Check cranial head protrusion
                head_hits: set[str] = set()
                person_intruding_pts: list[tuple[int, int]] = []
                for idx in HEAD_LANDMARKS:
                    lm = pose[idx]
                    if lm.visibility is not None and lm.visibility < 0.20:
                        continue
                    hits = crossed_regions(lm.x, lm.y, self.regions)
                    if hits:
                        head_hits.update(hits)
                        px = int(np.clip(lm.x * w, 0, w - 1))
                        py = int(np.clip(lm.y * h, 0, h - 1))
                        person_intruding_pts.append((px, py))

                # 2. Check upper limb / hand / arm protrusion
                hand_hits: set[str] = set()
                for idx in LEFT_ARM_LANDMARKS + RIGHT_ARM_LANDMARKS:
                    lm = pose[idx]
                    if lm.visibility is not None and lm.visibility < 0.20:
                        continue
                    hits = crossed_regions(lm.x, lm.y, self.regions)
                    if hits:
                        hand_hits.update(hits)
                        px = int(np.clip(lm.x * w, 0, w - 1))
                        py = int(np.clip(lm.y * h, 0, h - 1))
                        person_intruding_pts.append((px, py))

                intruding_pixels.extend(person_intruding_pts)

                # Compute approximate bounding box for client overlay targeting
                valid_coords = [
                    (int(lm.x * w), int(lm.y * h))
                    for lm in pose
                    if (lm.visibility is None or lm.visibility > 0.15)
                ]
                box = None
                if valid_coords:
                    xs = [pt[0] for pt in valid_coords]
                    ys = [pt[1] for pt in valid_coords]
                    box = [max(0, min(xs)), max(0, min(ys)), min(w - 1, max(xs)), min(h - 1, max(ys))]

                # Head outside window is critical danger
                if head_hits:
                    region_name = list(head_hits)[0]
                    active_regions.add(region_name)
                    hazards.append({
                        "hazard_type": "window_head",
                        "person_idx": person_idx,
                        "region": region_name,
                        "severity": "danger",
                        "confidence": round(float(pose[0].presence or 0.88), 2),
                        "inference_ms": self.last_inference_ms,
                        "intruding_points": person_intruding_pts,
                        "box": box,
                    })
                # Hand outside window is caution/warning
                elif hand_hits:
                    region_name = list(hand_hits)[0]
                    active_regions.add(region_name)
                    hazards.append({
                        "hazard_type": "window_hand",
                        "person_idx": person_idx,
                        "region": region_name,
                        "severity": "caution",
                        "confidence": round(float(pose[15].presence or 0.85), 2),
                        "inference_ms": self.last_inference_ms,
                        "intruding_points": person_intruding_pts,
                        "box": box,
                    })

        self.last_hazards = hazards

        # Render complete visual feedback directly on the output frame
        if draw_image is not None:
            self._draw_window_regions(draw_image, active_regions)
            if result.pose_landmarks:
                self._draw_skeletons(draw_image, result.pose_landmarks, set(intruding_pixels))
            self._draw_hazard_banners(draw_image, hazards)

        return hazards

    def _draw_window_regions(self, image: np.ndarray, active_regions: set[str]) -> None:
        """Render semi-transparent restricted window polygons with real-time breach styling."""
        h, w = image.shape[:2]
        overlay = image.copy()

        for r_name, poly in self.regions.items():
            if len(poly) < 3:
                continue
            pts = np.array([[int(p[0] * w), int(p[1] * h)] for p in poly], dtype=np.int32)
            is_breached = r_name in active_regions

            # Red tint and border for breached windows; sleek cyan tint for safe zones
            fill_color = (0, 0, 240) if is_breached else (255, 180, 50)
            border_color = (0, 0, 255) if is_breached else (255, 210, 80)
            alpha = 0.28 if is_breached else 0.12

            cv2.fillPoly(overlay, [pts], fill_color)
            cv2.polylines(image, [pts], isClosed=True, color=border_color, thickness=2 if not is_breached else 3, lineType=cv2.LINE_AA)

            label = f"⚠️ INTRUSION: {r_name.upper()} WINDOW" if is_breached else f"Window Zone ({r_name.upper()})"
            text_pos = (pts[0][0] + 6, max(22, pts[0][1] - 8))
            cv2.putText(image, label, text_pos, cv2.FONT_HERSHEY_SIMPLEX, 0.44, border_color, 1, cv2.LINE_AA)

        cv2.addWeighted(overlay, 0.25, image, 0.75, 0, image)

    def _draw_skeletons(
        self,
        image: np.ndarray,
        poses: list[Any],
        intruding_set: set[tuple[int, int]],
    ) -> None:
        """Draw passenger skeletal wireframe with highlighted red intrusion points."""
        h, w = image.shape[:2]

        for pose in poses:
            # Draw skeletal connection lines
            for idx1, idx2 in POSE_CONNECTIONS:
                p1, p2 = pose[idx1], pose[idx2]
                if (p1.visibility is None or p1.visibility > 0.18) and (p2.visibility is None or p2.visibility > 0.18):
                    pt1 = (int(np.clip(p1.x * w, 0, w - 1)), int(np.clip(p1.y * h, 0, h - 1)))
                    pt2 = (int(np.clip(p2.x * w, 0, w - 1)), int(np.clip(p2.y * h, 0, h - 1)))
                    cv2.line(image, pt1, pt2, (0, 230, 118), 2, cv2.LINE_AA)

            # Draw joint keypoints
            for idx, lm in enumerate(pose):
                if lm.visibility is not None and lm.visibility < 0.18:
                    continue
                pt = (int(np.clip(lm.x * w, 0, w - 1)), int(np.clip(lm.y * h, 0, h - 1)))
                if pt in intruding_set:
                    # Pulsating double ring for intruding cranial/hand landmarks
                    cv2.circle(image, pt, 8, (0, 0, 255), -1)
                    cv2.circle(image, pt, 14, (0, 0, 255), 2, cv2.LINE_AA)
                elif idx in HEAD_LANDMARKS or idx in LEFT_ARM_LANDMARKS or idx in RIGHT_ARM_LANDMARKS:
                    cv2.circle(image, pt, 3, (0, 255, 200), -1)

    def _draw_hazard_banners(self, image: np.ndarray, hazards: list[dict]) -> None:
        """Draw high-contrast automotive safety alert banners across the lower viewport."""
        if not hazards:
            return
        h, w = image.shape[:2]
        for idx, h_item in enumerate(hazards):
            h_type = h_item["hazard_type"]
            reg = h_item.get("region", "WINDOW").upper()
            is_danger = h_item["severity"] == "danger"
            banner_bg = (0, 0, 230) if is_danger else (0, 140, 255)

            y_bottom = h - 15 - (idx * 34)
            y_top = y_bottom - 28
            cv2.rectangle(image, (12, y_top), (w - 12, y_bottom), banner_bg, -1)
            cv2.rectangle(image, (12, y_top), (w - 12, y_bottom), (255, 255, 255), 1, cv2.LINE_AA)

            if h_type == "window_head":
                txt = f"🚨 DANGER! PASSENGER HEAD OUTSIDE {reg} WINDOW — PULL IN IMMEDIATELY"
            else:
                txt = f"⚠️ CAUTION! PASSENGER HAND OUTSIDE {reg} WINDOW — KEEP LIMBS INSIDE"

            cv2.putText(image, txt, (22, y_bottom - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1, cv2.LINE_AA)
