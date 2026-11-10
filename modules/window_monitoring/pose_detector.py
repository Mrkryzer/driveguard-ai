"""Pose landmarks for window monitoring. Inference is not running in this build."""


class PoseDetector:
    def ready(self) -> tuple[bool, str]:
        return False, "MediaPipe pose is not running in this build."
