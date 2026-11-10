"""Driver face detector. Landmark inference is not running in this build."""


class FaceDetector:
    def ready(self) -> tuple[bool, str]:
        return False, "MediaPipe face landmarks are not running in this build."
