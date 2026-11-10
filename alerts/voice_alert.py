"""Local voice alerts. One speaker thread, with cooldowns."""

from __future__ import annotations

import queue
import threading
import time

def cooldown_elapsed(previous: float | None, now: float, cooldown_s: float) -> bool:
    if cooldown_s <= 0 or previous is None:
        return True
    return now - previous >= cooldown_s


MESSAGES = {
    "vehicle_approaching": "Warning! Vehicle approaching.",
    "pothole": "Caution! Pothole detected ahead.",
    "drowsiness": "Driver drowsiness detected. Please stay alert.",
    "window_head": "Warning! Passenger head detected outside window.",
    "window_hand": "Warning! Hand detected outside window.",
    "system": "DriveGuard voice alerts are active.",
}

PRIORITY = {"danger": 0, "caution": 1, "info": 2}


class VoiceAlert:
    def __init__(self):
        self.queue: queue.Queue = queue.Queue(maxsize=3)
        self._last: dict[str, float] = {}
        self._lock = threading.Lock()
        self.error: str | None = None
        self.spoken: list[str] = []
        self._thread = threading.Thread(target=self._loop, name="driveguard-voice", daemon=True)
        self._thread.start()

    def allow(self, key: str, cooldown_s: float, now: float | None = None) -> bool:
        moment = time.monotonic() if now is None else now
        with self._lock:
            previous = self._last.get(key)
            if not cooldown_elapsed(previous, moment, cooldown_s):
                return False
            self._last[key] = moment
            return True

    def say(self, key: str, cooldown_s: float = 0, enabled: bool = True) -> bool:
        if not enabled:
            return False
        if cooldown_s and not self.allow(key, cooldown_s):
            return False
        text = MESSAGES.get(key, key)
        try:
            self.queue.put_nowait(text)
        except queue.Full:
            return False
        return True

    def _loop(self) -> None:
        try:
            import platform
            if platform.system() == "Windows":
                try:
                    import pythoncom
                    pythoncom.CoInitialize()
                except Exception:
                    pass
            import pyttsx3
        except Exception as exc:
            self.error = f"pyttsx3 is not available ({exc})."
            return
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", 165)
        except Exception as exc:
            self.error = f"The speech engine failed to start ({exc})."
            return
        while True:
            text = self.queue.get()
            try:
                engine.say(text)
                engine.runAndWait()
                self.spoken.append(text)
                self.spoken = self.spoken[-20:]
            except Exception as exc:
                self.error = f"Speech failed ({exc})."
