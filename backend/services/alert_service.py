"""Alert deduplication, severity classification, and persistence service."""

from __future__ import annotations

import time
from backend.database.sqlite_db import DMSDatabase


class AlertService:
    """Prevents repeated alert fatigue for continuous events and persists to SQLite."""

    def __init__(self, db: DMSDatabase):
        self.db = db
        self._last_alert_time: dict[tuple[str, str], float] = {}

    def process_events(
        self,
        session_id: str,
        timestamp: str,
        risk_result: dict,
        face_res: dict,
        now: float | None = None,
    ) -> dict | None:
        moment = time.monotonic() if now is None else now
        active_events = risk_result.get("active_events") or []
        loggable_events = risk_result.get("loggable_events") or []
        risk_score = float(risk_result.get("risk_score", 0.0))

        head_pose = face_res.get("head_pose") or {}

        # Persist deduplicated detection events
        for ev in loggable_events:
            self.db.record_detection_event(
                session_id=session_id,
                event_type=ev["event_type"],
                severity=ev["severity"],
                confidence=ev["confidence"],
                ear=face_res.get("ear"),
                mar=face_res.get("mar"),
                head_pitch=head_pose.get("pitch"),
                head_yaw=head_pose.get("yaw"),
                duration_s=ev.get("duration_s", 0.0),
                risk_score=risk_score,
                metadata={"label": ev["label"], "action": ev["action"]},
                timestamp=timestamp,
            )

        if not active_events:
            return None

        # Choose highest-severity event for immediate UI/audio alert notification
        primary = sorted(
            active_events,
            key=lambda e: (0 if e["severity"] == "CRITICAL" else 1, -float(e["confidence"])),
        )[0]

        dedup_key = (session_id, primary["event_type"])
        cooldown = 5.0 if primary["severity"] == "CRITICAL" else 8.0
        last_sent = self._last_alert_time.get(dedup_key)

        should_emit = last_sent is None or (moment - last_sent) >= cooldown
        if not should_emit:
            return None

        self._last_alert_time[dedup_key] = moment
        alert_id = self.db.record_alert(
            session_id=session_id,
            event_name=primary["label"],
            severity=primary["severity"],
            confidence=primary["confidence"],
            recommended_action=primary["action"],
            risk_score=risk_score,
            metadata={"event_type": primary["event_type"], "duration_s": primary.get("duration_s", 0.0)},
            timestamp=timestamp,
        )

        return {
            "id": alert_id,
            "session_id": session_id,
            "timestamp": timestamp,
            "event_type": primary["event_type"],
            "event_name": primary["label"],
            "severity": primary["severity"],
            "confidence": primary["confidence"],
            "recommended_action": primary["action"],
            "risk_score": risk_score,
        }
