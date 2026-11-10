"""Track identity will come from Ultralytics BoT-SORT. No IDs are invented here."""


class TrackGate:
    """Remembers which track ids have already raised an alert."""

    def __init__(self):
        self._seen: set[str] = set()

    def first_time(self, track_id: str) -> bool:
        if track_id in self._seen:
            return False
        self._seen.add(track_id)
        return True
