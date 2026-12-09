"""Configurable Prototype Risk Engine for DriveGuard AI.

IMPORTANT DISCLAIMER:
This engine computes a configurable heuristic prototype risk indicator
combining duration-filtered eye closure (EAR), PERCLOS, mouth aspect ratio (MAR),
head pose angles, and phone detections. It is NOT a medically or statistically
validated clinical risk score.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class SessionRiskState:
    phone_detected_start: float | None = None
    distraction_start: float | None = None
    last_event_logged_at: dict[str, float] = field(default_factory=dict)
    max_risk_score: float = 0.0
    smoothed_risk: float = 0.0


class RiskEngine:
    """Aggregates raw AI detections, applies temporal filtering, and classifies risk."""

    def __init__(self, settings: dict | None = None):
        self.settings = settings or {}
        self._sessions: dict[str, SessionRiskState] = {}

    def update_settings(self, settings: dict) -> None:
        self.settings = dict(settings)

    def reset_session(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def _state(self, session_id: str) -> SessionRiskState:
        if session_id not in self._sessions:
            self._sessions[session_id] = SessionRiskState()
        return self._sessions[session_id]

    def evaluate(
        self,
        session_id: str,
        face_res: dict,
        phone_detections: list[dict],
        now: float | None = None,
    ) -> dict:
        moment = time.monotonic() if now is None else now
        state = self._state(session_id)

        ear_close_s = float(self.settings.get("ear_close_seconds", 0.9))
        yawn_s_thr = float(self.settings.get("yawn_seconds", 0.9))
        yaw_thr_deg = float(self.settings.get("yaw_threshold_deg", 24.0))

        face_detected = bool(face_res.get("face_detected"))
        closed_dur = float(face_res.get("closed_duration_s") or 0.0)
        yawn_dur = float(face_res.get("yawn_duration_s") or 0.0)
        perclos = float(face_res.get("perclos_pct") or 0.0)
        head_pose = face_res.get("head_pose") or {}
        yaw = abs(float(head_pose.get("yaw") or 0.0))
        pitch = float(head_pose.get("pitch") or 0.0)
        nod_detected = bool(head_pose.get("nod_detected"))

        # Track distraction duration respecting configurable yaw threshold
        is_looking_away = face_detected and yaw > yaw_thr_deg
        if is_looking_away:
            if state.distraction_start is None:
                state.distraction_start = moment
            distraction_dur = moment - state.distraction_start
        else:
            state.distraction_start = None
            distraction_dur = 0.0

        # Track sustained phone presence (>= 0.4s avoids single-frame false glitches)
        phone_conf = max((float(p.get("confidence", 0.0)) for p in phone_detections), default=0.0)
        if phone_detections:
            if state.phone_detected_start is None:
                state.phone_detected_start = moment
            phone_dur = moment - state.phone_detected_start
        else:
            state.phone_detected_start = None
            phone_dur = 0.0

        # Heuristic Risk Score Components (0 to 100 prototype indicator)
        eye_component = min(50.0, (closed_dur / max(0.3, ear_close_s * 1.4)) * 50.0)
        perclos_component = min(20.0, (perclos / 25.0) * 20.0)
        nod_component = 20.0 if (nod_detected and closed_dur >= 0.4) else (10.0 if pitch < -16.0 else 0.0)
        yawn_component = min(15.0, (yawn_dur / max(0.4, yawn_s_thr * 1.3)) * 15.0)
        distraction_component = min(25.0, (distraction_dur / 2.5) * 25.0)
        phone_component = 35.0 if phone_dur >= 0.35 else (15.0 if phone_detections else 0.0)

        raw_risk = min(
            100.0,
            eye_component
            + perclos_component
            + nod_component
            + yawn_component
            + distraction_component
            + phone_component,
        )
        # Smooth upward rapidly, decay smoothly
        if raw_risk >= state.smoothed_risk:
            state.smoothed_risk = 0.75 * raw_risk + 0.25 * state.smoothed_risk
        else:
            state.smoothed_risk = 0.35 * raw_risk + 0.65 * state.smoothed_risk
        risk_score = round(state.smoothed_risk, 1)
        state.max_risk_score = max(state.max_risk_score, risk_score)

        # Determine active hazards & status
        active_events: list[dict] = []

        if nod_detected and closed_dur >= 0.45:
            active_events.append({
                "event_type": "HEAD_NOD_OFF",
                "label": "Head Nodding Off",
                "severity": "CRITICAL",
                "confidence": 0.92,
                "duration_s": round(closed_dur, 2),
                "action": "Pull over safely immediately and take a rest break.",
            })
        elif closed_dur >= ear_close_s:
            active_events.append({
                "event_type": "PROLONGED_EYE_CLOSURE",
                "label": "Prolonged Eye Closure (Micro-Sleep Risk)",
                "severity": "CRITICAL",
                "confidence": 0.94,
                "duration_s": round(closed_dur, 2),
                "action": "Wake alert! Stop the vehicle at a safe location and rest.",
            })
        elif closed_dur >= max(0.35, ear_close_s * 0.55):
            active_events.append({
                "event_type": "DROWSINESS",
                "label": "Early Eye Fatigue / Slow Blink",
                "severity": "WARNING",
                "confidence": 0.80,
                "duration_s": round(closed_dur, 2),
                "action": "Stay alert. Ventilate cabin or prepare for a break.",
            })

        if phone_dur >= 0.35:
            active_events.append({
                "event_type": "PHONE_USAGE",
                "label": "Mobile Phone Detected in Cabin",
                "severity": "CRITICAL",
                "confidence": round(phone_conf, 3),
                "duration_s": round(phone_dur, 2),
                "action": "Put away mobile phone and keep both hands on the wheel.",
            })

        if distraction_dur >= 1.5:
            active_events.append({
                "event_type": "DISTRACTION",
                "label": "Driver Looking Away from Road",
                "severity": "CRITICAL" if distraction_dur >= 3.0 else "WARNING",
                "confidence": 0.88,
                "duration_s": round(distraction_dur, 2),
                "action": "Keep eyes focused forward on the driving lane.",
            })

        if yawn_dur >= yawn_s_thr:
            active_events.append({
                "event_type": "YAWNING",
                "label": "Frequent / Prolonged Yawning",
                "severity": "WARNING",
                "confidence": 0.86,
                "duration_s": round(yawn_dur, 2),
                "action": "Signs of fatigue detected. Plan a rest stop soon.",
            })

        if any(e["severity"] == "CRITICAL" for e in active_events) or risk_score >= 65.0:
            driver_status = "CRITICAL"
        elif any(e["severity"] == "WARNING" for e in active_events) or risk_score >= 30.0:
            driver_status = "WARNING"
        else:
            driver_status = "NORMAL"

        # Deduplication filter for database logging (cooldown per event type)
        loggable_events: list[dict] = []
        for ev in active_events:
            ev_key = ev["event_type"]
            last_ts = state.last_event_logged_at.get(ev_key)
            cooldown = 4.0 if ev["severity"] == "CRITICAL" else 6.0
            if last_ts is None or (moment - last_ts) >= cooldown:
                state.last_event_logged_at[ev_key] = moment
                loggable_events.append(ev)

        return {
            "driver_status": driver_status,
            "risk_score": risk_score,
            "max_risk_score": round(state.max_risk_score, 1),
            "is_medical_prediction": False,
            "methodology": "Prototype heuristic risk indicator (not medically validated)",
            "active_events": active_events,
            "loggable_events": loggable_events,
            "distraction_duration_s": round(distraction_dur, 2),
            "phone_duration_s": round(phone_dur, 2),
        }
