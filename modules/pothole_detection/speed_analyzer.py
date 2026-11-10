"""Speed-aware pothole timing.

Time to reach is approximate distance divided by speed. A higher speed makes
the same distance cross the caution and danger limits sooner. Distance itself
must already be marked approximate by the caller.
"""

from __future__ import annotations


def time_to_reach_s(distance_m: float | None, speed_kmh: float) -> float | None:
    if distance_m is None or speed_kmh <= 0:
        return None
    speed_mps = speed_kmh * 1000.0 / 3600.0
    return distance_m / speed_mps


def severity_for_ttc(ttc_s: float | None, caution_s: float, danger_s: float) -> str:
    if ttc_s is None:
        return "unknown"
    if ttc_s <= danger_s:
        return "danger"
    if ttc_s <= caution_s:
        return "caution"
    return "safe"
