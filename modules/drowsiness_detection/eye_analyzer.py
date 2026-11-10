"""Eye Aspect Ratio from six landmarks per eye.

EAR = (||p2-p6|| + ||p3-p5||) / (2 * ||p1-p4||)
Soukupová and Čech, 2016. Points are (x, y) in any consistent unit.
"""

from __future__ import annotations

import math

LEFT_EYE = (33, 160, 158, 133, 153, 144)
RIGHT_EYE = (362, 385, 387, 263, 373, 380)


def _distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    return math.dist(a, b)


def eye_aspect_ratio(points: list[tuple[float, float]]) -> float | None:
    if len(points) != 6:
        return None
    p1, p2, p3, p4, p5, p6 = points
    horizontal = _distance(p1, p4)
    if horizontal <= 1e-6:
        return None
    return (_distance(p2, p6) + _distance(p3, p5)) / (2.0 * horizontal)


def mean_ear(left: float | None, right: float | None) -> float | None:
    values = [value for value in (left, right) if value is not None]
    if not values:
        return None
    return sum(values) / len(values)
