"""Approximate distance from a pinhole model and a class width prior.

distance_m = known_width_m * focal_length_px / box_width_px

This is not a measurement. Callers must label it approximate.
"""

from __future__ import annotations


def approximate_distance_m(box_width_px: float, known_width_m: float, focal_length_px: float) -> float | None:
    if box_width_px <= 1 or known_width_m <= 0 or focal_length_px <= 0:
        return None
    return (known_width_m * focal_length_px) / box_width_px


def zone_for_distance(distance_m: float | None, warning_m: float, critical_m: float) -> str:
    if distance_m is None:
        return "unknown"
    if distance_m <= critical_m:
        return "danger"
    if distance_m <= warning_m:
        return "caution"
    return "safe"
