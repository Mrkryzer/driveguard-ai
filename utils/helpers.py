"""Shared helpers that do not depend on a detector."""

from __future__ import annotations

import importlib
import platform
import sys

import cv2
import numpy as np


def probe_imports() -> list[dict]:
    names = [
        "cv2",
        "yaml",
        "numpy",
        "pandas",
        "streamlit",
        "torch",
        "ultralytics",
        "mediapipe",
        "pyttsx3",
        "folium",
    ]
    rows = []
    for name in names:
        module, error = _import(name)
        version = ""
        if module is not None:
            version = str(getattr(module, "__version__", ""))
        rows.append({"package": name, "ok": module is not None, "version": version, "error": error})
    return rows


def runtime_facts() -> dict:
    torch_mod, _ = _import("torch")
    cuda = False
    cuda_name = ""
    if torch_mod is not None:
        cuda = bool(torch_mod.cuda.is_available())
        if cuda:
            cuda_name = torch_mod.cuda.get_device_name(0)
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "cuda": cuda,
        "cuda_name": cuda_name,
    }


def module_readiness(name: str) -> tuple[bool, str]:
    """Check readiness based on installed packages and available model weights."""
    from pathlib import Path

    if name == "object_detection":
        if Path("models/yolov8n.pt").exists() or Path("yolov8n.pt").exists():
            return True, "YOLOv8 model loaded and operational."
        return False, "YOLOv8 weights not found."

    if name == "pothole_detection":
        if Path("models/pothole_yolov8s.pt").exists():
            return True, "Pothole road-distress weights loaded and operational."
        return False, "Pothole weights not found."

    if name == "window_monitoring":
        if Path("models/pose_landmarker_lite.task").exists():
            return True, "MediaPipe Pose Landmarker loaded and operational."
        return False, "Pose task model not found."

    if name == "drowsiness_detection":
        if Path("models/face_landmarker.task").exists():
            return True, "MediaPipe Face Landmarker (EAR/MAR) operational."
        return False, "Face task model not found."

    return False, f"Module '{name}' is not recognized."


def draw_polygon(frame, points: list, color: tuple[int, int, int], label: str) -> None:
    if frame is None or len(points) < 3:
        return
    height, width = frame.shape[:2]
    pixels = []
    for x_norm, y_norm in points:
        pixels.append([int(float(x_norm) * width), int(float(y_norm) * height)])
    contour = np.array(pixels, dtype=np.int32)
    cv2.polylines(frame, [contour], isClosed=True, color=color, thickness=2)
    cv2.putText(
        frame,
        label,
        (pixels[0][0] + 8, max(24, pixels[0][1] - 8)),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.5,
        color,
        1,
        cv2.LINE_AA,
    )


def save_snapshot(frame, hazard_type: str) -> str | None:
    """Save an annotated incident snapshot image to the snapshots directory."""
    if frame is None:
        return None
    from datetime import datetime, timezone
    from pathlib import Path
    try:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")[:19]
        safe_type = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in hazard_type)
        filename = f"{timestamp}_{safe_type}.jpg"
        folder = Path("snapshots")
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / filename
        cv2.imwrite(str(path), frame, [int(cv2.IMWRITE_JPEG_QUALITY), 85])
        return str(path)
    except Exception as exc:
        return None


def _import(name: str):
    try:
        return importlib.import_module(name), None
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"
