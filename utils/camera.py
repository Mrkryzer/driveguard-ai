"""Camera capture that reports failure instead of inventing frames."""

from __future__ import annotations

import threading
import time
from typing import Any

import cv2


class FrameGrabber:
    def __init__(self, name: str):
        self.name = name
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.frame = None
        self.error: str | None = None
        self.fps = 0.0
        self.running = False
        self.source: Any = None
        self.frames = 0

    def start(self, source: Any, width: int = 640, height: int = 480) -> None:
        self.stop()
        self._stop.clear()
        with self._lock:
            self.error = None
            self.frame = None
            self.fps = 0.0
            self.frames = 0
            self.source = source
            self.running = True
        self._thread = threading.Thread(
            target=self._loop,
            args=(source, width, height),
            name=f"driveguard-{self.name}",
            daemon=True,
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=2.0)
        self._thread = None
        with self._lock:
            self.running = False

    def snapshot(self) -> dict:
        with self._lock:
            frame = None if self.frame is None else self.frame.copy()
            return {
                "name": self.name,
                "running": self.running,
                "fps": round(self.fps, 1),
                "frames": self.frames,
                "error": self.error,
                "source": self.source,
                "frame": frame,
            }

    def _loop(self, source: Any, width: int, height: int) -> None:
        capture = _open(source, width, height)
        if capture is None or not capture.isOpened():
            with self._lock:
                self.error = f"Could not open {self.name} source {source!r}."
                self.running = False
            if capture is not None:
                capture.release()
            return
        last = time.perf_counter()
        ticks = 0
        window_start = last
        try:
            while not self._stop.is_set():
                ok, frame = capture.read()
                if not ok or frame is None:
                    if not isinstance(source, int):
                        # Video file loop support for demonstrations
                        capture.set(cv2.CAP_PROP_POS_FRAMES, 0)
                        ok, frame = capture.read()
                    if not ok or frame is None:
                        with self._lock:
                            self.error = f"{self.name} source ended or returned an empty frame."
                            self.running = False
                        break

                # Frame-rate regulator for video files to maintain ~30 FPS
                if not isinstance(source, int):
                    time.sleep(0.03)

                now = time.perf_counter()
                ticks += 1
                elapsed = now - window_start
                fps = ticks / elapsed if elapsed > 0 else 0.0
                if elapsed >= 1.0:
                    ticks = 0
                    window_start = now
                with self._lock:
                    self.frame = frame
                    self.frames += 1
                    self.fps = fps
                    self.error = None
                last = now
        finally:
            capture.release()
            with self._lock:
                self.running = False


def resolve_source(config: dict, role: str) -> tuple[Any, str | None]:
    camera = config["cameras"][role]
    mode = camera.get("mode", "off")
    if mode == "off":
        return None, f"{role} camera is off."
    if mode == "webcam":
        return int(camera.get("index", 0)), None
    if mode == "video":
        path = str(camera.get("video_path") or "").strip()
        if not path:
            return None, f"{role} camera is set to video, but no file path is saved."
        return path, None
    return None, f"{role} camera mode {mode!r} is not supported."


def _open(source: Any, width: int, height: int):
    if isinstance(source, int):
        capture = cv2.VideoCapture(source, cv2.CAP_DSHOW)
        if not capture.isOpened():
            capture.release()
            capture = cv2.VideoCapture(source)
    else:
        capture = cv2.VideoCapture(source)
    if capture.isOpened():
        capture.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        capture.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
    return capture
