"""Alert policy: priority, cooldown, voice, snapshot persistence, and event logging."""

from __future__ import annotations

from typing import Any

from alerts.voice_alert import PRIORITY, VoiceAlert
from core.event_manager import EventManager
from utils.helpers import save_snapshot


class AlertManager:
    def __init__(self, voice: VoiceAlert, events: EventManager):
        self.voice = voice
        self.events = events

    def test_voice(self, enabled: bool, vehicle_profile: str) -> tuple[bool, str]:
        accepted = self.voice.say("system", cooldown_s=2, enabled=enabled)
        if not enabled:
            return False, "Voice alerts are switched off in configuration."
        if not accepted:
            detail = self.voice.error or "The voice queue is busy or still inside its cooldown."
            return False, detail
        self.events.log_system("Voice alert test spoken.", vehicle_profile)
        return True, "Voice test queued."

    def dispatch_hazard(
        self,
        hazard_type: str,
        severity: str,
        vehicle_profile: str,
        cooldown_s: float = 6.0,
        voice_enabled: bool = True,
        confidence: float | None = None,
        details: dict | None = None,
        frame: Any = None,
        gps: dict | None = None,
        ear: float | None = None,
        mar: float | None = None,
        speed_kmh: float | None = None,
        track_id: str | None = None,
    ) -> bool:
        """Evaluate, speak voice warning, record snapshot, and log hazard to SQLite."""
        if severity not in ("danger", "caution"):
            return False

        # Select high-urgency spoken key based on specific hazard cause
        cause = details.get("primary_cause", "") if details else ""
        if cause == "MICRO_SLEEP":
            speech_key = "micro_sleep"
        elif cause == "HEAD_NOD_OFF":
            speech_key = "head_nod"
        elif cause == "INATTENTION_LOOKING_AWAY" or hazard_type == "distraction":
            speech_key = "distraction"
        elif hazard_type == "yawning" or cause == "PROLONGED_YAWN":
            speech_key = "yawning"
        else:
            speech_key = hazard_type

        # Safety-critical danger alert allows tighter 3.5s cooldown to prevent silence during emergencies
        effective_cooldown = min(cooldown_s, 3.5) if severity == "danger" else cooldown_s
        voice_spoken = self.voice.say(
            speech_key,
            cooldown_s=effective_cooldown,
            enabled=voice_enabled,
            is_danger=(severity == "danger"),
        )

        # If voice cooldown blocked this alert and it's caution, avoid duplicate event log spam
        if not voice_spoken and severity != "danger":
            return False

        # Save snapshot for danger or fresh caution alert
        snapshot_path = None
        if frame is not None and severity == "danger":
            snapshot_path = save_snapshot(frame, hazard_type)

        gps_info = gps or {}
        lat = gps_info.get("latitude")
        lon = gps_info.get("longitude")
        gps_src = gps_info.get("mode", "simulated")

        # Route to appropriate SQLite event table
        if hazard_type == "pothole":
            self.events.log_pothole(
                confidence=confidence,
                vehicle_profile=vehicle_profile,
                speed_kmh=speed_kmh,
                latitude=lat,
                longitude=lon,
                gps_source=gps_src,
                snapshot_path=snapshot_path,
                severity=severity,
                details=details,
            )
        elif hazard_type in ("drowsiness", "yawning"):
            self.events.log_driver(
                hazard_type=hazard_type,
                confidence=confidence,
                vehicle_profile=vehicle_profile,
                ear=ear,
                mar=mar,
                latitude=lat,
                longitude=lon,
                gps_source=gps_src,
                snapshot_path=snapshot_path,
                severity=severity,
                details=details,
            )
        else:
            self.events.log_detection(
                hazard_type=hazard_type,
                confidence=confidence,
                vehicle_profile=vehicle_profile,
                latitude=lat,
                longitude=lon,
                gps_source=gps_src,
                snapshot_path=snapshot_path,
                severity=severity,
                track_id=track_id,
                details=details,
            )

        return True

    @staticmethod
    def higher(left: str, right: str) -> str:
        return left if PRIORITY.get(left, 9) <= PRIORITY.get(right, 9) else right

