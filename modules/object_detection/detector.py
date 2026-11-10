"""Surrounding object detection.

Inference is intentionally not started in the foundation build. Calling this
class must not produce boxes.
"""

from __future__ import annotations

COCO_LABELS = {
    0: "person",
    1: "bicycle",
    2: "car",
    3: "motorcycle",
    5: "bus",
    7: "truck",
    9: "traffic light",
    11: "stop sign",
}


class ObjectDetector:
    def __init__(self, settings: dict):
        self.settings = settings

    def ready(self) -> tuple[bool, str]:
        return False, "YOLOv8 inference is not wired in this build."
