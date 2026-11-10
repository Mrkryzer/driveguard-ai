"""Runtime status for the safety engine.

Phase 1 owns cameras, the GPS simulator, and module readiness. It does not
emit object, pothole, or driver detections.
"""

from __future__ import annotations

from core.config_manager import MODULE_KEYS, ConfigManager
from utils.camera import FrameGrabber, resolve_source
from utils.gps import GpsSimulator
from utils.helpers import module_readiness


class SafetyEngine:
    def __init__(self, config: ConfigManager):
        self.config = config
        self.forward = FrameGrabber("forward")
        self.cabin = FrameGrabber("cabin")
        self.gps = GpsSimulator.from_config(config.snapshot())

    def reload_gps(self) -> None:
        current = self.gps.snapshot()
        fresh = GpsSimulator.from_config(self.config.snapshot())
        fresh.track = current["track"]
        if current["running"]:
            fresh.start()
        self.gps = fresh

    def module_rows(self) -> list[dict]:
        enabled = self.config.modules()
        rows = []
        for name in MODULE_KEYS:
            ready, reason = module_readiness(name)
            rows.append(
                {
                    "name": name,
                    "enabled": bool(enabled.get(name)),
                    "ready": ready and bool(enabled.get(name)),
                    "reason": reason,
                }
            )
        return rows

    def start_camera(self, role: str) -> str | None:
        grabber = self.forward if role == "forward" else self.cabin
        source, error = resolve_source(self.config.snapshot(), role)
        if error:
            grabber.error = error
            return error
        width = int(self.config.snapshot()["performance"]["frame_width"])
        height = int(self.config.snapshot()["performance"]["frame_height"])
        grabber.start(source, width=width, height=height)
        return None

    def stop_camera(self, role: str) -> None:
        grabber = self.forward if role == "forward" else self.cabin
        grabber.stop()

    def camera_state(self, role: str) -> dict:
        grabber = self.forward if role == "forward" else self.cabin
        return grabber.snapshot()
