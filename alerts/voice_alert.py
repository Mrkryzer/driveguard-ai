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
    "vehicle_approaching": "Warning! Collision hazard ahead!",
    "pothole": "Caution! Road distress ahead.",
    "drowsiness": "Wake up! Driver drowsiness detected!",
    "micro_sleep": "Danger! Wake up! Micro sleep detected! Eyes on the road!",
    "head_nod": "Danger! Head drop detected! Wake up!",
    "distraction": "Caution! Driver inattention, look ahead!",
    "yawning": "Caution! Frequent yawning detected. Consider a rest stop.",
    "window_head": "Danger! Passenger head outside window!",
    "window_hand": "Warning! Hand detected outside window!",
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

    def say(
        self,
        key: str,
        cooldown_s: float = 0,
        enabled: bool = True,
        custom_text: str | None = None,
        is_danger: bool = False,
    ) -> bool:
        if not enabled:
            return False
        if cooldown_s and not self.allow(key, cooldown_s):
            return False
        text = custom_text or MESSAGES.get(key, key)
        try:
            self.queue.put_nowait((text, is_danger))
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
            # Set maximum volume and crisp tempo for driver attention
            engine.setProperty("volume", 1.0)
            engine.setProperty("rate", 185)
        except Exception as exc:
            self.error = f"The speech engine failed to start ({exc})."
            return

        while True:
            item = self.queue.get()
            if isinstance(item, tuple):
                text, is_danger = item
            else:
                text, is_danger = item, False

            # Sound sharp audible chime before speech alert on Windows
            try:
                import winsound
                if is_danger or any(w in text.lower() for w in ("danger", "wake up", "micro")):
                    # High-intensity emergency double-beep
                    winsound.Beep(1200, 100)
                    winsound.Beep(1800, 160)
                else:
                    # Single caution chime
                    winsound.Beep(950, 110)
            except Exception:
                pass

            try:
                engine.say(text)
                engine.runAndWait()
                self.spoken.append(text)
                self.spoken = self.spoken[-20:]
            except Exception as exc:
                self.error = f"Speech failed ({exc})."
