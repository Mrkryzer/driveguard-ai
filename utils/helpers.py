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
    """Foundation phase: detectors are present as packages and do not run inference yet."""
    reasons = {
        "object_detection": "YOLOv8 inference is scheduled after the foundation phase.",
        "pothole_detection": "The pothole weight is not loaded in the foundation phase.",
        "window_monitoring": "Pose boundary checks are scheduled after the foundation phase.",
        "drowsiness_detection": "Face landmarks and EAR are scheduled after the foundation phase.",
    }
    return False, reasons.get(name, "This module is not running.")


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


def _import(name: str):
    try:
        return importlib.import_module(name), None
    except Exception as exc:
        return None, f"{type(exc).__name__}: {exc}"
