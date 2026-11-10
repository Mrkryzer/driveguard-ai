"""Mouth aspect ratio for yawn duration. A single open frame is not a yawn."""

from __future__ import annotations

import math

MOUTH_LEFT = 61
MOUTH_RIGHT = 291
MOUTH_TOP = 13
MOUTH_BOTTOM = 14


def mouth_aspect_ratio(
    left: tuple[float, float],
    right: tuple[float, float],
    top: tuple[float, float],
    bottom: tuple[float, float],
) -> float | None:
    horizontal = math.dist(left, right)
    if horizontal <= 1e-6:
        return None
    return math.dist(top, bottom) / horizontal
