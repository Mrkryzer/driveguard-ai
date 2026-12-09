"""Frame decoding, resizing, and validation for real-time WebSocket ingestion."""

from __future__ import annotations

import base64
import cv2
import numpy as np


class FrameProcessor:
    """Decodes incoming binary JPEG or base64 data-URI frames and normalizes size."""

    def __init__(self, max_width: int = 640, max_height: int = 480):
        self.max_width = max_width
        self.max_height = max_height

    def decode_bytes(self, raw_bytes: bytes) -> np.ndarray | None:
        if not raw_bytes:
            return None
        arr = np.frombuffer(raw_bytes, np.uint8)
        frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        return self._normalize(frame)

    def decode_base64(self, data_uri: str) -> np.ndarray | None:
        if not data_uri:
            return None
        payload = data_uri.split(",", 1)[1] if "," in data_uri else data_uri
        try:
            raw = base64.b64decode(payload)
        except Exception:
            return None
        return self.decode_bytes(raw)

    def _normalize(self, frame: np.ndarray | None) -> np.ndarray | None:
        if frame is None or frame.size == 0:
            return None
        h, w = frame.shape[:2]
        if w > self.max_width or h > self.max_height:
            scale = min(self.max_width / w, self.max_height / h)
            new_w = max(1, int(w * scale))
            new_h = max(1, int(h * scale))
            frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)
        return frame
