"""Alert policy: priority, cooldown, voice, and the event log."""

from __future__ import annotations

from alerts.voice_alert import PRIORITY, VoiceAlert
from core.event_manager import EventManager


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

    @staticmethod
    def higher(left: str, right: str) -> str:
        return left if PRIORITY.get(left, 9) <= PRIORITY.get(right, 9) else right
