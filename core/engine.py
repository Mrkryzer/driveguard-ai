"""Runtime safety engine coordinating camera capture, GPS, AI inference, and alert dispatch."""

from __future__ import annotations

import logging
import os
from pathlib import Path
import threading
import time
from typing import Any

# Ensure Ultralytics isolates its runtime settings in workspace to avoid Windows sandbox EPERM
os.environ.setdefault("YOLO_CONFIG_DIR", str(Path(__file__).resolve().parents[1] / ".yolo"))

import cv2
import numpy as np

from core.config_manager import MODULE_KEYS, ConfigManager
from modules.drowsiness_detection.face_detector import FaceDetector
from modules.object_detection.detector import ObjectDetector
from modules.pothole_detection.detector import PotholeDetector
from modules.window_monitoring.pose_detector import PoseDetector
from utils.camera import FrameGrabber, resolve_source
from utils.gps import GpsSimulator
from utils.helpers import draw_polygon

logger = logging.getLogger(__name__)


class SafetyEngine:
    def __init__(self, config: ConfigManager, alerts: Any = None):
        self.config = config
        self.alerts = alerts
        self.forward = FrameGrabber("forward")
        self.cabin = FrameGrabber("cabin")
        self.gps = GpsSimulator.from_config(config.snapshot())

        self._lock = threading.RLock()

        # Initialize AI Detectors
        cfg_snap = config.snapshot()
        self.object_detector = ObjectDetector(cfg_snap)
        self.pothole_detector = PotholeDetector(cfg_snap)
        self.face_detector = FaceDetector(cfg_snap)
        self.pose_detector = PoseDetector(cfg_snap)

        # Processed frame cache
        self._latest_forward_annotated = None
        self._latest_forward_hazards: list[dict] = []
        self._latest_cabin_annotated = None
        self._latest_cabin_hazards: list[dict] = []
        self._last_forward_frame_id = -1
        self._last_cabin_frame_id = -1

    def set_alert_manager(self, alerts: Any) -> None:
        self.alerts = alerts

    def reload_gps(self) -> None:
        current = self.gps.snapshot()
        fresh = GpsSimulator.from_config(self.config.snapshot())
        fresh.track = current["track"]
        if current["running"]:
            fresh.start()
        self.gps = fresh

    def module_rows(self) -> list[dict]:
        enabled = self.config.modules()
        detectors = {
            "object_detection": self.object_detector,
            "pothole_detection": self.pothole_detector,
            "window_monitoring": self.pose_detector,
            "drowsiness_detection": self.face_detector,
        }
        rows = []
        for name in MODULE_KEYS:
            det = detectors.get(name)
            if det is not None:
                ready, reason = det.ready()
            else:
                ready, reason = False, "Detector not instantiated."
            is_enabled = bool(enabled.get(name))
            rows.append(
                {
                    "name": name,
                    "enabled": is_enabled,
                    "ready": ready and is_enabled,
                    "reason": reason if is_enabled else "Disabled in active vehicle profile.",
                }
            )
        return rows

    def start_camera(self, role: str) -> str | None:
        grabber = self.forward if role == "forward" else self.cabin
        source, error = resolve_source(self.config.snapshot(), role)
        if error:
            grabber.error = error
            return error
        width = int(self.config.snapshot()["performance"]["frame_width"])
        height = int(self.config.snapshot()["performance"]["frame_height"])
        grabber.start(source, width=width, height=height)
        return None

    def stop_camera(self, role: str) -> None:
        grabber = self.forward if role == "forward" else self.cabin
        grabber.stop()

    def camera_state(self, role: str) -> dict:
        grabber = self.forward if role == "forward" else self.cabin
        base = grabber.snapshot()
        raw_frame = base["frame"]

        if raw_frame is None:
            base["annotated"] = None
            base["hazards"] = []
            return base

        with self._lock:
            try:
                if role == "forward":
                    if base["frames"] != self._last_forward_frame_id:
                        annotated, hazards = self._process_forward(raw_frame)
                        self._latest_forward_annotated = annotated
                        self._latest_forward_hazards = hazards
                        self._last_forward_frame_id = base["frames"]
                    base["annotated"] = self._latest_forward_annotated
                    base["hazards"] = self._latest_forward_hazards
                else:
                    if base["frames"] != self._last_cabin_frame_id:
                        annotated, hazards = self._process_cabin(raw_frame)
                        self._latest_cabin_annotated = annotated
                        self._latest_cabin_hazards = hazards
                        self._last_cabin_frame_id = base["frames"]
                    base["annotated"] = self._latest_cabin_annotated
                    base["hazards"] = self._latest_cabin_hazards
            except Exception as exc:
                logger.error(f"[SafetyEngine] Error processing {role} camera frame: {exc}", exc_info=True)
                print(f"[DriveGuard CRASH GUARD] SafetyEngine {role} frame error: {exc}")
                base["annotated"] = raw_frame
                base["hazards"] = []

        return base

    def _process_forward(self, frame: np.ndarray) -> tuple[np.ndarray, list[dict]]:
        image = frame.copy()
        h, w = image.shape[:2]
        cfg = self.config.snapshot()
        modules_cfg = cfg.get("modules", {})
        vehicle_profile = cfg.get("vehicle_type", "bus")
        alerts_cfg = cfg.get("alerts", {})
        voice_enabled = bool(alerts_cfg.get("voice_alerts", True))
        cooldowns = alerts_cfg.get("cooldown_seconds", {})

        # Step GPS
        gps_state = self.gps.step()
        speed_kmh = float(gps_state.get("speed_kmh", 40.0))

        # Draw Warning & Critical Zones
        zones = cfg.get("object_detection", {})
        if zones.get("warning_zone"):
            draw_polygon(image, zones["warning_zone"], (255, 190, 80), "Caution Zone")
        if zones.get("critical_zone"):
            draw_polygon(image, zones["critical_zone"], (60, 60, 240), "Critical Zone")

        hazards = []

        # 1. Surrounding Object Detection
        if modules_cfg.get("object_detection", True):
            try:
                obj_results = self.object_detector.detect(frame)
                for item in obj_results:
                    hazards.append(item)
                    box = item["box"]
                    x1, y1, x2, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
                    sev = item["severity"]
                    color = (0, 0, 255) if sev == "danger" else ((0, 215, 255) if sev == "caution" else (0, 255, 0))

                    # Draw bounding box
                    cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)

                    # Label text
                    dist_str = f"{item['distance_m']}m" if item["distance_m"] is not None else "~"
                    tag = f"{item['class_name']} · {dist_str}"
                    cv2.putText(image, tag, (x1, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2, cv2.LINE_AA)

                    # Dispatch alert if danger/caution
                    if self.alerts is not None and sev in ("danger", "caution"):
                        self.alerts.dispatch_hazard(
                            hazard_type=item["hazard_type"],
                            severity=sev,
                            vehicle_profile=vehicle_profile,
                            cooldown_s=float(cooldowns.get("object", 8)),
                            voice_enabled=voice_enabled,
                            confidence=item["confidence"],
                            details={"distance_m": item["distance_m"], "class": item["class_name"]},
                            frame=frame,
                            gps=gps_state,
                            track_id=item.get("track_id"),
                        )
            except Exception as exc:
                logger.error(f"[ObjectDetection] Frame processing error: {exc}", exc_info=True)
                print(f"[DriveGuard CRASH GUARD] Object Detection failed on frame: {exc}")

        # 2. Pothole & Road Distress Detection
        if modules_cfg.get("pothole_detection", True):
            try:
                pothole_results = self.pothole_detector.detect(frame, speed_kmh=speed_kmh)
                for item in pothole_results:
                    hazards.append(item)
                    box = item["box"]
                    x1, y1, x2, y2 = int(box[0]), int(box[1]), int(box[2]), int(box[3])
                    sev = item["severity"]
                    color = (0, 0, 255) if sev == "danger" else (0, 165, 255)

                    cv2.rectangle(image, (x1, y1), (x2, y2), color, 2)
                    ttc_str = f"{item['ttc_s']}s" if item["ttc_s"] is not None else "~"
                    tag = f"{item.get('class_name', 'POTHOLE').upper()} · {item['distance_m']}m (TTC {ttc_str})"
                    cv2.putText(image, tag, (x1, max(20, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 2, cv2.LINE_AA)

                    if self.alerts is not None and sev in ("danger", "caution"):
                        self.alerts.dispatch_hazard(
                            hazard_type="pothole",
                            severity=sev,
                            vehicle_profile=vehicle_profile,
                            cooldown_s=float(cooldowns.get("pothole", 6)),
                            voice_enabled=voice_enabled,
                            confidence=item["confidence"],
                            details={"distance_m": item["distance_m"], "ttc_s": item["ttc_s"], "speed_kmh": speed_kmh},
                            frame=frame,
                            gps=gps_state,
                            speed_kmh=speed_kmh,
                        )
            except Exception as exc:
                logger.error(f"[PotholeDetection] Frame processing error: {exc}", exc_info=True)
                print(f"[DriveGuard CRASH GUARD] Pothole Detection failed on frame: {exc}")

        return image, hazards

    def _process_cabin(self, frame: np.ndarray) -> tuple[np.ndarray, list[dict]]:
        image = frame.copy()
        h, w = image.shape[:2]
        cfg = self.config.snapshot()
        modules_cfg = cfg.get("modules", {})
        vehicle_profile = cfg.get("vehicle_type", "bus")
        alerts_cfg = cfg.get("alerts", {})
        voice_enabled = bool(alerts_cfg.get("voice_alerts", True))
        cooldowns = alerts_cfg.get("cooldown_seconds", {})

        hazards = []

        # Draw Window Boundary Regions
        wm_cfg = cfg.get("window_monitoring", {})
        regions = wm_cfg.get("regions", {})
        for r_name, r_poly in regions.items():
            draw_polygon(image, r_poly, (255, 120, 120), f"Window ({r_name})")

        # 1. Driver Drowsiness & Yawn Detection
        if modules_cfg.get("drowsiness_detection", True):
            try:
                drowsy_result = self.face_detector.analyze(frame)
                if drowsy_result["face_detected"]:
                    # Draw eye landmarks
                    eyes = drowsy_result.get("eye_points") or {}
                    for eye_pts in (eyes.get("left") or []) + (eyes.get("right") or []):
                        cv2.circle(image, (int(eye_pts[0]), int(eye_pts[1])), 2, (0, 255, 255), -1)

                    # Draw mouth landmarks
                    for m_pt in drowsy_result.get("mouth_points") or []:
                        cv2.circle(image, (int(m_pt[0]), int(m_pt[1])), 2, (255, 120, 0), -1)

                    ear_val = drowsy_result.get("ear")
                    mar_val = drowsy_result.get("mar")
                    sev = drowsy_result.get("severity", "safe")
                    hazard_type = drowsy_result.get("hazard_type")
                    fatigue_score = drowsy_result.get("fatigue_score", 0)
                    primary_cause = drowsy_result.get("primary_cause", "ATTENTIVE")
                    perclos_pct = drowsy_result.get("perclos_pct", 0.0)
                    cal_status = drowsy_result.get("calibration_status", "")
                    cal_thr = drowsy_result.get("calibrated_threshold", self.face_detector.ear_threshold)
                    head_pose = drowsy_result.get("head_pose", {})

                    # 3D Gaze Vector (solvePnP projected ray)
                    if head_pose.get("success") and head_pose.get("nose_endpoint"):
                        coords = drowsy_result.get("landmarks") or []
                        if len(coords) > 1:
                            nose_pt = (int(coords[1][0]), int(coords[1][1]))
                            end_pt = head_pose["nose_endpoint"]
                            gaze_color = (0, 0, 255) if (sev == "danger" or head_pose.get("nod_detected") or head_pose.get("distracted")) else ((0, 165, 255) if sev == "caution" else (255, 220, 0))
                            cv2.arrowedLine(image, nose_pt, end_pt, gaze_color, 2, tipLength=0.25)

                    # Automotive DMS Telemetry Overlay
                    banner_color = (0, 230, 118) if sev == "safe" else ((0, 165, 255) if sev == "caution" else (0, 0, 255))
                    cv2.putText(image, f"DMS FATIGUE: {fatigue_score}% [{primary_cause}]", (20, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.65, banner_color, 2, cv2.LINE_AA)
                    cv2.putText(image, f"PERCLOS: {perclos_pct}% | EAR: {ear_val} (Thr {cal_thr}) | MAR: {mar_val}", (20, 52), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (220, 220, 220), 1, cv2.LINE_AA)
                    cv2.putText(image, f"Pose: P:{head_pose.get('pitch', 0.0)}deg Y:{head_pose.get('yaw', 0.0)}deg | {cal_status}", (20, 72), cv2.FONT_HERSHEY_SIMPLEX, 0.44, (180, 240, 255), 1, cv2.LINE_AA)

                    # Store structured cabin telemetry for client dashboards
                    self.last_cabin_telemetry = {
                        "face_detected": True,
                        "ear": ear_val,
                        "mar": mar_val,
                        "severity": sev,
                        "hazard_type": hazard_type,
                        "fatigue_score": fatigue_score,
                        "primary_cause": primary_cause,
                        "perclos_pct": perclos_pct,
                        "cal_status": cal_status,
                        "cal_thr": cal_thr,
                        "pitch": head_pose.get("pitch", 0.0),
                        "yaw": head_pose.get("yaw", 0.0),
                    }

                    if hazard_type and sev in ("danger", "caution"):
                        hazards.append({
                            "hazard_type": hazard_type,
                            "severity": sev,
                            "fatigue_score": fatigue_score,
                            "primary_cause": primary_cause,
                            "perclos_pct": perclos_pct,
                            "ear": ear_val,
                            "mar": mar_val,
                            "closed_duration_s": drowsy_result.get("closed_duration_s"),
                            "pitch": head_pose.get("pitch", 0.0),
                            "yaw": head_pose.get("yaw", 0.0),
                        })
                        if self.alerts is not None:
                            drowsy_cooldown = 3.5 if sev == "danger" else float(cooldowns.get("drowsiness", 5.0))
                            self.alerts.dispatch_hazard(
                                hazard_type=hazard_type,
                                severity=sev,
                                vehicle_profile=vehicle_profile,
                                cooldown_s=drowsy_cooldown,
                                voice_enabled=voice_enabled,
                                confidence=0.9,
                                ear=ear_val,
                                mar=mar_val,
                                details={
                                    "fatigue_score": fatigue_score,
                                    "primary_cause": primary_cause,
                                    "perclos_pct": perclos_pct,
                                    "closed_duration_s": drowsy_result.get("closed_duration_s"),
                                },
                                frame=frame,
                            )
                else:
                    self.last_cabin_telemetry = {
                        "face_detected": False,
                        "ear": None,
                        "mar": None,
                        "severity": "safe",
                        "hazard_type": None,
                        "fatigue_score": 0,
                        "primary_cause": "NO_FACE",
                        "perclos_pct": 0.0,
                        "cal_status": "SEARCHING",
                        "cal_thr": self.face_detector.ear_threshold,
                        "pitch": 0.0,
                        "yaw": 0.0,
                    }
            except Exception as exc:
                logger.error(f"[DrowsinessDetection] Frame processing error: {exc}", exc_info=True)
                print(f"[DriveGuard CRASH GUARD] Drowsiness Detection failed on frame: {exc}")

        # 2. Passenger Window Hazard Monitoring
        if modules_cfg.get("window_monitoring", True):
            try:
                pose_hazards = self.pose_detector.analyze(frame)
                for hazard in pose_hazards:
                    hazards.append(hazard)
                    h_type = hazard["hazard_type"]
                    sev = hazard["severity"]
                    region = hazard.get("region", "window")

                    # Banner warning on image
                    msg = f"WINDOW HAZARD: {h_type.upper()} IN {region.upper()}"
                    cv2.putText(image, msg, (20, h - 25), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)

                    if self.alerts is not None:
                        self.alerts.dispatch_hazard(
                            hazard_type=h_type,
                            severity=sev,
                            vehicle_profile=vehicle_profile,
                            cooldown_s=float(cooldowns.get("window", 8)),
                            voice_enabled=voice_enabled,
                            confidence=hazard.get("confidence", 0.85),
                            details={"region": region, "person": hazard.get("person_idx", 0)},
                            frame=frame,
                        )
            except Exception as exc:
                logger.error(f"[WindowMonitoring] Frame processing error: {exc}", exc_info=True)
                print(f"[DriveGuard CRASH GUARD] Window Monitoring failed on frame: {exc}")

        return image, hazards

