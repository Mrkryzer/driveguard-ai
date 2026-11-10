"""In-app notifications backed by the event log."""

from __future__ import annotations

from core.event_manager import EventManager


class NotificationManager:
    def __init__(self, events: EventManager):
        self.events = events

    def latest(self, limit: int = 8) -> list[dict]:
        return self.events.recent(limit=limit)
