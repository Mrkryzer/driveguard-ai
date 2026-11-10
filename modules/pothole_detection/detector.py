"""Pothole detector placeholder. It refuses to return detections."""


class PotholeDetector:
    def __init__(self, settings: dict):
        self.settings = settings

    def ready(self) -> tuple[bool, str]:
        return False, "Pothole weights are not loaded in this build."
