"""Automotive-Grade DMS Analyzer: Dynamic Calibration, PERCLOS, and Unified Fatigue Index.

Complies with NHTSA / Euro NCAP driver monitoring principles:
1. Dynamic individual baseline calibration (adapts to unique eye anatomy).
2. PERCLOS metric (Percentage of Eye Closure over rolling 150-frame buffer).
3. Multi-factor fatigue fusion score (0% Alert -> 100% Critical Micro-Sleep).
"""

from __future__ import annotations

from collections import deque
import statistics
import time


class BaselineCalibrator:
    """Calibrates driver's natural open-eye EAR over initial frames to prevent false alarms."""

    def __init__(self, target_samples: int = 20):
        self.target_samples = target_samples
        self.samples: list[float] = []
        self.baseline_ear: float = 0.30
        self.calibrated: bool = False
        self.threshold: float = 0.235

    def update(self, ear: float | None, is_looking_forward: bool = True) -> float:
        """Add sample if eyes are open and face is looking forward."""
        if ear is None or ear < 0.20 or not is_looking_forward:
            return self.threshold

        if not self.calibrated:
            self.samples.append(ear)
            if len(self.samples) >= self.target_samples:
                # Use median for robustness against outliers / blinks
                self.baseline_ear = round(float(statistics.median(self.samples)), 3)
                # Automotive standard: 78% of open-eye baseline represents closure
                dynamic_thr = self.baseline_ear * 0.78
                self.threshold = round(max(0.205, min(0.275, dynamic_thr)), 3)
                self.calibrated = True

        return self.threshold

    def status(self) -> str:
        if self.calibrated:
            return f"CALIBRATED (Base: {self.baseline_ear:.3f}, Thr: {self.threshold:.3f})"
        return f"CALIBRATING ({len(self.samples)}/{self.target_samples})"


class PerclosTracker:
    """NHTSA standard: tracks Percentage of Eye Closure over a rolling time window."""

    def __init__(self, window_size: int = 150):
        self.window_size = window_size
        self.history: deque[int] = deque(maxlen=window_size)

    def record(self, is_closed: bool) -> float:
        self.history.append(1 if is_closed else 0)
        if not self.history:
            return 0.0
        # Return percentage (0.0 to 100.0%)
        return round((sum(self.history) / len(self.history)) * 100.0, 1)

    def value(self) -> float:
        if not self.history:
            return 0.0
        return round((sum(self.history) / len(self.history)) * 100.0, 1)


class DMSFatigueEngine:
    """Fuses eye closure, PERCLOS, head nod-off, yawns, and gaze into a 0-100% fatigue score."""

    def __init__(self):
        self.calibrator = BaselineCalibrator()
        self.perclos = PerclosTracker()
        self.distraction_start: float | None = None

    def evaluate(
        self,
        ear: float | None,
        mar: float | None,
        closed_duration_s: float,
        yawn_duration_s: float,
        head_pose: dict,
        now: float | None = None,
    ) -> dict:
        moment = time.monotonic() if now is None else now

        pitch = head_pose.get("pitch", 0.0)
        yaw = head_pose.get("yaw", 0.0)
        nod_detected = head_pose.get("nod_detected", False)
        distracted = head_pose.get("distracted", False)

        # 1. Update personalized baseline
        is_looking_forward = not nod_detected and not distracted
        effective_threshold = self.calibrator.update(ear, is_looking_forward)

        # 2. Update PERCLOS
        is_closed = ear is not None and ear < effective_threshold
        perclos_val = self.perclos.record(is_closed)

        # 3. Track distraction duration (looking away from road)
        distraction_duration = 0.0
        if distracted:
            if self.distraction_start is None:
                self.distraction_start = moment
            distraction_duration = moment - self.distraction_start
        else:
            self.distraction_start = None

        # 4. Multi-Factor Fusion Score (0 - 100%)
        # A. Eye closure component (up to 45 pts)
        closure_pts = min(45.0, (closed_duration_s / 1.5) * 45.0)

        # B. PERCLOS component (NHTSA standard: >15% is severe, up to 25 pts)
        perclos_pts = min(25.0, (perclos_val / 20.0) * 25.0)

        # C. Head nod component (chin drop / nodding off: up to 20 pts)
        nod_pts = 0.0
        if pitch < -16.0:
            nod_pts = min(20.0, (abs(pitch) - 16.0) * 1.5)

        # D. Yawn component (up to 15 pts)
        yawn_pts = min(15.0, (yawn_duration_s / 1.2) * 15.0)

        # E. Distraction component (up to 20 pts)
        distraction_pts = min(20.0, (distraction_duration / 2.5) * 20.0)

        total_score = round(min(100.0, closure_pts + perclos_pts + nod_pts + yawn_pts + distraction_pts))

        # Severity categorization (Euro NCAP / NHTSA rapid response)
        primary_cause = "NORMAL"
        if nod_detected and closed_duration_s >= 0.5:
            severity = "danger"
            hazard_type = "drowsiness"
            primary_cause = "HEAD_NOD_OFF"
        elif closed_duration_s >= 0.9:
            severity = "danger"
            hazard_type = "drowsiness"
            primary_cause = "MICRO_SLEEP"
        elif total_score >= 55.0:
            severity = "danger"
            hazard_type = "drowsiness"
            primary_cause = "CRITICAL_FATIGUE"
        elif distraction_duration >= 2.0:
            severity = "caution"
            hazard_type = "distraction"
            primary_cause = "INATTENTION_LOOKING_AWAY"
        elif closed_duration_s >= 0.5 or perclos_val >= 15.0:
            severity = "caution"
            hazard_type = "drowsiness"
            primary_cause = "EYE_FATIGUE"
        elif yawn_duration_s >= 0.8:
            severity = "caution"
            hazard_type = "yawning"
            primary_cause = "PROLONGED_YAWN"
        elif total_score >= 30.0:
            severity = "caution"
            hazard_type = "drowsiness"
            primary_cause = "FATIGUE_ACCUMULATION"
        else:
            severity = "safe"
            hazard_type = None
            primary_cause = "ATTENTIVE"

        return {
            "fatigue_score": total_score,
            "severity": severity,
            "hazard_type": hazard_type,
            "primary_cause": primary_cause,
            "perclos_pct": perclos_val,
            "calibration_status": self.calibrator.status(),
            "calibrated_threshold": effective_threshold,
            "baseline_ear": self.calibrator.baseline_ear,
            "nod_detected": nod_detected,
            "distraction_s": round(distraction_duration, 1),
        }
